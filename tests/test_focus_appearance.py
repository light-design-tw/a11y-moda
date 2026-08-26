"""Focus indicator: thickness is not visibility (2.4.13).

Measured by hand on light-design.com.tw 2026-08-27: two of 35 focusable
elements had a focus ring below 3:1 against what it is drawn on, and the scan
reported neither. Two separate causes, both pinned here.
"""
from __future__ import annotations

import pytest

from a11y_moda.rules._lib.contrast_focus import focus_ring_contrast
from a11y_moda.tools.tab_walk import FocusStop


def _stop(color: str, against: str, *, offset: float = 2.0, width: float = 2.0) -> FocusStop:
    return FocusStop(index=0, tag="a", selector="a.button", text="x",
                     has_visible_outline=True, in_viewport=True,
                     outline_width=width, outline_color=color,
                     outline_offset=offset, outline_against_bg=against)


class TestFocusRingContrast:
    def test_brand_ring_on_a_dark_section_is_weak(self):
        """Real case: the same blue reads 8.11 on the light body, 1.93 here."""
        r = focus_ring_contrast(_stop("rgb(10, 71, 176)", "rgb(32, 34, 37)"))
        assert r is not None and round(r, 2) == 1.93

    def test_translucent_ring_is_composited_before_measuring(self):
        """A deliberately soft 25% ring measures 1.54, not the opaque colour's value."""
        r = focus_ring_contrast(_stop("rgba(10, 71, 176, 0.25)", "rgb(252, 253, 254)"))
        assert r is not None and round(r, 2) == 1.54

    def test_same_ring_passes_on_the_light_surface(self):
        r = focus_ring_contrast(_stop("rgb(10, 71, 176)", "rgb(255, 255, 255)"))
        assert r is not None and r >= 3.0

    def test_box_shadow_only_indicator_is_unmeasurable(self):
        """Report caveat rather than guess — same discipline as text contrast."""
        assert focus_ring_contrast(_stop("rgb(10, 71, 176)", "rgb(255,255,255)", width=0)) is None

    def test_unparseable_colour_is_unmeasurable(self):
        assert focus_ring_contrast(_stop("", "rgb(255,255,255)")) is None


class TestWalkTerminates:
    """Regression: the Tab walk stopped at the first look-alike element.

    The loop keyed repeats on `tag|selector|text`, so a navigation bar with
    several identically-labelled links ended the walk a dozen stops in — on
    light-design.com.tw it saw 11 of 35 focusables, hiding every focus problem
    further down the page.
    """

    def test_duplicate_labels_do_not_end_the_walk(self):
        from a11y_moda.tools import tab_walk

        pressed = {"n": 0}
        # Three visually identical links, then a distinct one, then a repeat of
        # the first position — only the last is a genuine cycle.
        script = [
            {"tag": "a", "selector": "a.button", "text": "了解更多", "bbox": [0, 0, 80, 30]},
            {"tag": "a", "selector": "a.button", "text": "了解更多", "bbox": [0, 40, 80, 30]},
            {"tag": "a", "selector": "a.button", "text": "了解更多", "bbox": [0, 80, 80, 30]},
            {"tag": "button", "selector": "button.send", "text": "送出", "bbox": [0, 120, 80, 30]},
            {"tag": "a", "selector": "a.button", "text": "了解更多", "bbox": [0, 0, 80, 30]},
        ]

        class _FakePage:
            keyboard = type("K", (), {"press": staticmethod(lambda _k: None)})()

            def evaluate(self, js, *a):
                if "document.body.focus" in js:
                    return None
                i = pressed["n"]
                pressed["n"] += 1
                if i >= len(script):
                    return None
                return {**script[i], "hasVisibleOutline": True, "inViewport": True,
                        "outlineWidth": 2, "outlineColor": "rgb(0,0,0)",
                        "outlineOffset": 2, "outlineAgainstBg": "rgb(255,255,255)",
                        "obscured": False, "obscuredFully": False}

        stops = tab_walk.walk_tab_stops_from_page(_FakePage(), max_stops=10)
        assert len(stops) == 4, [s.text for s in stops]
        assert stops[-1].text == "送出", "the walk must reach past the look-alikes"
