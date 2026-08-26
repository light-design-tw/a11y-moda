"""Keyboard tab traversal via Playwright. Reports focusable element order,
visible focus ring presence + geometry, and whether the focused element is
obscured by sticky/fixed content (WCAG 2.4.11 / 2.4.13 evidence).
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class FocusStop:
    index: int
    tag: str
    selector: str
    text: str
    has_visible_outline: bool
    in_viewport: bool
    # Focus-indicator geometry (2.4.13). outline_width is px; 0 when the
    # indicator is box-shadow-only or absent — measure-by-outline not possible.
    outline_width: float = 0.0
    outline_color: str = ""
    # 2.4.13 對比判定要知道「環畫在什麼顏色上」。outline-offset 為正時環在
    # 元件外面，該比的是後方頁面的底色；為負時環壓在元件自己的填色上。
    # 拿元件自身的背景一律去比，跟量文字對比時挑錯背景是同一種錯。
    outline_offset: float = 0.0
    outline_against_bg: str = ""
    bbox: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)  # x, y, w, h (viewport coords)
    # focused element covered by a position:sticky / fixed element. `obscured`
    # = any sample point covered (2.4.12 enhanced); `obscured_fully` = every
    # in-viewport sample point covered, i.e. entirely hidden (2.4.11 minimum).
    obscured: bool = False
    obscured_fully: bool = False


COLLECT_FOCUS_JS = r"""
() => {
    const el = document.activeElement;
    if (!el || el === document.body) return null;
    // The element IS focused right now (we just pressed Tab to it), so the
    // regular computed style already includes the :focus / :focus-visible
    // cascade. Do NOT pass ':focus-visible' as second arg — getComputedStyle
    // accepts only pseudo-ELEMENTS (::before/::after/::marker), not pseudo-
    // CLASSES. Chromium silently falls back to the non-focus style when given
    // a pseudo-class, producing false negatives ("no focus indicator" when
    // one is actually present).
    const cs = getComputedStyle(el);
    const focusOutline = cs.outlineStyle && cs.outlineStyle !== 'none' &&
                         cs.outlineWidth !== '0px' &&
                         cs.outlineColor !== 'transparent';
    const focusBoxShadow = cs.boxShadow && cs.boxShadow !== 'none';
    const rect = el.getBoundingClientRect();
    const inViewport = rect.top >= 0 && rect.bottom <= window.innerHeight && rect.width > 0;
    // 2.4.11: probe a few points on the focused element's box; if the topmost
    // element there is a different element nested under a sticky/fixed
    // ancestor, the focus is being covered (browsers scroll focus into view
    // but ignore sticky overlays).
    let obscuredCount = 0, sampledCount = 0;
    if (rect.width > 0 && rect.height > 0) {
        const pts = [
            [rect.left + rect.width / 2, rect.top + 2],
            [rect.left + 2, rect.top + 2],
            [rect.right - 2, rect.top + 2],
            [rect.left + rect.width / 2, rect.bottom - 2],
        ];
        for (const [x, y] of pts) {
            if (x < 0 || y < 0 || x > window.innerWidth || y > window.innerHeight) continue;
            sampledCount++;
            const top = document.elementFromPoint(x, y);
            if (!top || top === el || el.contains(top) || top.contains(el)) continue;
            let p = top, hit = false;
            while (p && p !== document.body) {
                const pos = getComputedStyle(p).position;
                if (pos === 'sticky' || pos === 'fixed') { hit = true; break; }
                p = p.parentElement;
            }
            if (hit) obscuredCount++;
        }
    }
    const obscured = obscuredCount > 0;
    const obscuredFully = sampledCount > 0 && obscuredCount === sampledCount;
    let selector = el.tagName.toLowerCase();
    if (el.id) selector += '#' + el.id;
    else if (el.className && typeof el.className === 'string') {
        selector += '.' + el.className.trim().split(/\s+/).slice(0,2).join('.');
    }
    return {
        tag: el.tagName.toLowerCase(),
        selector,
        text: (el.innerText || el.value || el.getAttribute('aria-label') || '').trim().slice(0, 60),
        hasVisibleOutline: focusOutline || focusBoxShadow,
        inViewport,
        outlineWidth: focusOutline ? (parseFloat(cs.outlineWidth) || 0) : 0,
        outlineColor: cs.outlineColor,
        outlineOffset: parseFloat(cs.outlineOffset) || 0,
        outlineAgainstBg: (function () {
            const solid = (node) => {
                let cur = node;
                while (cur && cur !== document.documentElement) {
                    const c = getComputedStyle(cur).backgroundColor;
                    const m = c.match(/rgba?\(([^)]+)\)/);
                    if (m) {
                        const parts = m[1].split(/[,\s]+/).map(Number);
                        if ((parts.length === 4 ? parts[3] : 1) > 0.05) return c;
                    }
                    cur = cur.parentElement;
                }
                return 'rgb(255,255,255)';
            };
            const off = parseFloat(cs.outlineOffset) || 0;
            return off >= 0 ? solid(el.parentElement || el) : solid(el);
        })(),
        bbox: [rect.left, rect.top, rect.width, rect.height],
        obscured,
        obscuredFully,
    };
}
"""


def walk_tab_stops_from_page(page, *, max_stops: int = 80) -> list[FocusStop]:
    """Walk Tab order on an already-navigated Playwright page."""
    stops: list[FocusStop] = []
    try:
        page.evaluate("document.body.focus()")
    except Exception:
        pass
    seen: set[str] = set()
    last_key, last_bbox, first_stop = None, None, None
    for i in range(max_stops):
        page.keyboard.press("Tab")
        info = page.evaluate(COLLECT_FOCUS_JS)
        if info is None:
            break
        # 判斷「焦點是否繞回起點」不能靠 tag|selector|text —— 導覽列常有多個
        # 文字相同的連結，第一個重複就 break 會把走訪腰斬。2026-08-27 實測：
        # 自家站 35 個可聚焦元素只走到 11 個，後面的焦點問題全部看不到。
        # 改用「連續兩次回到同一個位置」與「回到第一個 stop」兩個真訊號。
        key = f"{info['tag']}|{info['selector']}|{info['text']}"
        bbox_key = tuple(round(v) for v in (info.get("bbox") or (0, 0, 0, 0)))
        if stops and bbox_key == last_bbox and key == last_key:
            break  # Tab 沒有移動 —— 焦點被困住或已到序列末端
        if stops and (key, bbox_key) == first_stop:
            break  # 繞回第一個元素，一圈走完
        last_key, last_bbox = key, bbox_key
        if not stops:
            first_stop = (key, bbox_key)
        seen.add(key)
        bbox = info.get("bbox") or (0, 0, 0, 0)
        stops.append(FocusStop(
            index=i,
            tag=info["tag"],
            selector=info["selector"],
            text=info["text"],
            has_visible_outline=bool(info["hasVisibleOutline"]),
            in_viewport=bool(info["inViewport"]),
            outline_width=float(info.get("outlineWidth") or 0),
            outline_color=str(info.get("outlineColor") or ""),
            outline_offset=float(info.get("outlineOffset") or 0),
            outline_against_bg=str(info.get("outlineAgainstBg") or ""),
            bbox=(float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])),
            obscured=bool(info.get("obscured")),
            obscured_fully=bool(info.get("obscuredFully")),
        ))
    return stops


def walk_tab_stops(page_url: str, *, max_stops: int = 80, ua: str | None = None,
                    color_scheme: str | None = None) -> list[FocusStop]:
    """Standalone: open own browser. Used when no shared session."""
    from ._session import standalone_page
    from .._security import require_safe_http_url
    with standalone_page(ua=ua, color_scheme=color_scheme) as page:
        page.goto(page_url, wait_until="networkidle", timeout=30000)
        require_safe_http_url(page.url)  # redirect may have landed on an internal host
        return walk_tab_stops_from_page(page, max_stops=max_stops)
