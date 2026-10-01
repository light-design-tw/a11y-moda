"""Scan orchestrator — run all registered rules against pages."""
from __future__ import annotations
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Iterable

from .fetcher import fetch, fetch_with_page
from .models import Issue, Level, PageReport, ScanReport
from .rules import all_rules
from .rules.base import RuleContext
from .css_utils import set_legacy_tls as _css_set_legacy_tls
from ._security import collect_blocked_requests


_DARK_PREFIX = "[深色模式] "


def _merge_dark_into_page(light: PageReport, dark: PageReport) -> PageReport:
    """Append dark-only issues to a light page report. Tags them with a
    [深色模式] prefix so reports clearly attribute which color scheme
    surfaced each issue.

    Equality key = (rule_id, snippet, message). A dark issue equal to a
    light issue is dropped as duplicate (most rules will fire identically
    in both schemes; only contrast / theme-dependent ones differ).
    """
    light_keys = {(i.rule_id, i.snippet, i.message) for i in light.issues}
    for issue in dark.issues:
        key = (issue.rule_id, issue.snippet, issue.message)
        if key in light_keys:
            continue
        light.issues.append(Issue(
            rule_id=issue.rule_id,
            guideline=issue.guideline,
            level=issue.level,
            desc=issue.desc,
            message=_DARK_PREFIX + issue.message,
            snippet=issue.snippet,
            url=issue.url,
            status=issue.status,
        ))
    return light


def merge_dark_into_report(light: ScanReport, dark: ScanReport) -> ScanReport:
    """Merge a dark-mode scan into a light scan. Same-URL pages get their
    dark-only issues appended (with [深色模式] prefix). Dark-only URLs
    (rare — sitemap should match) are appended as-is with prefix on each
    issue."""
    by_url = {p.url: p for p in light.pages}
    for dark_page in dark.pages:
        if dark_page.url in by_url:
            _merge_dark_into_page(by_url[dark_page.url], dark_page)
        else:
            for i in dark_page.issues:
                i.message = _DARK_PREFIX + i.message
            light.pages.append(dark_page)
    return light


class _RateLimiter:
    """Simple token-bucket: allow N requests per second across all workers."""
    def __init__(self, rps: float):
        self.interval = 1.0 / rps if rps > 0 else 0
        self._lock = threading.Lock()
        self._last = 0.0

    def wait(self) -> None:
        if self.interval <= 0:
            return
        with self._lock:
            now = time.monotonic()
            wait_for = self._last + self.interval - now
            if wait_for > 0:
                time.sleep(wait_for)
                self._last = time.monotonic()
            else:
                self._last = now


# 判語意的規則在沒有模型時會安靜地什麼都不做。報告因此看起來像「全部跑完了」，
# 而使用者沒有任何線索知道有一批檢查根本沒執行 —— 那比報一堆 caveat 危險，
# 因為「沒有發現問題」跟「沒有檢查」在報告上長得一模一樣。
# 這裡在每頁補一則 caveat，把沒跑的條數與原因講明。
def _note_skipped_llm_rules(llm_rules, report, ctx, url: str) -> None:
    if not llm_rules or getattr(ctx, "llm", None) is not None:
        return
    from .models import Issue, Level
    report.add(Issue(
        rule_id="LLM_NOT_CONFIGURED",
        guideline="-",
        level=Level.A,
        desc="需要語言模型才能判定的規則未執行",
        message=(f"有 {len(llm_rules)} 條規則需要語言模型才能判定，本次未提供模型參數，"
                 f"因此完全沒有執行。這些項目在本報告中既不是通過也不是失敗，是未檢查。"
                 f"要納入請加上 --llm-base-url 與 --llm-model。"),
        url=url,
        status="caveat",
    ))


_BLOCKED_SHOWN = 3


def _note_blocked_requests(blocked: list[str], report, url: str) -> None:
    if not blocked:
        return
    shown = blocked[:_BLOCKED_SHOWN]
    more = f"（另有 {len(blocked) - len(shown)} 個）" if len(blocked) > len(shown) else ""
    report.add(Issue(
        rule_id="BLOCKED_PRIVATE_REQUESTS",
        guideline="-",
        level=Level.A,
        desc="指向內網或本機位址的請求已被攔截",
        message=(f"本頁有 {len(blocked)} 個請求指向內網或本機位址（localhost、私有 IP 等），"
                 f"為避免掃描端被外站利用已攔截，未載入。被擋的若是樣式表或腳本，"
                 f"本頁的檢測結果可能與實際畫面不同。掃描自己的內網站請加上 --allow-private-hosts。"),
        snippet=" ".join(shown) + more,
        url=url,
        status="caveat",
    ))


