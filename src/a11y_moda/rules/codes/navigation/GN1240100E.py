"""GN1240100E rule."""
from __future__ import annotations
from bs4 import BeautifulSoup
from ....models import Level, PageReport
from ...base import Rule, RuleMeta, register
from ...helpers import truncate
from ..._lib.skip_link import find_content_skip_link, find_offsite_skip_link


@register
class SkipLinkPresent(Rule):
    """GN1240100E — page should expose a skip-to-main-content link near the top."""

    meta = RuleMeta(
        rule_id="GN1240100E",
        guideline="2.4.1",
        level=Level.A,
        desc="在每一個頁面頂端加入一個鏈結，直接連往主要的內容區域",
        source="extension",
    )

    def _check(self, soup: BeautifulSoup, report: PageReport, *, html: str, url: str, ctx) -> None:
        if find_content_skip_link(soup, url) is not None:
            return
        offsite = find_offsite_skip_link(soup, url)
        if offsite is not None:
            link, target = offsite
            report.add(self._issue(
                message=f"頁面頂端的跳轉鏈結指向其他頁面（{target}），"
                        f"按下後會離開本頁而不是跳到本頁內容區。"
                        f"樣板可能寫死了絕對網址，請改為同頁錨點。",
                snippet=truncate(str(link), 200),
            ))
            return
        report.add(self._issue(
            message="頁面頂端未發現連往主要內容區域的鏈結"
                    "（同頁錨點，例如 <a href=\"#accesskey-c\"> 或 <a href=\"#main\">）。",
        ))
