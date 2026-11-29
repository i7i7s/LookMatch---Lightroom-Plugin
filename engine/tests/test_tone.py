"""Synthetic recovery tests for tone estimator (Exposure2012, Contrast2012, ToneCurvePV2012)."""

from __future__ import annotations

import numpy as np

from lookmatch.estimators.tone import estimate_tone
from lookmatch.io import LoadedImage, from_rgb_array
from lookmatch.simulate import apply_tone_stage


def test_recover_positive_exposure(neutral_img: LoadedImage) -> None:
    gt = {"Exposure2012": 0.50}
    ref_img = from_rgb_array(apply_tone_stage(neutral_img.rgb, gt))

    est = estimate_tone(ref_img, neutral_img)
    assert abs(est["Exposure2012"] - 0.50) <= 0.12
    assert abs(est["Contrast2012"]) <= 10


def test_recover_negative_exposure(neutral_img: LoadedImage) -> None:
    gt = {"Exposure2012": -0.60}
    ref_img = from_rgb_array(apply_tone_stage(neutral_img.rgb, gt))

    est = estimate_tone(ref_img, neutral_img)
    assert abs(est["Exposure2012"] - (-0.60)) <= 0.12
    assert abs(est["Contrast2012"]) <= 10


def test_recover_contrast(neutral_img: LoadedImage) -> None:
    gt = {"Contrast2012": 30}
    ref_img = from_rgb_array(apply_tone_stage(neutral_img.rgb, gt))

    est = estimate_tone(ref_img, neutral_img)
    assert abs(est["Exposure2012"]) <= 0.12
    assert abs(est["Contrast2012"] - 30) <= 10


def test_recover_lifted_blacks_and_faded_highlights_curve(neutral_img: LoadedImage) -> None:
    gt = {
        "EnableToneCurve": True,
        "ToneCurveName2012": "Custom",
        "ToneCurvePV2012": [0, 26, 64, 72, 128, 128, 192, 184, 255, 228],
    }
    ref_img = from_rgb_array(apply_tone_stage(neutral_img.rgb, gt))

    est = estimate_tone(ref_img, neutral_img)
    curve = est["ToneCurvePV2012"]
    assert est["ToneCurveName2012"] == "Custom"
    assert len(curve) % 2 == 0
    assert 5 <= len(curve) // 2 <= 7

    xs = curve[0::2]
    ys = curve[1::2]
    assert xs == sorted(xs)
    assert ys == sorted(ys)  # Monotonic non-decreasing
    assert ys[0] >= 16       # Lifted blacks captured
    assert ys[-1] <= 240     # Faded highlights captured