def _run_rules(rules, soup, report, *, html, url, ctx, llm_workers: int = 1) -> None:
    """Run rules on a page. Non-LLM rules go first sequentially (some share
    ctx.state across rules); LLM rules then fan out to a thread pool when
    llm_workers > 1 (LLM calls are I/O bound).
    """
    non_llm = [r for r in rules if not getattr(r, "uses_llm", False)]
    llm_rules = [r for r in rules if getattr(r, "uses_llm", False)]
    for r in non_llm:
        r.check(soup, report, html=html, url=url, ctx=ctx)
    _note_skipped_llm_rules(llm_rules, report, ctx, url)
    if llm_workers > 1 and llm_rules:
        with ThreadPoolExecutor(max_workers=llm_workers) as ex:
            list(ex.map(lambda r: r.check(soup, report, html=html, url=url, ctx=ctx), llm_rules))
    else:
        for r in llm_rules:
            r.check(soup, report, html=html, url=url, ctx=ctx)


def scan_page(url: str, **kwargs) -> PageReport:
    """Scan one URL. See `_scan_page` for options."""
    with collect_blocked_requests() as blocked:
        report = _scan_page(url, **kwargs)
    _note_blocked_requests(blocked, report, url)
    return report


def _scan_page(
    url: str,
    *,
    level: Level = Level.AA,
    render: bool = False,
    freego_compat: bool = False,
    ignore: Iterable[str] = (),
    sources: set[str] | None = None,
    llm=None,
    browser=None,
    llm_workers: int = 1,
    probe_modals: bool = False,
    strict_third_party: bool = False,
    color_scheme: str | None = None,
    legacy_tls: bool = False,
) -> PageReport:
    """Scan one URL.

    When `browser` is given (a Playwright Browser), open a fresh context+page
    from it and reuse that page for fetch + all probes — saves repeated
    chromium spawns and goto/networkidle waits across the 4 distinct sessions
    the standalone path uses.

    llm_workers controls per-page LLM rule concurrency (1 = serial; default).
    Set higher when the LLM endpoint can serve concurrent requests.
    """
    _css_set_legacy_tls(legacy_tls)
    capture_shots = bool(llm and render and llm.supports_vision())
    if render and browser is not None:
        return _scan_page_with_browser(url, browser=browser, level=level,
                                        freego_compat=freego_compat, ignore=ignore,
                                        sources=sources, llm=llm, capture_shots=capture_shots,
                                        llm_workers=llm_workers, probe_modals=probe_modals,
                                        strict_third_party=strict_third_party,
                                        color_scheme=color_scheme)
    # Standalone path — used for static scans and single-URL render scans.
    report, soup, html, full_png, vp_png = fetch(url, render=render, capture_screenshot=capture_shots,
                                                  color_scheme=color_scheme, legacy_tls=legacy_tls)
    if soup is None:
        return report
    ctx = RuleContext(freego_compat=freego_compat, ignore=set(ignore), llm=llm,
                      full_screenshot=full_png, viewport_screenshot=vp_png)
    if level == Level.AAA:
        ctx.state["strict_aaa"] = True
    if strict_third_party:
        ctx.state["strict_third_party"] = True
    if color_scheme:
        ctx.state["color_scheme"] = color_scheme
    if render:
        try:
            from .tools.contrast import collect_text_samples
            from .tools.tab_walk import walk_tab_stops
            from .tools.form_probe import probe_forms
            from .tools.dialog_probe import probe_dialogs
            from .tools.carousel_probe import probe_carousels
            from .tools.reflow_probe import probe_reflow
            # Each probe opens its own chromium context — must thread
            # color_scheme so --dark-mode actually reaches the probe pages
            # (not just the initial fetch). Shared-browser path
            # (`_scan_page_with_browser`) already handles this by passing
            # color_scheme to page_session once; here we have 5 separate
            # standalone_page() calls and each needs the explicit hop.
            ctx.text_samples = collect_text_samples(url, color_scheme=color_scheme)
            ctx.tab_stops = walk_tab_stops(url, color_scheme=color_scheme)
            ctx.carousel_probes = probe_carousels(url, color_scheme=color_scheme)
            ctx.dialog_probes = probe_dialogs(url, color_scheme=color_scheme)
            ctx.form_sims = probe_forms(url, try_modal_triggers=probe_modals,
                                         color_scheme=color_scheme)
            ctx.reflow = probe_reflow(url, color_scheme=color_scheme)
            ctx.browser_used = True
        except Exception as e:
            ctx.state["browser_error"] = f"{type(e).__name__}: {e}"
    _run_rules(list(all_rules(level=level, sources=sources)), soup, report,
                html=html, url=url, ctx=ctx, llm_workers=llm_workers)
    return report


