"""The empty-submit probe must not post real data to someone else's site.

The probe clicks a form's submit button with every field empty, then looks at
what the page did about it. That is only safe because the browser refuses to
submit while a native `required` field is blank. Two markups void the
guarantee, and both were reaching the click:

  * `<form novalidate>` switches native validation off wholesale;
  * `aria-required="true"` without the native attribute never triggers it.

Verified against a real browser on 2026-08-28 — both shapes navigated to the
form action, i.e. the site received an empty submission. Neither shape is
exotic: ARIA-only required marking is itself an accessibility defect, so the
forms most likely to be posted for real are the ones this tool exists to find.

Refusing to click is not the same as passing. A refused form must surface as a
caveat, otherwise "not checked" is reported as "no problem".
"""
from __future__ import annotations

import pytest
from bs4 import BeautifulSoup

from a11y_moda.models import Level, PageReport
from a11y_moda.rules import all_rules
from a11y_moda.rules.base import RuleContext
from a11y_moda.tools.form_probe import (FormProbeResult, _left_the_document,
                                        _submit_skip_reason)

_RULE = {r.meta.rule_id: r for r in all_rules(Level.AAA)}["GN2330300E"]


def _meta(*, native: int = 1, aria_total: int = 1, novalidate: bool = False) -> dict:
    return {"requiredCount": aria_total, "nativeRequiredCount": native,
            "noValidate": novalidate, "hasSubmit": True, "inputCount": 3}


class TestSubmitSkipReason:
    def test_native_required_form_is_safe_to_probe(self):
        assert _submit_skip_reason(_meta()) == ""

    def test_novalidate_is_refused(self):
        assert "novalidate" in _submit_skip_reason(_meta(novalidate=True))

    def test_aria_required_without_native_is_refused(self):
        reason = _submit_skip_reason(_meta(native=0, aria_total=2))
        assert "aria-required" in reason

    def test_novalidate_wins_over_a_native_required_field(self):
        """novalidate disables validation even when the attribute is present."""
        assert _submit_skip_reason(_meta(native=2, novalidate=True)) != ""


class TestModalTriggerNavigationCheck:
    """Whether a trigger click navigated must be judged against the URL right
    before that click.

    On the shared-browser path (`site --render`) the form probe inherits a page
    the earlier probes already used, and the dialog probe activates the skip
    link — parking the URL on `#main-content`. Comparing against the page's
    original address then reported "navigated away" before any click had
    happened: every candidate trigger was reverted, the modal it had just
    opened was thrown away, and no form inside a dialog was ever probed.
    Verified against a real browser on 2026-09-02: a form inside a dialog
    reappeared as soon as the comparison used the pre-click URL.

    A site with a working skip link broke this on every page, so the sites
    most likely to lose coverage were the ones already doing it right.
    """

    _URL = "https://site.tw/contact"

    def test_a_leftover_fragment_is_not_a_navigation(self):
        assert not _left_the_document(self._URL, self._URL + "#main-content")

    def test_an_unchanged_url_is_not_a_navigation(self):
        assert not _left_the_document(self._URL + "#main", self._URL + "#main")

    def test_a_fragment_change_while_a_fragment_is_already_set(self):
        assert not _left_the_document(self._URL + "#main", self._URL + "#dialog")

    @pytest.mark.parametrize("after", [
        "https://site.tw/booking",          # different path
        "https://site.tw/contact?sent=1",   # query added — a real submit
        "https://other.tw/contact",         # different host
        "http://site.tw/contact",           # scheme downgrade
    ])
    def test_a_real_navigation_is_detected(self, after):
        assert _left_the_document(self._URL + "#main-content", after)


def _run(sims: list[FormProbeResult]) -> list:
    html = "<!doctype html><html lang='zh-Hant'><body><form></form></body></html>"
    report = PageReport(url="https://site.tw/")
    ctx = RuleContext()
    ctx.form_sims = sims
    _RULE.check(BeautifulSoup(html, "html.parser"), report, html=html,
                url="https://site.tw/", ctx=ctx)
    return report.issues


