"""Colour histogram semantics, including boundaries and insertion-order ties."""

import numpy as np
import pytest

from football_tracking.adaptive_tracking import fast_appearance
from football_tracking.data.schemas import BoundingBoxXYXY
from football_tracking.tracking.schemas import TrackOutput


def track(box=(0, 0, 100, 100)):
    return TrackOutput.from_xyxy(1, "camera", 1, BoundingBoxXYXY(*box), 0.8, 2, "car")


def estimate_hsv(monkeypatch, pixels):
    hsv = np.asarray(pixels, dtype=np.uint8).reshape(-1, 10, 3)
    monkeypatch.setattr(fast_appearance.cv2, "cvtColor", lambda *_args: hsv)
    return fast_appearance._estimate_vehicle_color(np.zeros((100, 100, 3), np.uint8), track())


@pytest.mark.parametrize(
    ("hsv", "expected"),
    [
        ((0, 0, 24), None),
        ((0, 0, 25), "black"),
        ((0, 47, 67), "black"),
        ((0, 0, 68), "gray"),
        ((0, 0, 131), "gray"),
        ((0, 0, 132), "silver"),
        ((0, 0, 204), "silver"),
        ((0, 0, 205), "white"),
        ((0, 0, 255), "white"),
        ((90, 47, 150), "silver"),
        ((90, 48, 150), "blue"),
        ((9, 255, 200), "red"),
        ((10, 255, 145), "orange"),
        ((21, 255, 200), "orange"),
        ((10, 255, 144), "brown"),
        ((21, 255, 100), "brown"),
        ((22, 255, 100), "yellow"),
        ((24, 255, 100), "yellow"),
        ((25, 255, 200), "yellow"),
        ((37, 255, 200), "yellow"),
        ((38, 255, 200), "green"),
        ((84, 255, 200), "green"),
        ((85, 255, 200), "blue"),
        ((139, 255, 200), "blue"),
        ((140, 255, 200), None),
        ((169, 255, 200), None),
        ((170, 255, 200), "red"),
    ],
)
def test_existing_threshold_boundaries(monkeypatch, hsv, expected):
    result = estimate_hsv(monkeypatch, [hsv] * 100)
    assert result == (None if expected is None else (expected, 1.0))


def test_equal_count_tie_uses_first_visible_pixel_not_colour_code(monkeypatch):
    # Blue has a later numeric label than red, but wins when encountered first.
    pixels = [(100, 255, 200)] * 50 + [(0, 255, 200)] * 50
    assert estimate_hsv(monkeypatch, pixels) == ("blue", 0.5)
    pixels[0], pixels[-1] = pixels[-1], pixels[0]
    assert estimate_hsv(monkeypatch, pixels) == ("red", 0.5)


def test_unclassified_prefix_does_not_win_ties_or_change_confidence(monkeypatch):
    pixels = [(150, 255, 200)] * 30 + [(100, 255, 200)] * 40 + [(0, 255, 200)] * 40
    assert estimate_hsv(monkeypatch, pixels) == ("blue", 0.5)


def test_minimum_recognized_pixels_and_shadow_exclusion(monkeypatch):
    red, shadow = (0, 255, 200), (0, 0, 24)
    assert estimate_hsv(monkeypatch, [red] * 79 + [shadow] * 21) is None
    assert estimate_hsv(monkeypatch, [red] * 80 + [shadow] * 20) == ("red", 1.0)


def test_confidence_threshold_keeps_exact_boundary(monkeypatch):
    red, blue, green = (0, 255, 200), (100, 255, 200), (60, 255, 200)
    assert estimate_hsv(monkeypatch, [red] * 40 + [blue] * 30 + [green] * 30) == (
        "red",
        0.4,
    )
    assert estimate_hsv(monkeypatch, [red] * 39 + [blue] * 31 + [green] * 30) is None


@pytest.mark.parametrize(
    ("box", "expected"),
    [
        ((-20, -30, 100, 120), ("red", 1.0)),
        ((150, 100, 250, 190), ("red", 1.0)),
        ((250, 200, 350, 300), None),
        ((-200, -100, -50, -10), None),
    ],
)
def test_clipped_boxes_preserve_roi_behavior(box, expected):
    frame = np.full((160, 200, 3), (0, 0, 255), np.uint8)
    assert fast_appearance._estimate_vehicle_color(frame, track(box)) == expected


def test_real_bgr_conversion_still_recognizes_uniform_vehicle_colours():
    cases = [
        ((255, 0, 0), "blue"),
        ((0, 255, 0), "green"),
        ((0, 255, 255), "yellow"),
        ((0, 128, 255), "orange"),
        ((90, 90, 90), "gray"),
        ((175, 175, 175), "silver"),
    ]
    for bgr, expected in cases:
        frame = np.full((100, 100, 3), bgr, np.uint8)
        assert fast_appearance._estimate_vehicle_color(frame, track()) == (expected, 1.0)
