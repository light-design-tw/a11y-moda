"""Form submission probe via Playwright. Checks whether forms with required
fields move focus to the first invalid field on empty submit. Also opens
modal-mounted forms by clicking likely trigger buttons.
"""
from __future__ import annotations
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass
class FormProbeResult:
    index: int
    selector: str
    has_required: bool
    submit_clicked: bool
    error_focus_jumped: bool
    focus_after_submit_tag: str
    focus_after_submit_selector: str
    input_count: int = 0
    error: str = ""
    # 空送之所以安全，靠的是瀏覽器原生驗證會擋下來。那個保證只在「表單有原生
    # required 欄位，且沒有 novalidate」時成立 —— 否則點下送出鍵就是真的送出，
    # 對方會收到一筆空資料。不成立時我們不按，並在這裡記下原因，讓規則改報
    # caveat 而不是安靜跳過。
    submit_skipped_reason: str = ""
    # 115.11 GN2330300E 要求兩件事：文字描述指明未完成的必填欄位，以及跳到
    # 出錯之處的機制。焦點跳轉只滿足後者，所以送出後還要看有沒有文字描述。
    error_text_found: bool = False
    error_text_sample: str = ""


_FORM_SELECTORS_JS = r"""
() => {
    const SKIP_TYPES = new Set(['hidden', 'submit', 'button', 'reset', 'image']);
    const forms = Array.from(document.querySelectorAll('form'));
    return forms.map((f, i) => {
        const required = f.querySelectorAll('[required], [aria-required="true"]');
        // aria-required 不會啟動瀏覽器的原生驗證，novalidate 會關掉它。
        // 這兩種情況下「空送必被擋」的假設不成立，送出就是真的送出。
        const nativeRequired = f.querySelectorAll('[required]');
        const submitBtn = f.querySelector('button[type="submit"], input[type="submit"], button:not([type])');
        let userInputs = 0;
        f.querySelectorAll('input, textarea, select').forEach(el => {
            const t = (el.getAttribute('type') || el.type || '').toLowerCase();
            if (!SKIP_TYPES.has(t)) userInputs++;
        });
        let sel = 'form';
        if (f.id) sel = `form#${f.id}`;
        else if (f.name) sel = `form[name="${f.name}"]`;
        else if (f.className && typeof f.className === 'string') {
            const cls = f.className.trim().split(/\s+/).slice(0, 1).join('.');
            if (cls) sel = `form.${cls}`;
        }
        sel += `:nth-of-type(${i + 1})`;
        return {
            index: i,
            selector: sel,
            requiredCount: required.length,
            nativeRequiredCount: nativeRequired.length,
            noValidate: !!f.noValidate,
            hasSubmit: !!submitBtn,
            inputCount: userInputs,
        };
    });
}
"""


# 送出之後，頁面上有沒有「指明未完成必填欄位」的文字。瀏覽器原生的
# validation bubble 不算 —— 它不進 DOM、螢幕報讀軟體讀不到、也不留在畫面上。
_ERROR_TEXT_AFTER_SUBMIT_JS = r"""
(formIndex) => {
    const f = document.querySelectorAll('form')[formIndex];
    if (!f) return { found: false, sample: '' };
    const seen = [];
    const push = (el) => {
        if (!el) return;
        const t = (el.innerText || el.textContent || '').trim();
        if (t && t.length < 300) seen.push(t);
    };
    f.querySelectorAll('[role="alert"], [role="status"], [aria-live="polite"], [aria-live="assertive"], output')
        .forEach(push);
    f.querySelectorAll('[class*="error" i], [class*="invalid" i], [class*="help-block" i], [class*="field-error" i]')
        .forEach(push);
    // 欄位自己用 aria-describedby 指向的說明
    f.querySelectorAll('[aria-invalid="true"]').forEach(el => {
        (el.getAttribute('aria-describedby') || '').split(/\s+/).forEach(id => {
            if (id) push(document.getElementById(id));
        });
    });
    const text = seen.filter(Boolean).join(' | ').slice(0, 200);
    return { found: text.length > 0, sample: text };
}
"""