def _sim(**kw) -> FormProbeResult:
    base = dict(index=0, selector="form#contact", has_required=True,
                submit_clicked=False, error_focus_jumped=False,
                focus_after_submit_tag="", focus_after_submit_selector="",
                input_count=3)
    base.update(kw)
    return FormProbeResult(**base)


class TestRefusedFormIsReported:
    @pytest.mark.parametrize("reason", [
        "表單帶 novalidate，空送不會被瀏覽器擋下",
        "必填只以 aria-required 標示，沒有原生 required，空送不會被瀏覽器擋下",
    ])
    def test_refused_form_becomes_a_caveat(self, reason):
        issues = _run([_sim(submit_skipped_reason=reason)])
        assert len(issues) == 1
        assert issues[0].status == "caveat"
        assert reason in issues[0].message

    def test_refused_form_is_not_reported_as_a_fail(self):
        issues = _run([_sim(submit_skipped_reason="表單帶 novalidate，空送不會被瀏覽器擋下")])
        assert not [i for i in issues if i.status == "fail"]

    def test_a_refusal_does_not_mask_a_real_fail_on_another_form(self):
        """The caveat continues the loop; a genuine defect further down still lands."""
        issues = _run([
            _sim(selector="form#a", submit_skipped_reason="表單帶 novalidate，空送不會被瀏覽器擋下"),
            _sim(selector="form#b", submit_clicked=True, error_focus_jumped=False,
                 focus_after_submit_tag="body", focus_after_submit_selector="body"),
        ])
        assert {i.status for i in issues} == {"caveat", "fail"}
        assert any("form#b" in i.message for i in issues if i.status == "fail")

    def test_probed_form_that_satisfies_both_obligations_is_silent(self):
        issues = _run([_sim(submit_clicked=True, error_focus_jumped=True,
                            error_text_found=True, error_text_sample="請填寫姓名")])
        assert issues == []


class TestEveryFormOnThePageIsReported:
    """A finding on one form must not end the rule for the rest of the page.

    Pages with several forms are ordinary — a header search box, a contact
    form, a newsletter signup. The reverse order of
    `test_a_refusal_does_not_mask_a_real_fail_on_another_form` was the case
    nothing covered, and it was broken: the fail branch ended with `return`,
    so the first defective form silenced every form after it. What went
    missing was the *caveats* — the report stopped saying "these were not
    checked" and said nothing at all, which is the failure mode this rule's
    refusal path exists to prevent.
    """

    _BROKEN = dict(submit_clicked=True, error_focus_jumped=False,
                   focus_after_submit_tag="body", focus_after_submit_selector="body")
    _REFUSED = "表單帶 novalidate，空送不會被瀏覽器擋下"

    def test_a_fail_does_not_mask_a_refusal_on_a_later_form(self):
        issues = _run([
            _sim(selector="form#a", **self._BROKEN),
            _sim(selector="form#b", submit_skipped_reason=self._REFUSED),
        ])
        assert [i.status for i in issues] == ["fail", "caveat"]
        assert any("form#b" in i.message for i in issues if i.status == "caveat")

    def test_two_defective_forms_are_both_named(self):
        issues = _run([
            _sim(selector="form#a", **self._BROKEN),
            _sim(selector="form#b", **self._BROKEN),
        ])
        assert len(issues) == 2
        named = " ".join(i.message for i in issues)
        assert "form#a" in named and "form#b" in named

    def test_a_passing_form_between_two_defective_ones_is_skipped_not_terminal(self):
        issues = _run([
            _sim(selector="form#a", **self._BROKEN),
            _sim(selector="form#ok", submit_clicked=True, error_focus_jumped=True,
                 error_text_found=True, error_text_sample="請填寫姓名"),
            _sim(selector="form#c", submit_skipped_reason=self._REFUSED),
        ])
        assert [i.status for i in issues] == ["fail", "caveat"]
        assert not any("form#ok" in i.message for i in issues)
