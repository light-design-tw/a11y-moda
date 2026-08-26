"""Rules whose scope had drifted from their 115.11 code text.

Found 2026-08-26 by reconciling every rule's `desc` against the published
115.11 table. Each of these checked less than the code requires, so a page
could pass while still violating the specification — the failure mode that
matters most, because nothing in the report says anything is missing.

Each test names the clause the old implementation dropped.
"""
from __future__ import annotations

import pytest
from bs4 import BeautifulSoup

from a11y_moda.models import Level, PageReport
from a11y_moda.rules import all_rules
from a11y_moda.rules.base import RuleContext

_RULES = {r.meta.rule_id: r for r in all_rules(Level.AAA)}


def _run(rule_id: str, body: str, url: str = "https://site.tw/page", ctx=None):
    html = f"<!doctype html><html lang='zh-Hant'><body>{body}</body></html>"
    report = PageReport(url=url)
    _RULES[rule_id].check(BeautifulSoup(html, "html.parser"), report,
                          html=html, url=url, ctx=ctx or RuleContext())
    return report.issues


_CAPTCHA = '<img src="/captcha.png" alt="驗證碼"><input name="c">'


class TestCaptchaNeedsSecondModality:
    """GN1110111E — 另一個運用「不同形式」的人機驗證，不是任何替代聯絡管道。"""

    @pytest.mark.parametrize("label,extra", [
        ("audio element", '<audio src="a.mp3"></audio>'),
        ("switch control", "<button>語音驗證碼</button>"),
        ("english switch", "<button>Get an audio challenge</button>"),
    ])
    def test_second_modality_passes(self, label, extra):
        assert not _run("GN1110111E", f"<form>{_CAPTCHA}{extra}</form>"), label

    def test_third_party_widget_with_builtin_audio_passes(self):
        body = '<form><iframe src="https://www.google.com/recaptcha/api2/anchor"></iframe></form>'
        assert not _run("GN1110111E", body)

    def test_visual_only_fails(self):
        issues = _run("GN1110111E", f"<form>{_CAPTCHA}</form>")
        assert issues and issues[0].status == "fail"

    def test_contact_channel_is_not_a_second_captcha(self):
        """A service phone number used to pass this rule outright."""
        body = f'<form>{_CAPTCHA}<p>看不清楚請洽客服 02-1234-5678</p></form>'
        issues = _run("GN1110111E", body)
        assert issues, "a contact channel must not satisfy the code"
        assert issues[0].status == "caveat", "…but it is not a clear-cut failure either"


class TestRequiredFieldErrorGuidance:
    """GN2330300E — 文字描述 *並* 跳轉機制，兩者都要。"""

    class _Sim:
        selector = "form#c"
        has_required = True
        submit_clicked = True
        focus_after_submit_tag = "body"
        focus_after_submit_selector = ""
        input_count = 3

        def __init__(self, jumped, text_found):
            self.error_focus_jumped = jumped
            self.error_text_found = text_found
            self.error_text_sample = "請填寫姓名" if text_found else ""

    @pytest.mark.parametrize("jumped,text,expected", [
        (True, True, False),    # both obligations met
        (True, False, True),    # jump only — the clause that used to pass
        (False, True, True),
        (False, False, True),
    ])
    def test_both_clauses_required(self, jumped, text, expected):
        ctx = RuleContext()
        ctx.form_sims = [self._Sim(jumped, text)]
        assert bool(_run("GN2330300E", "<form></form>", ctx=ctx)) is expected


class TestLocationIndicated:
    """HM3240800E — 導覽工具指明所在位置；麵包屑只是其中一種做法。"""

    @pytest.mark.parametrize("label,body", [
        ("breadcrumb nav", '<nav aria-label="breadcrumb"><a href="/">首頁</a></nav>'),
        ("breadcrumb class", '<ol class="breadcrumb"><li><a href="/">首頁</a></li></ol>'),
        ("aria-current in nav", '<nav><a href="/a">A</a><a href="/b" aria-current="page">B</a></nav>'),
        ("site map link", '<footer><a href="/sitemap">網站導覽</a></footer>'),
    ])
    def test_any_location_mechanism_passes(self, label, body):
        assert not _run("HM3240800E", body), label

    def test_nothing_at_all_is_flagged(self):
        assert _run("HM3240800E", "<div>內容</div>")

    def test_home_page_is_exempt(self):
        assert not _run("HM3240800E", "<div>內容</div>", url="https://site.tw/")


class TestSubmitReviewAppliesToAllForms:
    """GN3330602E — 「在所有情況中」。舊版套用 3.3.4 的法律/財務限縮條件。"""

    @pytest.mark.parametrize("label,body", [
        ("two-field contact form", '<form id="c"><input name="a"><input name="b"></form>'),
        ("registration form", '<form id="register"><input name="a"><input name="b"></form>'),
        ("newsletter signup", '<form class="newsletter"><input name="email"></form>'),
    ])
    def test_ordinary_forms_are_surfaced(self, label, body):
        issues = _run("GN3330602E", body)
        assert issues, f"{label} was skipped by the old topic filter"
        assert issues[0].status == "caveat", "the tool cannot walk the flow; say so"

    def test_single_field_search_stays_exempt(self):
        """The one deliberate narrowing: nothing to review in a search box."""
        assert not _run("GN3330602E", '<form class="search"><input type="search" name="q"></form>')

    def test_single_field_search_exempt_on_the_modal_path_too(self):
        """The exemption lived only in the static-DOM branch.

        A search box that only exists after a trigger is clicked arrives via
        ctx.form_sims instead, and was reported — caught dogfooding
        light-design.com.tw on 2026-08-26.
        """
        class _Sim:
            selector = "form.SiteSearch_search__icKYS:nth-of-type(1)"
            input_count = 1
            has_required = False
        ctx = RuleContext()
        ctx.form_sims = [_Sim()]
        assert not _run("GN3330602E", "<div></div>", ctx=ctx)
