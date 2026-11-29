"""Synthetic tests for Effects estimator (PostCropVignetteAmount & GrainAmount, PRD §9.2 #8)."""

from __future__ import annotations

import numpy as np

from lookmatch import config
from lookmatch.estimators.effects import estimate_effects, estimate_grain_amount, estimate_vignette_amount
from lookmatch.io import LoadedImage, from_rgb_array
from lookmatch.pipeline import analyze_images
from lookmatch.simulate import apply_effects_stage


def _build_uniform_midgray_scene(height: int = 256, width: int = 384) -> np.ndarray:
    """Smooth mid-gray scene with mild center-symmetric gradient for clean vignette/grain testing."""
    yy, xx = np.mgrid[0:height, 0:width]
    ny = (yy - 0.5 * (height - 1)) / (0.5 * height)
    nx = (xx - 0.5 * (width - 1)) / (0.5 * width)
    # Gentle smooth dome (~0.52..0.56) so luminance is well inside non-clipped midtones
    base = 0.55 - 0.02 * (nx * nx + ny * ny)
    return np.repeat(base[:, :, None].astype(np.float32), 3, axis=2)


def test_recover_negative_vignette() -> None:
    tgt_rgb = _build_uniform_midgray_scene()
    ref_rgb = apply_effects_stage(tgt_rgb, {"EnableEffects": True, "PostCropVignetteAmount": -30})

    vig, diag = estimate_vignette_amount(from_rgb_array(ref_rgb), from_rgb_array(tgt_rgb))
    assert -38 <= vig <= -22, f"Expected vignette near -30, got {vig} ({diag})"


def test_recover_positive_vignette() -> None:
    tgt_rgb = _build_uniform_midgray_scene()
    ref_rgb = apply_effects_stage(tgt_rgb, {"EnableEffects": True, "PostCropVignetteAmount": 25})

    vig, diag = estimate_vignette_amount(from_rgb_array(ref_rgb), from_rgb_array(tgt_rgb))
    assert 17 <= vig <= 33, f"Expected vignette near +25, got {vig} ({diag})"


def test_vignette_is_dampened_on_asymmetric_sky_ground_composition() -> None:
    """Bright top corners + dark bottom corners is composition, not symmetric radial vignette."""
    h, w = 256, 384
    tgt_rgb = np.full((h, w, 3), 0.5, dtype=np.float32)
    ref_rgb = np.full((h, w, 3), 0.5, dtype=np.float32)
    # Bright sky on top half, dark ground on bottom half -> corners disagree strongly
    ref_rgb[: h // 2, :, :] = 0.78
    ref_rgb[h // 2 :, :, :] = 0.22

    vig, diag = estimate_vignette_amount(from_rgb_array(ref_rgb), from_rgb_array(tgt_rgb))
    assert abs(vig) <= 8, f"Asymmetric composition should not create strong vignette: got {vig} ({diag})"


def test_recover_film_grain_on_flat_regions_and_zero_on_clean(neutral_img: LoadedImage) -> None:
    # Clean image pair -> 0 grain
    grain_clean, _ = estimate_grain_amount(neutral_img, neutral_img)
    assert grain_clean == 0

    # Add synthetic grain (GrainAmount = 30) to neutral scene with gradients & color patches
    ref_rgb = apply_effects_stage(neutral_img.rgb, {"EnableEffects": True, "GrainAmount": 30})
    grain_est, diag = estimate_grain_amount(from_rgb_array(ref_rgb), neutral_img)
    assert 22 <= grain_est <= 38, f"Expected grain near 30, got {grain_est} ({diag})"


def test_pipeline_effects_group_toggle_and_clamping() -> None:
    tgt_rgb = _build_uniform_midgray_scene()
    ref_rgb = apply_effects_stage(
        tgt_rgb,
        {"EnableEffects": True, "PostCropVignetteAmount": -35, "GrainAmount": 28},
    )
    ref_img = from_rgb_array(ref_rgb)
    tgt_img = from_rgb_array(tgt_rgb)

    # Effects disabled (default) -> zero effects keys emitted
    opts_off = config.AnalysisOptions.from_dict({"groups": {"effects": False}})
    res_off = analyze_images(ref_img, tgt_img, options=opts_off)
    assert "PostCropVignetteAmount" not in res_off["settings"]
    assert "GrainAmount" not in res_off["settings"]
    assert "EnableEffects" not in res_off["settings"]

    # Effects enabled -> both recovered and clamped safely
    opts_on = config.AnalysisOptions.from_dict({"groups": {"effects": True}})
    res_on = analyze_images(ref_img, tgt_img, options=opts_on)
    assert res_on["settings"]["PostCropVignetteAmount"] <= -20
    assert res_on["settings"]["PostCropVignetteAmount"] >= -40
    assert 18 <= res_on["settings"]["GrainAmount"] <= 40
    assert res_on["settings"]["EnableEffects"] is True

    # Direct estimator sanity check
    eff, _ = estimate_effects(ref_img, tgt_img)
    assert eff["PostCropVignetteAmount"] < 0
    assert eff["GrainAmount"] > 0