_STRUCTURAL_TRIGGER_SELECTORS = (
    '[aria-haspopup="dialog"]',
    '[aria-haspopup="true"]',
    '[data-bs-toggle="modal"]',
    '[data-toggle="modal"]',
    '[data-modal-target]',
    '[data-modal-trigger]',
    '[data-trigger="modal"]',
    '[data-open="modal"]',
    '[data-open-modal]',
)


_FIND_STRUCTURAL_TRIGGERS_JS = r"""
(selectors) => {
    const seen = new Set();
    const out = [];
    selectors.forEach(sel => {
        document.querySelectorAll(sel).forEach(el => {
            // map element to its index in our universal list
            const all = Array.from(document.querySelectorAll('button, a, [role="button"], [aria-haspopup], [data-bs-toggle], [data-toggle], [data-modal-target], [data-modal-trigger]'));
            const idx = all.indexOf(el);
            if (idx < 0 || seen.has(idx)) return;
            seen.add(idx);
            // Combine all text-bearing attributes so destructive aria-label
            // can't ride in via a benign innerText.
            const text = [el.innerText, el.getAttribute('aria-label'), el.getAttribute('title'), el.value]
                .filter(Boolean).join(' ').trim().slice(0, 60);
            out.push({ idx, tag: el.tagName.toLowerCase(), text, why: 'structural:' + sel });
        });
    });
    return out;
}
"""


_MODAL_TRIGGER_HINTS = (
    "預約", "諮詢", "聯絡我們", "聯繫我們", "聯絡", "聯繫",
    "預定", "報名", "申請", "我要詢問", "詢問",
    "立即諮詢", "馬上預約", "免費諮詢",
    "掛號", "看診", "訂位",
    "索取", "試聽", "試讀", "試用", "Demo",
    "應徵", "投遞", "報價",
    "申辦", "意見", "問卷", "意見回饋", "回饋",
    "我有興趣", "來電", "線上", "立即報名",
    "contact us", "contact", "get in touch", "request",
    "book now", "book a", "enquire", "inquiry", "demo",
    "subscribe", "register", "sign up",
)


# Never click candidates whose text contains these words — operating against
# real production sites, a click could bill, charge, delete, or ship something.
# Match is case-insensitive substring on innerText / aria-label.
_DESTRUCTIVE_KEYWORDS = (
    # zh-TW: payment / purchase / delete / cancel-account / confirm
    "付款", "結帳", "下單", "購買", "購物車", "立即購買", "刪除", "移除",
    "取消訂閱", "停用", "註銷", "註銷帳號", "刪除帳號", "登出", "確認送出",
    "送出申請", "確認購買", "立即付款", "立即捐款", "捐款",
    # en: payment / purchase / delete / unsubscribe / submit
    "pay", "checkout", "buy now", "purchase", "order now", "place order",
    "delete", "remove", "deactivate", "close account", "unsubscribe",
    "donate", "logout", "log out", "sign out", "confirm purchase",
)


_FIND_TEXT_TRIGGERS_JS = r"""
(hints) => {
    const out = [];
    const all = Array.from(document.querySelectorAll('button, a, [role="button"], [aria-haspopup], [data-bs-toggle], [data-toggle], [data-modal-target], [data-modal-trigger]'));
    all.forEach((el, i) => {
        // Combine all text-bearing attributes so destructive blacklist
        // sees aria-label / title / value alongside innerText.
        const text = [el.innerText, el.getAttribute('aria-label'), el.getAttribute('title'), el.value]
            .filter(Boolean).join(' ').trim();
        if (!text || text.length > 60) return;
        const lower = text.toLowerCase();
        for (const h of hints) {
            if (text.includes(h) || lower.includes(h.toLowerCase())) {
                out.push({ idx: i, tag: el.tagName.toLowerCase(), text: text.slice(0, 60), why: 'text:' + h });
                break;
            }
        }
    });
    return out;
}
"""


