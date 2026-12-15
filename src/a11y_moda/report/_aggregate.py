"""Aggregation helpers — group issues by rule / WCAG guideline / URL."""
from __future__ import annotations

from ..models import ScanReport


def aggregate_by_rule(scan: ScanReport) -> list[dict]:
    """One entry per rule_id with affected pages and counts."""
    agg: dict[str, dict] = {}
    for page in scan.pages:
        for issue in page.issues:
            rec = agg.setdefault(issue.rule_id, {
                "rule_id": issue.rule_id,
                "guideline": issue.guideline,
                "level": int(issue.level),
                "desc": issue.desc,
                "status": issue.status,
                "pages": [],
            })
            rec["pages"].append((page.url, issue.message, issue.snippet))
    rows = list(agg.values())
    status_order = {"fail": 0, "info": 1, "caveat": 2, "pass": 3}
    rows.sort(key=lambda r: (status_order.get(r["status"], 9), -len(r["pages"]), r["rule_id"]))
    return rows


def aggregate_by_wcag(scan: ScanReport) -> list[dict]:
    """Group by WCAG guideline (e.g. 1.4.3, 2.4.4)."""
    agg: dict[str, dict] = {}
    for page in scan.pages:
        for issue in page.issues:
            rec = agg.setdefault(issue.guideline, {
                "guideline": issue.guideline,
                "level": int(issue.level),
                "rule_ids": set(),
                "pages": set(),
                "fail_count": 0,
                "info_count": 0,
                "caveat_count": 0,
            })
            rec["rule_ids"].add(issue.rule_id)
            rec["pages"].add(page.url)
            if issue.status == "fail":
                rec["fail_count"] += 1
            elif issue.status == "info":
                rec["info_count"] += 1
            elif issue.status == "caveat":
                rec["caveat_count"] += 1
    rows = list(agg.values())
    for r in rows:
        r["rule_ids"] = sorted(r["rule_ids"])
        r["pages"] = sorted(r["pages"])
    rows.sort(key=lambda r: (-r["fail_count"], -r["info_count"], r["guideline"]))
    return rows


def aggregate_by_url(scan: ScanReport) -> list[dict]:
    """Per-page summary with rule IDs only (compact)."""
    out = []
    for p in scan.pages:
        rule_ids = sorted({i.rule_id for i in p.issues})
        out.append({
            "url": p.url,
            "status_code": p.status_code,
            "fetch_error": p.fetch_error,
            "fail": sum(1 for i in p.issues if i.status == "fail"),
            "info": sum(1 for i in p.issues if i.status == "info"),
            "caveat": sum(1 for i in p.issues if i.status == "caveat"),
            "issues": p.issues,
            "rule_ids": rule_ids,
        })
    out.sort(key=lambda r: (-r["fail"], -r["info"], r["url"]))
    return out


# ── 判定基準（spec baselines）────────────────────────────────────────
# 110.07 跟 115.11 的檢測碼表不同，「幾條不過」有兩個答案：依適用至
# 2026-11-29 的 110.07 算一個，依 2026-11-30 起適用的 115.11 算另一個。
# `--spec both` 時報告同時給兩個；預設只給 115.11。
#
# 刻意不看今天是幾號。若行為隨日曆改變，同一份輸入會在不同日子產生不同
# 報告，CI 就無法對帳。給哪幾個基準只由 `--spec` 決定。標籤也只寫日期、
# 不寫「現行」，這樣換版日前後讀起來都對。

_SPEC_CURRENT = "115.11"
_SPEC_LEGACY = "110.07"
_SPEC_LOCAL = "local"

SPEC_LABELS = {
    _SPEC_CURRENT: "115.11（2026-11-30 起適用）",
    _SPEC_LEGACY: "110.07（適用至 2026-11-29）",
    _SPEC_LOCAL: "自訂稽核項（非 MODA 公布碼表）",
}


def _counts(issues) -> dict:
    return {
        "fail": sum(1 for i in issues if i.status == "fail"),
        "info": sum(1 for i in issues if i.status == "info"),
        "caveat": sum(1 for i in issues if i.status == "caveat"),
        "rules": len({i.rule_id for i in issues}),
    }


def spec_baselines(scan: ScanReport) -> dict:
    """Per-version totals plus what the 115.11 switch-over changes.

    `current` counts codes 115.11 publishes; `legacy` adds the codes 110.07
    published that 115.11 removed. Local audit items are reported separately
    and counted toward neither — mixing them into a compliance total makes the
    number impossible to reconcile against the specification.
    """
    view = getattr(scan, "spec", "both")
    all_issues = [i for p in scan.pages for i in p.issues]
    by_spec: dict[str, list] = {_SPEC_CURRENT: [], _SPEC_LEGACY: [], _SPEC_LOCAL: []}
    for i in all_issues:
        by_spec.setdefault(getattr(i, "spec", _SPEC_CURRENT), []).append(i)

    current = by_spec[_SPEC_CURRENT]
    retired = by_spec[_SPEC_LEGACY]

    def _rule_tally(issues):
        out: dict[str, int] = {}
        for i in issues:
            if i.status == "fail":
                out[i.rule_id] = out.get(i.rule_id, 0) + 1
        return [{"rule_id": r, "count": n} for r, n in sorted(out.items(), key=lambda kv: (-kv[1], kv[0]))]

    if view != "both":
        # The pages were already filtered to one version, so the other
        # version's total cannot be computed from them. Leave it out rather
        # than print a number that only looks like a 110.07 / 115.11 count.
        kept = current + retired
        return {
            "view": view,
            "headline": view,
            "switch_date": "2026-11-30",
            "baselines": {
                view: {"label": SPEC_LABELS[view], **_counts(kept)},
                _SPEC_LOCAL: {"label": SPEC_LABELS[_SPEC_LOCAL], **_counts(by_spec[_SPEC_LOCAL])},
            },
            "switch_impact": None,
        }

    new_ids = _new_in_115(scan)
    shared = [i for i in current if i.rule_id not in new_ids]

    return {
        "view": "both",
        "headline": _SPEC_CURRENT,
        "switch_date": "2026-11-30",
        "baselines": {
            # 115.11 基準：只算它公布的碼
            _SPEC_CURRENT: {"label": SPEC_LABELS[_SPEC_CURRENT], **_counts(current)},
            # 110.07 基準 = 兩版共通 + 115.11 移除的那些；115.11 才新增的不算，
            # 這樣跟 `--spec 110.07` 單獨跑出來的數字一致。
            _SPEC_LEGACY: {"label": SPEC_LABELS[_SPEC_LEGACY], **_counts(shared + retired)},
            _SPEC_LOCAL: {"label": SPEC_LABELS[_SPEC_LOCAL], **_counts(by_spec[_SPEC_LOCAL])},
        },
        "switch_impact": {
            # 11/30 起這些碼不存在，這些項目會從報告消失
            "retired": _rule_tally(retired),
            # 115.11 才有的碼；110.07 基準下不算
            "added": _rule_tally([i for i in current if i.rule_id in new_ids]),
        },
    }


def _new_in_115(scan: ScanReport) -> set[str]:
    """Rule ids that only 115.11 publishes.

    Derived from the registry rather than a hard-coded list, so adding a rule
    cannot silently drop out of the switch-over summary.
    """
    from ..rules import all_rules
    from ..models import Level
    try:
        from .._spec_tables import codes_only_in_115
    except Exception:
        return set()
    known = {r.meta.rule_id for r in all_rules(Level.AAA)}
    return codes_only_in_115() & known
