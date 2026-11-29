"""Tests for YCrCb skin mask detector, auto-activation (>3%), and FR-11 skin protection."""

from __future__ import annotations

import numpy as np

from lookmatch import config
from lookmatch.estimators.skin import detect_skin_mask
from lookmatch.io import from_rgb_array
from lookmatch.params import finalize_settings
from lookmatch.pipeline import analyze_images
from lookmatch.simulate import simulate_settings


def test_skin_detector_identifies_skin_patch_and_rejects_sky_grass() -> None:
    img = np.zeros((160, 240, 3), dtype=np.float32)
    # Left third: realistic warm skin tone
    img[:, :80] = [214 / 255.0, 162 / 255.0, 130 / 255.0]
    # Middle third: blue sky
    img[:, 80:160] = [60 / 255.0, 140 / 255.0, 225 / 255.0]
    # Right third: green foliage
    img[:, 160:] = [55 / 255.0, 165 / 255.0, 75 / 255.0]

    res = detect_skin_mask(img)
    skin_recall = float(res.mask[:, :80].mean())
    non_skin_fp = float(res.mask[:, 80:].mean())

    assert res.has_significant_skin is True
    assert skin_recall >= 0.90
    assert non_skin_fp <= 0.05


def test_skin_detector_does_not_flag_warm_neutral_gray() -> None:
    """Warm-graded neutral midtone gray must not be misclassified as skin."""
    warm_gray = np.full((120, 120, 3), [138 / 255.0, 132 / 255.0, 124 / 255.0], dtype=np.float32)
    res = detect_skin_mask(warm_gray)
    assert res.fraction == 0.0


def test_skin_protection_clamps_orange_and_red_hsl_to_15() -> None:
    raw = {
        "HueAdjustmentOrange": 45,
        "SaturationAdjustmentOrange": -40,
        "LuminanceAdjustmentRed": 38,
        "HueAdjustmentBlue": 45,
    }
    opts = config.AnalysisOptions(skin_protect=True)
    final, _ = finalize_settings(raw, options=opts, source="pixel")

    assert final["HueAdjustmentOrange"] == 15
    assert final["SaturationAdjustmentOrange"] == -15
    assert final["LuminanceAdjustmentRed"] == 15
    # Non-skin band still allowed up to ±60
    assert final["HueAdjustmentBlue"] == 45


def test_skin_protect_auto_mode_activates_only_above_3_percent(
    portrait_rgb: np.ndarray,
) -> None:
    """FR-11: auto mode turns skin protection ON when skin fraction > 3%, OFF otherwise."""
    opts_auto = config.AnalysisOptions.from_dict({"skin_protect": "auto"})

    # Landscape scene (blue sky, green foliage, neutral road, tiny 1% warm sign <= 3%)
    landscape = np.zeros((200, 300, 3), dtype=np.float32)
    landscape[:90, :, :] = [70 / 255.0, 145 / 255.0, 220 / 255.0]
    landscape[90:150, :, :] = [60 / 255.0, 145 / 255.0, 70 / 255.0]
    landscape[150:, :, :] = [125 / 255.0, 125 / 255.0, 125 / 255.0]
    landscape[100:120, 10:40, :] = [214 / 255.0, 165 / 255.0, 134 / 255.0]  # 1% of image

    res_landscape = analyze_images(from_rgb_array(landscape), from_rgb_array(landscape), options=opts_auto)
    assert res_landscape["meta"]["skin_fraction"] <= 0.03
    assert res_landscape["meta"]["skin_protect_applied"] is False

    # Portrait scene with > 3% skin -> auto skin protection turns ON
    res_portrait = analyze_images(from_rgb_array(portrait_rgb), from_rgb_array(portrait_rgb), options=opts_auto)
    assert res_portrait["meta"]["skin_fraction"] > 0.03
    assert res_portrait["meta"]["skin_protect_applied"] is True


def test_portrait_with_green_tinted_reference_respects_orange_hue_limit(
    portrait_rgb: np.ndarray,
) -> None:
    """FR-11 requirement: portrait matched to a strong green-tinted reference must not push
    Orange/Red HSL adjustments past the ±15 skin-protection limit."""
    baseline = {"Temperature": 5500, "Tint": 0}
    # Strong green-tinted reference with aggressive Orange hue shift toward yellow/green
    green_grade = {
        "Temperature": 4800,
        "Tint": -45,
        "SplitToningShadowHue": 135,
        "SplitToningShadowSaturation": 35,
        "ColorGradeMidtoneHue": 125,
        "ColorGradeMidtoneSat": 30,
        "HueAdjustmentOrange": 60,
        "SaturationAdjustmentOrange": -50,
        "HueAdjustmentRed": 45,
        "HueAdjustmentGreen": -30,
    }
    ref_rgb = simulate_settings(portrait_rgb, green_grade, baseline=baseline)

    opts = config.AnalysisOptions.from_dict({"skin_protect": "auto", "strength": 1.0})
    res = analyze_images(from_rgb_array(ref_rgb), from_rgb_array(portrait_rgb), baseline=baseline, options=opts)
    settings = res["settings"]

    assert res["meta"]["skin_protect_applied"] is True
    assert abs(settings.get("HueAdjustmentOrange", 0)) <= 15
    assert abs(settings.get("SaturationAdjustmentOrange", 0)) <= 15
    assert abs(settings.get("LuminanceAdjustmentOrange", 0)) <= 15
    assert abs(settings.get("HueAdjustmentRed", 0)) <= 15
    assert abs(settings.get("SaturationAdjustmentRed", 0)) <= 15
    assert abs(settings.get("LuminanceAdjustmentRed", 0)) <= 15


def test_skin_pixels_excluded_from_wb_and_color_grading() -> None:
    """Skin pixels on portrait must be excluded from WB and Color Grading tint estimation."""
    h, w = 200, 200
    # Neutral background + large warm skin block (36% of image)
    tgt = np.full((h, w, 3), 0.52, dtype=np.float32)
    tgt[40:160, 40:160] = [214 / 255.0, 162 / 255.0, 130 / 255.0]

    # Reference has identical neutral gray background (no global grade),
    # while the subject area is different/neutral gray (no skin)
    ref = np.full((h, w, 3), 0.52, dtype=np.float32)

    baseline = {"Temperature": 5500, "Tint": 0}
    opts = config.AnalysisOptions.from_dict({"skin_protect": "auto", "groups": {"hsl": False}})
    res = analyze_images(from_rgb_array(ref), from_rgb_array(tgt), baseline=baseline, options=opts)

    assert res["meta"]["skin_protect_applied"] is True
    # Because skin is excluded, WB stays neutral instead of shifting cool to cancel skin warmth
    assert abs(res["settings"].get("Temperature", 5500) - 5500) <= 100
    assert abs(res["settings"].get("Tint", 0)) <= 3
    assert res["settings"].get("ColorGradeMidtoneSat", 0) <= 3
