"""GN1110111E rule."""
from __future__ import annotations
import re
from bs4 import BeautifulSoup, Tag
from ....models import Level, PageReport
from ...base import Rule, RuleMeta, register
from ...helpers import should_skip, truncate


_CAPTCHA_HINT_RE = re.compile(
    r"captcha|驗證碼|驗證圖|圖形驗證|recaptcha|hcaptcha|turnstile|geetest", re.IGNORECASE)

# Widgets that ship an audio challenge alongside the visual one. That IS a
# second CAPTCHA in a different modality, which is what the code asks for.
_BUILTIN_AUDIO_WIDGET_RE = re.compile(r"recaptcha|hcaptcha|turnstile", re.IGNORECASE)

# A control that switches the challenge to another modality.
_MODALITY_SWITCH_RE = re.compile(
    r"語音驗證|聲音驗證|語音驗證碼|播放驗證|聽取驗證|改用語音|切換.{0,4}驗證"
    r"|audio\s*(challenge|captcha|version)|play\s*(the\s*)?audio|listen.{0,12}code"
    r"|get an audio challenge",
    re.IGNORECASE,
)

# Contact channels. Reaching a human is a workaround, not a second CAPTCHA of a
# different form, so these no longer satisfy the code — they are reported with
# a different message because the fix is different.
_CONTACT_FALLBACK_RE = re.compile(
    r"客服|服務專線|洽詢專線|來電|電話|傳真|fax|電子郵件|mail", re.IGNORECASE)


@register
class CaptchaAlternative(Rule):
    """GN1110111E — every CAPTCHA needs a second CAPTCHA in a different form.

    The code text is specific:

        網頁上任何一個人機驗證(CAPTCHA)均至少有另一個運用不同形式的人機驗證(CAPTCHA)，
        且具有相同的目的與功能

    It asks for a second *CAPTCHA* of a different modality with the same
    purpose — not for any accessible escape hatch. Accepting a mailto: link or
    a service phone number passed pages where a blind user still cannot
    complete the form on their own, which is the outcome the code exists to
    prevent.
    """

    meta = RuleMeta(
        rule_id="GN1110111E",
        guideline="1.1.1",
        level=Level.A,
        desc="網頁上任何一個人機驗證(CAPTCHA)均至少有另一個運用不同形式的人機驗證(CAPTCHA)，且具有相同的目的與功能",
        source="extension",
    )

    def _check(self, soup: BeautifulSoup, report: PageReport, *, html: str, url: str, ctx) -> None:
        for el in self._candidates(soup):
            if should_skip(el):
                continue
            if self._second_modality(el):
                continue
            if self._contact_fallback(el):
                report.add(self._issue(
                    message="疑似 CAPTCHA 驗證，附近只找到聯絡管道（客服／電話／email）"
                            "而非另一種形式的人機驗證。本碼要求的是同目的、不同形式的第二種驗證"
                            "（例如語音驗證碼），請人工確認。",
                    snippet=truncate(str(el), 200),
                    status="caveat",
                ))
                return
            report.add(self._issue(
                message="疑似 CAPTCHA 驗證但未發現另一種形式的人機驗證"
                        "（語音驗證碼或等效機制），視障使用者無法自行通過。",
                snippet=truncate(str(el), 200),
            ))
            return

    @staticmethod
    def _candidates(soup: BeautifulSoup) -> list[Tag]:
        out: list[Tag] = []
        for el in soup.find_all(["img", "input", "canvas", "iframe"]):
            if not isinstance(el, Tag):
                continue
            cls = el.get("class") or []
            if isinstance(cls, str):
                cls = [cls]
            blob = " ".join([
                str(el.get("alt") or ""), str(el.get("src") or ""),
                str(el.get("title") or ""), str(el.get("aria-label") or ""),
                " ".join(str(c) for c in cls), str(el.get("id") or ""),
            ])
            if _CAPTCHA_HINT_RE.search(blob):
                out.append(el)
        return out

    @classmethod
    def _second_modality(cls, el: Tag) -> bool:
        widget_blob = str(el.get("src") or "") + " " + " ".join(
            str(c) for c in (el.get("class") or []))
        if _BUILTIN_AUDIO_WIDGET_RE.search(widget_blob):
            return True
        for scope in cls._scopes(el):
            if scope.find("audio"):
                return True
            if _MODALITY_SWITCH_RE.search(scope.get_text(" ", strip=True)):
                return True
        return False

    @classmethod
    def _contact_fallback(cls, el: Tag) -> bool:
        for scope in cls._scopes(el):
            for a in scope.find_all("a", href=True):
                if str(a.get("href") or "").lower().startswith(("mailto:", "tel:")):
                    return True
            if _CONTACT_FALLBACK_RE.search(scope.get_text(" ", strip=True)):
                return True
        return False

    @staticmethod
    def _scopes(el: Tag) -> list[Tag]:
        out, scope = [], el
        for _ in range(3):
            if not isinstance(scope, Tag):
                break
            out.append(scope)
            scope = scope.parent
        return out