_FOCUS_AFTER_JS = r"""
() => {
    const ae = document.activeElement;
    if (!ae || ae === document.body) {
        return { tag: 'body', selector: 'body', isInvalidRequired: false };
    }
    const isRequired = ae.matches && (ae.matches('[required]') || ae.getAttribute('aria-required') === 'true');
    let isInvalid = false;
    try {
        if (ae.matches(':invalid')) isInvalid = true;
    } catch (e) {}
    if (ae.getAttribute('aria-invalid') === 'true') isInvalid = true;
    let sel = ae.tagName.toLowerCase();
    if (ae.id) sel += '#' + ae.id;
    else if (ae.name) sel += '[name="' + ae.name + '"]';
    return {
        tag: ae.tagName.toLowerCase(),
        selector: sel,
        isInvalidRequired: isRequired && isInvalid,
    };
}
"""


_CLICK_BY_INDEX_JS = r"""
(idx) => {
    const all = Array.from(document.querySelectorAll('button, a, [role="button"], [aria-haspopup], [data-bs-toggle], [data-toggle], [data-modal-target], [data-modal-trigger]'));
    const el = all[idx];
    if (!el) return false;
    el.click();
    return true;
}
"""


def _has_usable_form(forms_meta: list) -> bool:
    return any(f.get("requiredCount", 0) > 0 and f.get("hasSubmit") for f in forms_meta)


def _submit_skip_reason(meta: dict) -> str:
    """Why an empty submit must not be attempted on this form (empty = safe to try).

    Clicking submit on someone else's production site is only safe because the
    browser refuses to submit while a native `required` field is empty. Two
    common markups void that guarantee, and both are *more* likely on forms
    with accessibility problems — which is exactly the population this probe
    is aimed at:

      * `novalidate` turns native validation off wholesale.
      * `aria-required="true"` without the native attribute never triggers it.

    Either way the click posts a real empty record. We refuse, and record the
    reason so the rule can flag it for a human instead of passing silently.
    """
    if meta.get("noValidate"):
        return "表單帶 novalidate，空送不會被瀏覽器擋下"
    if not meta.get("nativeRequiredCount"):
        return "必填只以 aria-required 標示，沒有原生 required，空送不會被瀏覽器擋下"
    return ""


def _is_destructive(text: str) -> bool:
    if not text:
        return False
    low = text.lower()
    return any(kw in text or kw.lower() in low for kw in _DESTRUCTIVE_KEYWORDS)


def _left_the_document(before: str, after: str) -> bool:
    """Did a click actually navigate, or only move within the same document?

    Compared against the URL as it was *immediately before the click* — not
    against the page's original address. On the shared-browser path the form
    probe inherits a page the earlier probes already touched, and the dialog
    probe activates the skip link, which parks the URL on `#main-content`.
    Measuring against the original address made that leftover fragment read as
    "the click navigated away" before any click had happened, so every
    candidate was reverted and no modal form was ever found. A site with a
    working skip link broke the probe on every page.

    A fragment-only change is same-document: the modal is still open.
    """
    a, b = urlsplit(before), urlsplit(after)
    return (a.scheme, a.netloc, a.path, a.query) != (b.scheme, b.netloc, b.path, b.query)


def _try_open_modal_forms(page, original_url: str, *, max_attempts: int = 3) -> None:
    """Try structural triggers first (ARIA / data attributes), then text hints.
    Click up to max_attempts candidates; revert if URL navigates away.
    Skips any candidate whose visible text contains a destructive keyword
    (purchase / delete / unsubscribe / etc.) — clicking those on production
    sites can charge, ship, or destroy real data.
    """
    structural = page.evaluate(_FIND_STRUCTURAL_TRIGGERS_JS, list(_STRUCTURAL_TRIGGER_SELECTORS)) or []
    text_based = page.evaluate(_FIND_TEXT_TRIGGERS_JS, list(_MODAL_TRIGGER_HINTS)) or []
    seen_idx: set[int] = set()
    candidates: list[dict] = []
    for c in structural:
        if c["idx"] not in seen_idx and not _is_destructive(c.get("text", "")):
            seen_idx.add(c["idx"])
            candidates.append(c)
    for c in text_based:
        if c["idx"] not in seen_idx and not _is_destructive(c.get("text", "")):
            seen_idx.add(c["idx"])
            candidates.append(c)

    attempts = 0
    for cand in candidates:
        if attempts >= max_attempts:
            return
        attempts += 1
        try:
            before = page.url
            clicked = page.evaluate(_CLICK_BY_INDEX_JS, cand["idx"])
            if not clicked:
                continue
            page.wait_for_timeout(600)
            if _left_the_document(before, page.url):
                page.goto(original_url, wait_until="domcontentloaded", timeout=15000)
                try:
                    page.wait_for_load_state("networkidle", timeout=3000)
                except Exception:
                    pass
                continue
            forms_now = page.evaluate(_FORM_SELECTORS_JS) or []
            if _has_usable_form(forms_now):
                return
        except Exception:
            continue


