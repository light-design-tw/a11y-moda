"""Shared detection for MODA's top-of-page "jump to content" link.

Two codes describe the same construct from slightly different angles:

    GN1240100E  在每一個頁面頂端加入一個鏈結，直接連往主要的內容區域
    GN1240102E  在頁面頂端加入鏈結，連到該頁面的內容區域的開頭位置

Both ask for a *link*. Neither asks for a `<main>` landmark, and neither
prescribes `#main` as the target id.

Two things the naive reading gets wrong on real Taiwanese sites:

1. The href is frequently a full URL plus fragment
   (`http://example.gov.tw/PageFront?fid=37#accesskey-c`) rather than a bare
   `#accesskey-c`, because the CMS emits absolute links. A `startswith("#")`
   test misses every one of them. The scheme also drifts — a page served over
   https routinely carries http skip links — so the comparison has to ignore
   it.

2. The content anchor is marked with `accesskey="C"` and a `:::` glyph, the
   convention the MODA guidance itself uses (see H309204: C = 中央內容區).
   Matching only `id="main"` / `id="content"` rejects the convention this
   tool exists to check.
"""
from __future__ import annotations

from urllib.parse import urlsplit

from bs4 import BeautifulSoup, Tag

from ..helpers import should_skip

def _attr(el: Tag, name: str) -> str:
    """Attribute value as a stripped string.

    BeautifulSoup returns a list for attributes it treats as multi-valued, so
    a bare `.get(...).strip()` raises AttributeError on real-world markup.
    """
    v = el.get(name)
    if isinstance(v, (list, tuple)):
        v = " ".join(str(x) for x in v)
    return (v or "").strip() if isinstance(v, str) else ""


# 中央內容區塊. MODA guidance assigns accesskey letters per region; C is the
# content area. Same table as H309204.
CONTENT_ACCESSKEY = "c"

# Anchor ids that conventionally mark the start of the content area.
_CONTENT_IDS = {"main", "content", "maincontent", "main-content", "accesskey-c", "center", "aC"}

# How far down the document a link still counts as "頁面頂端".
_TOP_ANCHOR_LIMIT = 12


def _same_page_fragment(href: str, page_url: str) -> str | None:
    """Return the fragment when href points at a location on this same page.

    Handles `#frag`, `/path#frag` and `https://host/path#frag`, ignoring the
    scheme so an http skip link on an https page still resolves.
    """
    href = (href or "").strip()
    if not href or "#" not in href:
        return None
    parts = urlsplit(href)
    if not parts.fragment:
        return None
    if not parts.netloc and not parts.path:
        return parts.fragment  # bare "#frag"
    page = urlsplit(page_url or "")
    if parts.netloc and page.netloc and parts.netloc.lower() != page.netloc.lower():
        return None  # points at a different site
    if parts.path and page.path and parts.path.rstrip("/") != page.path.rstrip("/"):
        return None  # points at a different page
    return parts.fragment


def _resolves(soup: BeautifulSoup, frag: str) -> bool:
    """The target may be an id or a legacy <a name>."""
    if soup.find(id=frag) is not None:
        return True
    return soup.find("a", attrs={"name": frag}) is not None


def find_content_skip_link(soup: BeautifulSoup, page_url: str) -> Tag | None:
    """First top-of-page link that resolves to a same-page content anchor.

    Returns the link element, or None when the page has no such link.
    """
    body = soup.find("body")
    if not isinstance(body, Tag):
        return None
    anchors = [a for a in body.find_all("a", href=True) if isinstance(a, Tag)][:_TOP_ANCHOR_LIMIT]
    for a in anchors:
        frag = _same_page_fragment(_attr(a, "href"), page_url)
        if not frag or not _resolves(soup, frag):
            continue
        target = soup.find(id=frag) or soup.find("a", attrs={"name": frag})
        # A link to the content area, however that area is marked.
        if frag.lower() in _CONTENT_IDS:
            return a
        if isinstance(target, Tag):
            if _attr(target, "accesskey").lower() == CONTENT_ACCESSKEY:
                return a
            if target.name == "main" or _attr(target, "role").lower() == "main":
                return a
            if target.find_parent("main") is not None:
                return a
        # Anything that skips forward into the document body still satisfies
        # "連往主要的內容區域" when it is not one of the other region anchors.
        if isinstance(target, Tag) and _attr(target, "accesskey").lower() not in {
            "u", "l", "r", "s", "z", "n", "h", "x"
        }:
            return a
    return None


def find_offsite_skip_link(soup: BeautifulSoup, page_url: str) -> tuple[Tag, str] | None:
    """A top-of-page link that looks like a skip link but leaves this page.

    CMS templates sometimes hard-code the whole URL, so every page ships the
    skip link of whichever page the template was cut from. The anchor id still
    exists locally, so it looks correct in the markup and only breaks when
    someone actually presses it — they land on a different page.
    """
    body = soup.find("body")
    if not isinstance(body, Tag):
        return None
    page = urlsplit(page_url or "")
    for a in [x for x in body.find_all("a", href=True) if isinstance(x, Tag)][:_TOP_ANCHOR_LIMIT]:
        parts = urlsplit(_attr(a, "href"))
        if not parts.fragment or not _resolves(soup, parts.fragment):
            continue
        same_host = not parts.netloc or not page.netloc or parts.netloc.lower() == page.netloc.lower()
        if same_host and parts.path and page.path and parts.path.rstrip("/") != page.path.rstrip("/"):
            return a, f"{parts.path}#{parts.fragment}"
    return None


def content_area_marker(soup: BeautifulSoup) -> Tag | None:
    """The element that marks the start of the content area, if any."""
    body = soup.find("body")
    if not isinstance(body, Tag):
        return None
    for el in body.find_all(attrs={"accesskey": True}):
        if isinstance(el, Tag) and not should_skip(el):
            if _attr(el, "accesskey").lower() == CONTENT_ACCESSKEY:
                return el
    main = body.find("main") or body.find(attrs={"role": "main"})
    if isinstance(main, Tag):
        return main
    for cid in ("main", "content", "maincontent", "main-content", "accesskey-c"):
        el = body.find(id=cid)
        if isinstance(el, Tag):
            return el
    return None
