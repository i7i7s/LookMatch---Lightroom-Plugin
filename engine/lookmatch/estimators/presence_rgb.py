"""Optional v2+ estimators for Reference Photo mode: Clarity2012 and residual RGB curves.

Captures Korean dreamy/pastel portrait aesthetics from internet reference photos
(Phase 5B-1 #2, addressing Phase 3 user findings):
- `estimate_clarity`: compares mid-frequency local contrast energy (bandpass DoG
  in midtones) between reference and target to estimate negative dreamy Clarity2012
  or crisp positive Clarity2012.
- `estimate_rgb_curves_residual`: captures gentle per-channel R/G/B tone curve
  splits (`ToneCurvePV2012Red/Green/Blue`) after global tone/WB/Color Grading.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.estimators.effects import _gaussian_blur_2d
from lookmatch.io import LoadedImage
from lookmatch.params import sanitize_curve


def _mid_frequency_energy(rgb: np.ndarray, valid_mask: np.ndarray) -> float:
    """Measure robust mid-frequency local contrast energy in midtones via DoG bandpass."""
    luma = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]).astype(np.float32)
    fine = _gaussian_blur_2d(luma, sigma=config.CLARITY_MID_SIGMA_FINE)
    coarse = _gaussian_blur_2d(luma, sigma=config.CLARITY_MID_SIGMA_COARSE)
    bandpass = np.abs(fine - coarse)

    mid_mask = valid_mask & (luma >= 0.14) & (luma <= 0.86)
    if int(mid_mask.sum()) < 64:
        mid_mask = valid_mask
    if int(mid_mask.sum()) < 16:
        return 0.0

    vals = bandpass[mid_mask]
    # Focus on pixels with non-trivial local structure so flat backgrounds don't zero out the metric
    active = vals[vals > 0.002]
    if active.size >= 32:
        return float(np.percentile(active, 70.0))
    return float(np.mean(vals))


def estimate_clarity(ref: LoadedImage, target: LoadedImage) -> int:
    """Estimate `Clarity2012` from relative mid-frequency local contrast energy."""
    ref_e = _mid_frequency_energy(ref.rgb, ref.valid_mask)
    tgt_e = _mid_frequency_energy(target.rgb, target.valid_mask)
    if tgt_e < 1e-4 or ref_e < 1e-4:
        return 0

    log_ratio = float(np.log(ref_e / tgt_e))
    # Map log ratio conservatively: 0.65x mid-freq energy (~dreamy diffusion) -> Clarity ≈ -20
    raw_clarity = log_ratio * 42.0
    if abs(raw_clarity) < config.CLARITY_NOISE_EPS:
        return 0

    clamped = float(np.clip(raw_clarity, config.CLARITY_MIN_EST, config.CLARITY_MAX_EST))
    return int(round(clamped))


def estimate_rgb_curves_residual(
    ref: LoadedImage,
    target_after_color: LoadedImage,
    ref_skin_mask: np.ndarray | None = None,
    target_skin_mask: np.ndarray | None = None,
) -> dict[str, Any]:
    """Estimate gentle damped monotonic `ToneCurvePV2012{Red,Green,Blue}` residual curves."""
    ref_mask = ref.valid_mask
    tgt_mask = target_after_color.valid_mask
    if ref_skin_mask is not None:
        ns = ref_mask & (~ref_skin_mask)
        if int(ns.sum()) >= 128:
            ref_mask = ns
    if target_skin_mask is not None:
        ns = tgt_mask & (~target_skin_mask)
        if int(ns.sum()) >= 128:
            tgt_mask = ns

    if int(ref_mask.sum()) < 64 or int(tgt_mask.sum()) < 64:
        return {}

    # Focus on near-neutral to moderately colored pixels so object albedo doesn't dominate RGB curves
    ref_neutral = ref_mask & (ref.chroma <= 24.0)
    tgt_neutral = tgt_mask & (target_after_color.chroma <= 24.0)
    if int(ref_neutral.sum()) >= 128 and int(tgt_neutral.sum()) >= 128:
        ref_mask = ref_neutral
        tgt_mask = tgt_neutral

    anchors = list(config.RGB_CURVE_ANCHORS)
    quantiles = np.array([a / 255.0 for a in anchors], dtype=np.float64)
    # Clip extreme quantile endpoints slightly to avoid outlier noise
    q_eval = np.clip(quantiles, 0.02, 0.98)

    out: dict[str, Any] = {}
    channel_keys = (
        (0, "ToneCurvePV2012Red"),
        (1, "ToneCurvePV2012Green"),
        (2, "ToneCurvePV2012Blue"),
    )

    # Subtract mean luminance shift across RGB so RGB curves capture only chromatic split, not double-counting L*
    ref_ch_q = np.zeros((3, len(anchors)), dtype=np.float64)
    tgt_ch_q = np.zeros((3, len(anchors)), dtype=np.float64)
    for c in range(3):
        ref_ch_q[c] = np.quantile(ref.rgb[..., c][ref_mask] * 255.0, q_eval)
        tgt_ch_q[c] = np.quantile(target_after_color.rgb[..., c][tgt_mask] * 255.0, q_eval)

    diff_rgb = ref_ch_q - tgt_ch_q  # (3, 5)
    diff_chromatic = diff_rgb - np.mean(diff_rgb, axis=0, keepdims=True)

    for c, key in channel_keys:
        deltas = np.clip(
            diff_chromatic[c] * config.RGB_CURVE_DAMPING,
            -config.RGB_CURVE_MAX_DEVIATION,
            config.RGB_CURVE_MAX_DEVIATION,
        )
        if float(np.max(np.abs(deltas))) < config.RGB_CURVE_RESIDUAL_EPS:
            continue

        flat: list[int] = []
        for x, d in zip(anchors, deltas):
            y = int(round(max(0.0, min(255.0, float(x) + float(d)))))
            flat.extend([x, y])
        curve = sanitize_curve(flat)
        if curve != list(config.TONE_DEFAULT_CURVE):
            out[key] = curve

    return out
