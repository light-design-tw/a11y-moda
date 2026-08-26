"""GN2330300E rule."""
from __future__ import annotations
from bs4 import BeautifulSoup
from ....models import Level, PageReport
from ...base import Rule, RuleMeta, register
from ...helpers import truncate


@register
class RequiredFieldErrorGuidance(Rule):
    """GN2330300E — name the incomplete required fields, and let the user reach them.

    The code text sets two obligations, not one:

        提供文字描述以指明未完成的必填欄位，並建立可以讓使用者跳到出錯之處的機制

    Checking only the focus jump passed forms that move focus silently, with
    nothing on screen saying which field is wrong — a screen-reader user hears
    a field name and no reason, a sighted keyboard user sees a cursor land
    somewhere with no explanation. The browser's own validation bubble does not
    count: it never enters the DOM and disappears on the next interaction.
    """

    meta = RuleMeta(
        rule_id="GN2330300E",
        guideline="3.3.3",
        level=Level.AA,
        desc="提供文字描述以指明未完成的必填欄位，並建立可以讓使用者跳到出錯之處的機制",
        source="extension",
    )

    def _check(self, soup: BeautifulSoup, report: PageReport, *, html: str, url: str, ctx) -> None:
        if not ctx.form_sims:
            return
        for s in ctx.form_sims:
            if not (s.has_required and s.submit_clicked):
                continue
            has_text = bool(getattr(s, "error_text_found", False))
            has_jump = bool(s.error_focus_jumped)
            if has_text and has_jump:
                continue
            target = s.focus_after_submit_selector or s.focus_after_submit_tag or "(無焦點)"
            if not has_text and not has_jump:
                detail = (f"送出後既沒有指明未完成欄位的文字描述，焦點也未跳至錯誤欄"
                          f"（停留在 {target}）")
            elif not has_text:
                detail = ("焦點有跳至錯誤欄，但頁面上沒有指明是哪個欄位未完成的文字描述"
                          "（瀏覽器原生提示泡泡不算，它不進 DOM）")
            else:
                sample = truncate(getattr(s, "error_text_sample", ""), 40)
                detail = (f"有錯誤文字描述（「{sample}」），但送出後焦點未跳至錯誤欄"
                          f"（停留在 {target}）")
            report.add(self._issue(
                message=f"表單 {s.selector} {detail}。本碼要求文字描述與跳轉機制兩者都要有。",
            ))
            return
