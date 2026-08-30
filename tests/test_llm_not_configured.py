"""A report must not look complete when a whole class of rules never ran.

44 of the 146 rules judge meaning rather than structure, so they need a model.
Without one they returned immediately and wrote nothing — the report then
looked identical to a run where those checks had passed. "Not checked" and
"no problem found" are the same shape on paper, and the second one is the
dangerous reading.

Silence is not a result. A run without a model must say so in the report,
or the reader cannot tell coverage from a clean bill of health.
"""
from __future__ import annotations

import pytest
from bs4 import BeautifulSoup

from a11y_moda.models import Level, PageReport
from a11y_moda.rules import all_rules
from a11y_moda.rules.base import RuleContext
from a11y_moda.scanner import _run_rules

_HTML = "<!doctype html><html lang='zh-Hant'><body><h1>標題</h1><p>內文</p></body></html>"
_NOTE = "LLM_NOT_CONFIGURED"


def _run(*, with_llm: bool) -> PageReport:
    report = PageReport(url="https://site.tw/")
    ctx = RuleContext()
    if with_llm:
        class _Stub:
            def judge(self, system, user, **kw):
                return "VERDICT: pass\nREASON: stub"
        ctx.llm = _Stub()
    _run_rules(list(all_rules(Level.AAA)), BeautifulSoup(_HTML, "html.parser"),
               report, html=_HTML, url="https://site.tw/", ctx=ctx)
    return report


def _notes(report: PageReport):
    return [i for i in report.issues if i.rule_id == _NOTE]


class TestSkippedLLMRulesAreVisible:
    def test_note_appears_when_no_model_is_configured(self):
        assert len(_notes(_run(with_llm=False))) == 1

    def test_note_is_a_caveat_not_a_failure(self):
        """Not checked is not the same as failed; it must not inflate fail counts."""
        note = _notes(_run(with_llm=False))[0]
        assert note.status == "caveat"

    def test_note_states_how_many_rules_were_skipped(self):
        note = _notes(_run(with_llm=False))[0]
        expected = sum(1 for r in all_rules(Level.AAA) if getattr(r, "uses_llm", False))
        assert expected > 0
        assert str(expected) in note.message

    def test_note_says_how_to_enable_them(self):
        note = _notes(_run(with_llm=False))[0]
        assert "--llm-base-url" in note.message and "--llm-model" in note.message

    def test_no_note_once_a_model_is_configured(self):
        assert _notes(_run(with_llm=True)) == []

    def test_only_one_note_per_page(self):
        """One line per page, not one per skipped rule — 44 copies is noise."""
        assert len(_notes(_run(with_llm=False))) == 1
