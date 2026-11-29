"""Synthetic recovery tests for per-zone Color Grading estimator."""

from __future__ import annotations

from lookmatch.estimators.color_grading import estimate_color_grading
from lookmatch.io import LoadedImage, circular_diff_deg, from_rgb_array
from lookmatch.simulate import apply_color_grading_stage


def test_recover_shadow_teal_grade(neutral_img: LoadedImage) -> None:
    """Prompt example: shadow teal hue 190 sat 25."""
    gt = {
        "EnableSplitToning": True,
        "SplitToningShadowHue": 190,
        "SplitToningShadowSaturation": 25,
    }
    ref_img = from_rgb_array(apply_color_grading_stage(neutral_img.rgb, gt))

    est = estimate_color_grading(ref_img, neutral_img)
    # Verified LrC 15.5 keys MUST be used
    assert "SplitToningShadowHue" in est
    assert "SplitToningShadowSaturation" in est
    assert "ColorGradeShadowHue" not in est
    assert "ColorGradeShadowSat" not in est

    hue_err = abs(float(circular_diff_deg(est["SplitToningShadowHue"], 190)))
    assert hue_err <= 18.0
    assert abs(est["SplitToningShadowSaturation"] - 25) <= 7
    assert est["SplitToningHighlightSaturation"] <= 6


def test_recover_split_tone_shadows_and_highlights(neutral_img: LoadedImage) -> None:
    gt = {
        "EnableSplitToning": True,
        "SplitToningShadowHue": 200,
        "SplitToningShadowSaturation": 24,
        "SplitToningHighlightHue": 42,
        "SplitToningHighlightSaturation": 22,
    }
    ref_img = from_rgb_array(apply_color_grading_stage(neutral_img.rgb, gt))

    est = estimate_color_grading(ref_img, neutral_img)
    sh_err = abs(float(circular_diff_deg(est["SplitToningShadowHue"], 200)))
    hi_err = abs(float(circular_diff_deg(est["SplitToningHighlightHue"], 42)))

    assert sh_err <= 20.0
    assert abs(est["SplitToningShadowSaturation"] - 24) <= 8
    assert hi_err <= 20.0
    assert abs(est["SplitToningHighlightSaturation"] - 22) <= 8
