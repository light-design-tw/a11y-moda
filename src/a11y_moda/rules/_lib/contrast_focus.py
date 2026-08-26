"""Shared helpers and constants."""
from __future__ import annotations
from bs4 import BeautifulSoup
from ...models import Level, PageReport
from ..base import Rule, RuleMeta, register


_AA_NORMAL = 4.5

_AA_LARGE = 3.0

_AAA_NORMAL = 7.0

_AAA_LARGE = 4.5

def _contrast_issues(samples, normal_threshold: float, large_threshold: float):
    bad = []
    for s in samples:
        if getattr(s, "unmeasurable", False):
            continue
        threshold = large_threshold if s.is_large_text else normal_threshold
        if s.ratio < threshold:
            bad.append((s, threshold))
    return bad

def _unmeasurable_samples(samples):
    return [s for s in samples if getattr(s, "unmeasurable", False)]



def focus_ring_contrast(stop) -> float | None:
    """Contrast between a focus indicator and the surface it is drawn on.

    Returns None when it cannot be computed — a box-shadow-only indicator, a
    gradient behind the ring, or an unparseable colour. The caller reports
    those as caveat rather than guessing, the same way text contrast does.
    """
    from ...tools.contrast import composite_over, contrast_ratio, parse_css_color

    ring = parse_css_color(getattr(stop, "outline_color", "") or "")
    behind = parse_css_color(getattr(stop, "outline_against_bg", "") or "")
    if not ring or not behind:
        return None
    if getattr(stop, "outline_width", 0) <= 0:
        return None  # box-shadow-only; thickness rule already surfaces it
    base = behind[:3]
    solid_ring = composite_over(ring, base) if ring[3] < 1 else ring[:3]
    return contrast_ratio(solid_ring, base)