def _scan_page_with_browser(url, *, browser, level, freego_compat, ignore, sources, llm, capture_shots, llm_workers: int = 1, probe_modals: bool = False, strict_third_party: bool = False, color_scheme: str | None = None) -> PageReport:
    """Render path using a shared browser. Fresh context per URL (incognito
    isolation), shared page across fetch + 3 probes (contrast/tab_walk/form).
    Form probe runs LAST because it mutates page state (clicks modal triggers).
    """
    from .tools._session import page_session
    from .tools.contrast import collect_text_samples_from_page
    from .tools.tab_walk import walk_tab_stops_from_page
    from .tools.form_probe import probe_forms_from_page
    from .tools.dialog_probe import probe_dialogs_from_page
    from .tools.carousel_probe import probe_carousels_from_page
    from .tools.reflow_probe import probe_reflow_from_page
    with page_session(browser, color_scheme=color_scheme) as page:
        report, soup, html, full_png, vp_png = fetch_with_page(
            page, url, capture_screenshot=capture_shots,
        )
        if soup is None:
            return report
        ctx = RuleContext(freego_compat=freego_compat, ignore=set(ignore), llm=llm,
                          full_screenshot=full_png, viewport_screenshot=vp_png)
        if level == Level.AAA:
            ctx.state["strict_aaa"] = True
        if strict_third_party:
            ctx.state["strict_third_party"] = True
        if color_scheme:
            ctx.state["color_scheme"] = color_scheme
        try:
            ctx.text_samples = collect_text_samples_from_page(page)
            ctx.tab_stops = walk_tab_stops_from_page(page)
            # Carousel probe needs ~4.5s of pristine observation to detect
            # auto-rotation, so it runs before any state-mutating probe.
            ctx.carousel_probes = probe_carousels_from_page(page)
            # Dialog probe runs BEFORE form probe — both mutate state, but
            # dialog probe needs the page in pristine state to find triggers
            # by their initial aria-expanded=false / inert containers.
            ctx.dialog_probes = probe_dialogs_from_page(page)
            # Reflow resizes the viewport then restores it — order-safe — but
            # run it before the state-mutating form probe to measure a clean DOM.
            ctx.reflow = probe_reflow_from_page(page)
            ctx.form_sims = probe_forms_from_page(page, url, try_modal_triggers=probe_modals)
            ctx.browser_used = True
        except Exception as e:
            ctx.state["browser_error"] = f"{type(e).__name__}: {e}"
        _run_rules(list(all_rules(level=level, sources=sources)), soup, report,
                    html=html, url=url, ctx=ctx, llm_workers=llm_workers)
        return report


def scan_urls(
    urls: list[str],
    *,
    level: Level = Level.AA,
    render: bool = False,
    freego_compat: bool = False,
    ignore: Iterable[str] = (),
    workers: int = 4,
    progress: bool = False,
    delay: float = 0.0,
    rps: float = 0.0,
    sources: set[str] | None = None,
    llm=None,
    llm_workers: int = 1,
    probe_modals: bool = False,
    strict_third_party: bool = False,
    color_scheme: str | None = None,
    legacy_tls: bool = False,
) -> ScanReport:
    """Parallel scan of many URLs.

    delay: per-request sleep before each scan (seconds, applies even with workers=1).
    rps  : global cap on requests-per-second across all workers (0 = no limit).
    Browser scans serialised (Playwright is heavy).
    """
    _css_set_legacy_tls(legacy_tls)
    out = ScanReport()
    limiter = _RateLimiter(rps) if rps > 0 else None

    def _one(u: str, browser=None) -> PageReport:
        if limiter:
            limiter.wait()
        if delay > 0:
            time.sleep(delay)
        return scan_page(u, level=level, render=render,
                         freego_compat=freego_compat, ignore=ignore, sources=sources,
                         llm=llm, browser=browser, llm_workers=llm_workers,
                         probe_modals=probe_modals,
                         strict_third_party=strict_third_party,
                         color_scheme=color_scheme,
                         legacy_tls=legacy_tls)

    if render:
        # Serial when rendering. Share one chromium across the whole site;
        # each URL still gets a fresh incognito context for clean isolation.
        from .tools._session import shared_browser
        with shared_browser() as browser:
            for i, url in enumerate(urls, 1):
                if progress:
                    print(f"[{i}/{len(urls)}] {url}", file=sys.stderr)
                try:
                    out.add(_one(url, browser=browser))
                except Exception as e:
                    out.add(PageReport(url=url, fetch_error=f"{type(e).__name__}: {e}"))
        return out

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(_one, u): u for u in urls}
        for i, fut in enumerate(as_completed(futures), 1):
            url = futures[fut]
            if progress:
                print(f"[{i}/{len(urls)}] {url}", file=sys.stderr)
            try:
                out.add(fut.result())
            except Exception as e:
                out.add(PageReport(url=url, fetch_error=f"{type(e).__name__}: {e}"))
    return out
