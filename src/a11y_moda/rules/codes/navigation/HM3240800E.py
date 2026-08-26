"""HM3240800E rule."""
from __future__ import annotations
import re
from urllib.parse import urlparse
from bs4 import BeautifulSoup, Tag
from ....models import Level, PageReport
from ...base import Rule, RuleMeta, register
from ...helpers import should_skip


_BREADCRUMB_CLASS_RE = re.compile(r"breadcrumb", re.IGNORECASE)
_BREADCRUMB_LABEL_RE = re.compile(r"breadcrumb|麵包屑|路徑", re.IGNORECASE)
_SITEMAP_RE = re.compile(r"sitemap|網站導覽|網站地圖", re.IGNORECASE)


@register
class LocationIndicated(Rule):
    """HM3240800E — a navigation mechanism must indicate where this page sits.

    The code text asks for 導覽工具 indicating the current page's position in
    the set of pages and its relationship to the others. A breadcrumb is one
    way to do that; requiring a breadcrumb specifically failed sites that mark
    the current item in their main navigation, or that carry a site map — both
    of which satisfy the code.
    """

    meta = RuleMeta(
        rule_id="HM3240800E",
        guideline="2.4.8",
        level=Level.AAA,
        desc="使用導覽工具，指明目前所在網頁在一整組網頁或整個網站中的位置，以及與其他網頁之間的關連性",
        source="extension",
    )

    def _check(self, soup: BeautifulSoup, report: PageReport, *, html: str, url: str, ctx) -> None:
        if urlparse(url).path.strip("/") == "":
            return  # 首頁本身就是位置
        body = soup.find("body")
        if not isinstance(body, Tag):
            return
        for probe in (self._breadcrumb, self._current_marked_in_nav, self._sitemap_link):
            if probe(body):
                return
        report.add(self._issue(
            message="頁面未提供指明目前位置的導覽工具：沒有麵包屑路徑、"
                    "導覽列未以 aria-current 標示目前頁面、也沒有網站導覽連結。",
            status="info",
        ))

    @staticmethod
    def _breadcrumb(body: Tag) -> bool:
        for el in body.find_all(["nav"]) + body.find_all(attrs={"role": "navigation"}):
            if not isinstance(el, Tag) or should_skip(el):
                continue
            label = " ".join([el.get("aria-label") or "", el.get("aria-labelledby") or ""])
            if _BREADCRUMB_LABEL_RE.search(label) and el.find_all("a"):
                return True
        for el in body.find_all(class_=_BREADCRUMB_CLASS_RE):
            if isinstance(el, Tag) and not should_skip(el) and el.find_all("a"):
                return True
        return False

    @staticmethod
    def _current_marked_in_nav(body: Tag) -> bool:
        """aria-current="page" in a navigation region tells the user where they are."""
        for el in body.find_all(attrs={"aria-current": True}):
            if not isinstance(el, Tag) or should_skip(el):
                continue
            val = el.get("aria-current")
            if isinstance(val, (list, tuple)):
                val = " ".join(str(x) for x in val)
            if (val or "").strip().lower() in ("page", "true", "step", "location"):
                return True
        return False

    @staticmethod
    def _sitemap_link(body: Tag) -> bool:
        for a in body.find_all("a", href=True):
            if not isinstance(a, Tag) or should_skip(a):
                continue
            blob = f'{a.get_text(" ", strip=True)} {a.get("href") or ""} {a.get("title") or ""}'
            if _SITEMAP_RE.search(blob):
                return True
        return False
