"""CS3241300E rule."""
from __future__ import annotations
from bs4 import BeautifulSoup
from ....models import Level, PageReport
from ...base import Rule, RuleMeta, register
from ..._lib.contrast_focus import focus_ring_contrast

# 2.4.13 Focus Appearance: the indicator must reach 3:1 against the colours it
# is drawn against, both focused-vs-unfocused and indicator-vs-adjacent.
_MIN_FOCUS_CONTRAST = 3.0


@register
class FocusIndicatorContrast(Rule):
    """CS3241300E — the focus indicator must be visible against what it sits on.

    Sibling rule CS3241301E measures how *thick* the indicator is. Nothing
    measured whether it can be seen: a 2px ring passes that check while being
    the same colour as the surface behind it.

    Which surface counts depends on `outline-offset`. A positive offset draws
    the ring outside the component, so it has to contrast with the page behind
    it; a negative offset draws it inside, over the component's own fill.
    Comparing against the component's own background either way is the same
    mistake as measuring text contrast against a background that is not there.
    """

    meta = RuleMeta(
        rule_id="CS3241300E",
        guideline="2.4.13",
        level=Level.AAA,
        desc="建立雙色焦點指示器以確保與所有組件有足夠的對比度",
        source="extension",
    )

    def _check(self, soup: BeautifulSoup, report: PageReport, *, html: str, url: str, ctx) -> None:
        if not ctx.browser_used or not ctx.tab_stops:
            return
        weak, unmeasurable = [], []
        for stop in ctx.tab_stops:
            if not stop.has_visible_outline:
                continue  # 有沒有指示器是 CS2240700E 的事
            ratio = focus_ring_contrast(stop)
            if ratio is None:
                unmeasurable.append(stop)
            elif ratio < _MIN_FOCUS_CONTRAST:
                weak.append((stop, ratio))
        if weak:
            weak.sort(key=lambda p: p[1])
            stop, ratio = weak[0]
            report.add(self._issue(
                message=(
                    f"焦點指示器對比不足 — {len(weak)}/{len(ctx.tab_stops)} 個元素聚焦時，"
                    f"框線與其後方色彩的對比低於 {_MIN_FOCUS_CONTRAST:g}:1"
                    f"（最低 {ratio:.2f}）。框線畫在元件外側時要與頁面底色比，"
                    f"不是與元件自身的填色比。"
                ),
                snippet=f"{stop.tag} {stop.selector} outline={stop.outline_color}",
            ))
            return
        if unmeasurable:
            stop = unmeasurable[0]
            report.add(self._issue(
                message=(
                    f"焦點指示器對比無法量測（{len(unmeasurable)} 個元素）—— "
                    f"指示器可能來自 box-shadow、漸層或圖片，請人工確認其與相鄰色彩達 "
                    f"{_MIN_FOCUS_CONTRAST:g}:1。"
                ),
                snippet=f"{stop.tag} {stop.selector}",
                status="caveat",
            ))
