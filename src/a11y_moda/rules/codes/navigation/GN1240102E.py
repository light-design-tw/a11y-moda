"""GN1240102E rule."""
from __future__ import annotations
from bs4 import BeautifulSoup
from ....models import Level, PageReport
from ...base import Rule, RuleMeta, register
from ...helpers import truncate
from ..._lib.skip_link import content_area_marker, find_content_skip_link


@register
class TopOfPageJumpToContent(Rule):
    """GN1240102E — top-of-page link to the start of the content area.

    The code asks for a *link*, not a landmark. Checking for <main> instead
    failed every site that marks its content area the MODA way (an anchor
    carrying accesskey="C"), which is the opposite of what this tool is for.
    """

    meta = RuleMeta(rule_id="GN1240102E", guideline="2.4.1", level=Level.A,
        desc="在頁面頂端加入鏈結，連到該頁面的內容區域的開頭位置",
        source="extension")

    def _check(self, soup: BeautifulSoup, report: PageReport, *, html: str, url: str, ctx) -> None:
        if find_content_skip_link(soup, url) is not None:
            return
        marker = content_area_marker(soup)
        if marker is not None:
            # The destination exists but nothing at the top of the page links
            # to it — a real miss, and a more useful message than "no main".
            report.add(self._issue(
                message="頁面有內容區起點，但頁面頂端沒有鏈結指向它，鍵盤使用者無法跳過重複區塊。",
                snippet=truncate(str(marker)),
            ))
            return
        report.add(self._issue(
            message="頁面頂端沒有連到內容區起點的鏈結，也找不到內容區起點"
                    "（<main>、role=main、accesskey=\"C\" 錨點或 id=\"main\"/\"content\"）。",
        ))
