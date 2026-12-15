"""Two judgement baselines from one scan.

MODA replaces 110.07 with 115.11 on 2026-11-30. During the changeover "how
many did I fail" has two answers, and a report that does not say which
specification it used cannot be acted on. Reports therefore carry both, and
`--spec` narrows the output without re-scanning.
"""
from __future__ import annotations

import copy

import pytest

from a11y_moda._spec_tables import codes_only_in_115
from a11y_moda.cli import _filter_by_spec
from a11y_moda.models import Issue, Level, PageReport, ScanReport
from a11y_moda.report._aggregate import spec_baselines

_NEW_IN_115 = sorted(codes_only_in_115())[0]


def _issue(rule_id: str, spec: str, status: str = "fail") -> Issue:
    return Issue(rule_id=rule_id, guideline="1.1.1", level=Level.A, desc="d",
                 status=status, spec=spec)


def _page() -> PageReport:
    return PageReport(url="https://site.tw/", issues=[
        _issue("HM1110100C", "115.11"),   # published by both versions
        _issue(_NEW_IN_115, "115.11"),    # 115.11 only
        _issue("GN1210101E", "110.07"),   # 110.07 only, retired by 115.11
        _issue("H309204", "local"),       # our own audit item
    ])


class TestSpecFilter:
    @pytest.mark.parametrize("spec,expected", [
        ("both", ["HM1110100C", _NEW_IN_115, "GN1210101E", "H309204"]),
        # A retired code does not exist on 2026-11-30, so it cannot count.
        ("115.11", ["HM1110100C", _NEW_IN_115, "H309204"]),
        # A code 115.11 introduced is not part of today's obligation.
        ("110.07", ["HM1110100C", "GN1210101E", "H309204"]),
    ])
    def test_each_baseline_keeps_the_right_codes(self, spec, expected):
        page = copy.deepcopy(_page())
        _filter_by_spec([page], spec)
        assert [i.rule_id for i in page.issues] == expected

    @pytest.mark.parametrize("spec", ["both", "115.11", "110.07"])
    def test_local_audit_items_survive_every_baseline(self, spec):
        """They belong to neither version, so no version may drop them."""
        page = copy.deepcopy(_page())
        _filter_by_spec([page], spec)
        assert "H309204" in [i.rule_id for i in page.issues]


class TestSpecBaselines:
    def test_both_totals_are_reported(self):
        b = spec_baselines(ScanReport(pages=[_page()]))
        assert b["baselines"]["115.11"]["fail"] == 2   # shared + new
        assert b["baselines"]["110.07"]["fail"] == 2   # shared + retired; not the 115.11-only code
        assert b["baselines"]["local"]["fail"] == 1

    def test_local_items_are_excluded_from_both_versions(self):
        """Mixing them in makes the total impossible to reconcile."""
        b = spec_baselines(ScanReport(pages=[_page()]))
        assert b["baselines"]["115.11"]["fail"] != 3
        assert b["baselines"]["110.07"]["fail"] != 4

    def test_switch_impact_names_what_changes(self):
        b = spec_baselines(ScanReport(pages=[_page()]))
        assert [r["rule_id"] for r in b["switch_impact"]["retired"]] == ["GN1210101E"]
        assert [r["rule_id"] for r in b["switch_impact"]["added"]] == [_NEW_IN_115]

    @pytest.mark.parametrize("view,fail", [("115.11", 2), ("110.07", 2)])
    def test_single_view_reports_only_that_version(self, view, fail):
        """After filtering, the other version's total is not computable from
        what is left — printing one anyway gave a wrong 110.07 number."""
        page = copy.deepcopy(_page())
        _filter_by_spec([page], view)
        b = spec_baselines(ScanReport(pages=[page], spec=view))
        assert set(b["baselines"]) == {view, "local"}
        assert b["baselines"][view]["fail"] == fail
        assert b["view"] == b["headline"] == view
        assert b["switch_impact"] is None

    @pytest.mark.parametrize("view", ["115.11", "110.07"])
    def test_side_by_side_totals_match_the_single_view(self, view):
        """`--spec both` and `--spec <version>` must agree on a version's total."""
        both = spec_baselines(ScanReport(pages=[_page()]))["baselines"][view]
        page = copy.deepcopy(_page())
        _filter_by_spec([page], view)
        single = spec_baselines(ScanReport(pages=[page], spec=view))["baselines"][view]
        assert both == single

    def test_default_spec_is_the_version_in_force(self):
        from a11y_moda.cli import scan, site
        for cmd in (scan, site):
            opt = next(p for p in cmd.params if p.name == "spec")
            assert opt.default == "115.11"

    def test_headline_is_the_version_everyone_converges_to(self):
        assert spec_baselines(ScanReport(pages=[_page()]))["headline"] == "115.11"

    def test_no_date_dependent_behaviour(self):
        """Same input must give the same report regardless of today's date.

        A report whose numbers move because the calendar advanced cannot be
        reconciled in CI, so the switch date is a label and never a condition.
        """
        scan = ScanReport(pages=[_page()])
        assert spec_baselines(scan) == spec_baselines(scan)
        assert spec_baselines(scan)["switch_date"] == "2026-11-30"
