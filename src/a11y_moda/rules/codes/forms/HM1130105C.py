"""HM1130105C rule."""
from __future__ import annotations
from collections import defaultdict
from bs4 import BeautifulSoup, Tag
from ....models import Level, PageReport
from ...base import Rule, RuleMeta, register
from ...helpers import should_skip, truncate

# 115.11 HM1130105C 涵蓋兩件事：相關控制元件要以 <fieldset> 分群，且該群組要以
# <legend> 提供標題。兩者原本拆在 HM1130103C（legend 檢查）與本條（分群檢查），
# 但 115.11 的 HM1130103C 是 <optgroup>，不是這件事 —— 2026-08-26 合併歸位。
# <optgroup> 的部分現在由（重新編號後的）HM1130103C 負責。
_GROUPING_TYPES = ("radio", "checkbox")


@register
class GroupRelatedControlsInFieldset(Rule):
    """HM1130105C — same-name radio/checkbox groups need a <fieldset>+<legend>."""

    meta = RuleMeta(
        rule_id="HM1130105C",
        guideline="1.3.1",
        level=Level.A,
        desc="表單控制元件組件以欄位組<fieldset>組件來分群，並以說明<legend>組件來提供標題",
    )

    @staticmethod
    def _in_fieldset(el: Tag) -> bool:
        for p in el.parents:
            if isinstance(p, Tag) and p.name and p.name.lower() == "fieldset":
                return True
        return False

    def _check(self, soup: BeautifulSoup, report: PageReport, *, html: str, url: str, ctx) -> None:
        groups: dict[tuple[str, str], list[Tag]] = defaultdict(list)
        for inp in soup.find_all("input"):
            if not isinstance(inp, Tag) or should_skip(inp):
                continue
            t = (inp.get("type") or "").strip().lower()
            if t not in _GROUPING_TYPES:
                continue
            name = (inp.get("name") or "").strip()
            if not name:
                continue
            groups[(t, name)].append(inp)
        for (t, name), members in groups.items():
            if len(members) < 2:
                continue
            # Lenient on purpose: if any member already sits inside a <fieldset>
            # the author has grouped them — partial-wrapping ambiguity is left
            # to the legend check below, not failed here.
            if any(self._in_fieldset(m) for m in members):
                continue
            kind = "單選" if t == "radio" else "複選"
            report.add(self._issue(
                message=(
                    f"一組相關的{kind}控制元件（name=\"{name}\"，共{len(members)}個）未以"
                    "fieldset組件分群。請以<fieldset>包覆並以<legend>提供群組標題。"
                ),
                snippet=truncate(str(members[0])),
            ))
            ctx.state["HM1130105C_ok"] = False
            return
        flagged = self._check_legend(soup, report, ctx=ctx)
        ctx.state["HM1130105C_ok"] = not flagged

    def _check_legend(self, soup: BeautifulSoup, report: PageReport, *, ctx) -> bool:
        """115.11 HM1130105C 後半：分了群，那個群還要有標題。

        原本掛在 HM1130103C 底下，但 115.11 的 HM1130103C 是 <optgroup> 分群，
        不是這件事。2026-08-26 歸位。回傳 True 表示已回報問題。
        """
        for f in soup.find_all("fieldset"):
            if not isinstance(f, Tag) or should_skip(f):
                continue
            children = [c for c in f.find_all(recursive=False) if isinstance(c, Tag)]
            if not children:
                report.add(self._issue(
                    message="fieldset元素具有結構性，請不要將其做為視覺效果的用途，"
                            "以免影響螢幕報讀軟體的不必要的報讀結果。",
                    snippet=truncate(str(f)),
                ))
                return True
            first = children[0]
            if first.name and first.name.lower() != "legend":
                report.add(self._issue(
                    message="fieldset元素區塊內的第一個子元素應為legend元素。",
                    snippet=truncate(str(f)),
                ))
                return True
            if not first.get_text(strip=True):
                report.add(self._issue(
                    message="以legend元素做為fieldset元素的群組標籤，其值不可以是空值。",
                    snippet=truncate(str(first)),
                ))
                return True
        return False
