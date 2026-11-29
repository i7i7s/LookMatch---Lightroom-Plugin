"""Synthetic recovery tests for global Saturation & Vibrance estimator."""

from __future__ import annotations

from lookmatch.estimators.saturation import estimate_saturation
from lookmatch.io import LoadedImage, from_rgb_array
from lookmatch.simulate import apply_saturation_stage


def test_recover_negative_saturation(neutral_img: LoadedImage) -> None:
    """Prompt example: saturation -20."""
    gt = {"Saturation": -20, "Vibrance": 0}
    ref_img = from_rgb_array(apply_saturation_stage(neutral_img.rgb, gt))

    est = estimate_saturation(ref_img, neutral_img)
    assert abs(est["Saturation"] - (-20)) <= 6
    assert abs(est["Vibrance"]) <= 10


def test_recover_positive_saturation(neutral_img: LoadedImage) -> None:
    gt = {"Saturation": 25, "Vibrance": 0}
    ref_img = from_rgb_array(apply_saturation_stage(neutral_img.rgb, gt))

    est = estimate_saturation(ref_img, neutral_img)
    assert abs(est["Saturation"] - 25) <= 7
    assert abs(est["Vibrance"]) <= 12


def test_recover_positive_vibrance(neutral_img: LoadedImage) -> None:
    gt = {"Saturation": 0, "Vibrance": 35}
    ref_img = from_rgb_array(apply_saturation_stage(neutral_img.rgb, gt))

    est = estimate_saturation(ref_img, neutral_img)
    assert est["Vibrance"] >= 18
    assert abs(est["Saturation"]) <= 12