def probe_forms_from_page(page, original_url: str, *, max_forms: int = 5,
                           try_modal_triggers: bool = False) -> list[FormProbeResult]:
    """Probe forms on an already-navigated Playwright page.

    Mutates page state (clicks modal triggers, submits forms) — caller should
    treat page as dirty afterwards. URL navigation is reverted in-place.
    """
    out: list[FormProbeResult] = []
    forms_meta = page.evaluate(_FORM_SELECTORS_JS) or []
    if try_modal_triggers and not _has_usable_form(forms_meta):
        _try_open_modal_forms(page, original_url)
        forms_meta = page.evaluate(_FORM_SELECTORS_JS) or []
    for meta in forms_meta[:max_forms]:
        idx = meta["index"]
        selector = meta["selector"]
        has_req = meta["requiredCount"] > 0
        input_count = int(meta.get("inputCount", 0))
        if not has_req or not meta["hasSubmit"]:
            out.append(FormProbeResult(
                index=idx, selector=selector, has_required=has_req,
                submit_clicked=False, error_focus_jumped=False,
                focus_after_submit_tag="", focus_after_submit_selector="",
                input_count=input_count,
            ))
            continue
        skip = _submit_skip_reason(meta)
        if skip:
            out.append(FormProbeResult(
                index=idx, selector=selector, has_required=True,
                submit_clicked=False, error_focus_jumped=False,
                focus_after_submit_tag="", focus_after_submit_selector="",
                input_count=input_count, submit_skipped_reason=skip,
            ))
            continue
        try:
            page.evaluate(f"""
                () => {{
                    const f = document.querySelectorAll('form')[{idx}];
                    if (!f) return;
                    const sb = f.querySelector('button[type="submit"], input[type="submit"], button:not([type])');
                    if (sb) sb.click();
                }}
            """)
            page.wait_for_timeout(300)
            focus = page.evaluate(_FOCUS_AFTER_JS) or {}
            try:
                err = page.evaluate(_ERROR_TEXT_AFTER_SUBMIT_JS, idx) or {}
            except Exception:
                err = {}
            out.append(FormProbeResult(
                index=idx,
                selector=selector,
                has_required=True,
                submit_clicked=True,
                error_focus_jumped=bool(focus.get("isInvalidRequired")),
                focus_after_submit_tag=focus.get("tag", ""),
                focus_after_submit_selector=focus.get("selector", ""),
                error_text_found=bool(err.get("found")),
                error_text_sample=(err.get("sample") or "")[:200],
                input_count=input_count,
            ))
        except Exception as e:
            out.append(FormProbeResult(
                index=idx, selector=selector, has_required=True,
                submit_clicked=False, error_focus_jumped=False,
                focus_after_submit_tag="", focus_after_submit_selector="",
                input_count=input_count,
                error=f"{type(e).__name__}: {e}",
            ))
    return out


def probe_forms(page_url: str, *, max_forms: int = 5, timeout_ms: int = 30000,
                 ua: str | None = None, try_modal_triggers: bool = False,
                 color_scheme: str | None = None
                 ) -> list[FormProbeResult]:
    """Standalone: open own browser, navigate, probe. Used when no shared session."""
    from ._session import standalone_page
    from .._security import require_safe_http_url
    with standalone_page(ua=ua, color_scheme=color_scheme) as page:
        page.goto(page_url, wait_until="domcontentloaded", timeout=timeout_ms)
        require_safe_http_url(page.url)  # redirect may have landed on an internal host
        try:
            page.wait_for_load_state("networkidle", timeout=5000)
        except Exception:
            pass
        return probe_forms_from_page(page, page_url, max_forms=max_forms,
                                      try_modal_triggers=try_modal_triggers)
