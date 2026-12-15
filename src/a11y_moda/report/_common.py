"""Status badges + colors shared by MD and HTML renderers."""
from __future__ import annotations
from typing import Literal

from ..models import ScanReport


GroupBy = Literal["rule", "wcag", "url"]


STATUS_BADGE = {
    "fail": "🔴 FAIL",
    "info": "🟡 INFO",
    "caveat": "⚠️ CAVEAT",
    "pass": "✅ PASS",
}

STATUS_COLOR = {
    "fail": "#d32f2f",
    "info": "#fbc02d",
    "caveat": "#ed6c02",
    "pass": "#2e7d32",
}


def site_totals(scan: ScanReport) -> dict:
    fail = info = caveat = 0
    for p in scan.pages:
        for i in p.issues:
            if i.status == "fail":
                fail += 1
            elif i.status == "info":
                info += 1
            elif i.status == "caveat":
                caveat += 1
    return {"fail": fail, "info": info, "caveat": caveat}


def spec_lines(scan) -> list[tuple[str, str]]:
    """判定基準區塊的內容，(標籤, 說明) 成對回傳。

    一份無障礙報告沒寫依據哪一版規範，本身就不合格 —— 尤其在換版期間，
    「幾條不過」有兩個答案。渲染層拿這份資料鋪成表格或清單。
    """
    from ._aggregate import spec_baselines
    b = spec_baselines(scan)
    base = b["baselines"]
    out: list[tuple[str, str]] = []
    for key in ("115.11", "110.07"):
        if key not in base:
            continue                     # --spec 只選一版時，另一版不列
        d = base[key]
        mark = "（主）" if b["view"] == "both" and key == b["headline"] else ""
        out.append((f'{d["label"]}{mark}',
                    f'🔴 {d["fail"]} fail · 🟡 {d["info"]} info · ⚠️ {d["caveat"]} caveat'
                    f'（涵蓋 {d["rules"]} 條檢測碼）'))
    loc = base["local"]
    if loc["rules"]:
        out.append((loc["label"],
                    f'🔴 {loc["fail"]} fail · 🟡 {loc["info"]} info · ⚠️ {loc["caveat"]} caveat'
                    f'（{loc["rules"]} 條，不計入任一基準）'))
    return out


def spec_switch_lines(scan) -> list[str]:
    """2026-11-30 換版對這次掃描結果的具體影響。"""
    from ._aggregate import spec_baselines
    b = spec_baselines(scan)
    imp = b["switch_impact"]
    if imp is None:
        other = "110.07" if b["view"] == "115.11" else "115.11"
        return [f'本報告只依 {b["view"]} 判定。要對照 {other} 以及兩版的差異，'
                f'請加 --spec both。']
    out: list[str] = []
    if imp["retired"]:
        items = " · ".join(f'{r["rule_id"]} ×{r["count"]}' for r in imp["retired"])
        out.append(f'{b["switch_date"]} 起不再適用：{items}')
    if imp["added"]:
        items = " · ".join(f'{r["rule_id"]} ×{r["count"]}' for r in imp["added"])
        out.append(f'{b["switch_date"]} 起才適用：{items}')
    if not out:
        out.append(f'{b["switch_date"]} 換版不影響本次結果。')
    return out
