"""Synthetic recovery tests for 8-band HSL estimator."""

from __future__ import annotations

import numpy as np

from lookmatch.estimators.hsl import estimate_hsl
from lookmatch.io import LoadedImage, from_rgb_array
from lookmatch.simulate import apply_hsl_stage


def test_recover_hsl_hue_sat_lum_shifts(neutral_img: LoadedImage) -> None:
    gt = {
        "EnableColorAdjustments": True,
        "HueAdjustmentBlue": -30,
        "SaturationAdjustmentGreen": -35,
        "LuminanceAdjustmentOrange": 25,
    }
    ref_img = from_rgb_array(apply_hsl_stage(neutral_img.rgb, gt))

    est, diag = estimate_hsl(ref_img, neutral_img)
    assert "Blue" in diag["matched_bands"]
    assert "Green" in diag["matched_bands"]
    assert "Orange" in diag["matched_bands"]

    assert abs(est["HueAdjustmentBlue"] - (-30)) <= 12
    assert abs(est["SaturationAdjustmentGreen"] - (-35)) <= 12
    assert abs(est["LuminanceAdjustmentOrange"] - 25) <= 10


def test_hsl_skips_absent_bands_below_two_percent() -> None:
    """PRD §9.2 #6: Bands present in < 2% of either image must stay 0."""
    # Image with only neutral gray + bright blue (no red/green/purple/magenta)
    tgt = np.full((200, 200, 3), 0.5, dtype=np.float32)
    tgt[:100, :, :] = [0.15, 0.35, 0.85]  # Blue band (~50% of pixels)

    # Reference has neutral gray + green (no blue!)
    ref = np.full((200, 200, 3), 0.5, dtype=np.float32)
    ref[:100, :, :] = [0.20, 0.75, 0.25]  # Green band (~50% of pixels)

    est, diag = estimate_hsl(from_rgb_array(ref), from_rgb_array(tgt))
    assert diag["matched_bands"] == []
    for key, val in est.items():
        if key != "EnableColorAdjustments":
            assert val == 0
