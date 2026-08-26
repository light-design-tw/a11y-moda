"""GN3330602E rule."""
from __future__ import annotations
import re
from bs4 import BeautifulSoup, Tag
from ....models import Level, PageReport
from ...base import Rule, RuleMeta, register
from ...helpers import should_skip, truncate


# 3.3.6 的條文是「在所有情況中」。舊版把範圍限縮成「法律、財務、個資等表單」
# 並跳過搜尋 / 登入 / 訂閱 —— 那是 3.3.4 的條件，不是 3.3.6 的。限縮之後
# 大量會送出使用者答覆的表單直接不檢查，等於假通過。
#
# 唯一保留的排除是單欄位搜尋框：只有一個輸入框、沒有東西可以「檢查與更正」，
# 對它要求預覽步驟不合理。這是刻意的窄化，不是沿用舊的主題判斷。
_SEARCH_ONLY_RE = re.compile(r"search|搜尋|搜索|查詢", re.IGNORECASE)


@register
class SubmitConfirmationStep(Rule):
    """GN3330602E — substantial forms should provide confirmation/preview before submit."""

    meta = RuleMeta(
        rule_id="GN3330602E",
        guideline="3.3.6",
        level=Level.AAA,
        desc="在所有情況中，均提供使用者在送出答覆前加以檢查及更正的能力",
        source="extension",
    )

    def _check(self, soup: BeautifulSoup, report: PageReport, *, html: str, url: str, ctx) -> None:
        if self._check_static_dom(soup, report):
            return
        self._check_modal_forms(ctx, report)

    def _check_static_dom(self, soup: BeautifulSoup, report: PageReport) -> bool:
        for form in soup.find_all("form"):
            if not isinstance(form, Tag) or should_skip(form):
                continue
            inputs = []
            for tag in ("input", "textarea", "select"):
                for el in form.find_all(tag):
                    if not isinstance(el, Tag):
                        continue
                    t = (el.get("type") or "").lower()
                    if t in ("hidden", "submit", "button", "reset", "image"):
                        continue
                    inputs.append(el)
            if not inputs:
                continue
            if len(inputs) == 1:
                blob = " ".join([
                    str(form.get("id") or ""), str(form.get("name") or ""),
                    str(form.get("action") or ""),
                    " ".join(str(c) for c in (form.get("class") or [])),
                    str(form.get("aria-label") or ""),
                    " ".join(str(i.get("type") or "") for i in inputs),
                ])
                if _SEARCH_ONLY_RE.search(blob):
                    continue  # 單欄位搜尋框，沒有東西可以檢查更正
            ident = form.get("id") or form.get("name") or "(無 id)"
            report.add(self._issue(
                message=f"表單 form#{ident} 有 {len(inputs)} 個輸入欄位。"
                        "本碼要求「在所有情況中」提供送出前檢查與更正的能力，"
                        "工具無法從靜態內容確認是否有預覽／確認步驟，請人工走一次流程。",
                snippet=truncate(str(form), 200),
                status="caveat",
            ))
            return True
        return False

    def _check_modal_forms(self, ctx, report: PageReport) -> None:
        if not ctx.form_sims:
            return
        for s in ctx.form_sims:
            if s.input_count < 1:
                continue
            # 同一個豁免要套在兩條路徑上。只在靜態 DOM 那邊擋，modal 裡的
            # 搜尋框照樣會被報 —— 2026-08-26 自家站就這樣誤報一次。
            if s.input_count == 1 and _SEARCH_ONLY_RE.search(s.selector or ""):
                continue
            report.add(self._issue(
                message=(
                    f"互動式表單 {s.selector} 有 {s.input_count} 個輸入欄位（modal 內，初始 DOM 不存在）。"
                    "本碼要求「在所有情況中」提供送出前檢查與更正的能力，請人工走一次流程確認。"
                ),
                status="caveat",
            ))
            return
