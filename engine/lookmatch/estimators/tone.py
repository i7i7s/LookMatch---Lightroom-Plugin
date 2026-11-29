"""Tone and luminance estimation: Exposure2012, Contrast2012, Shadows/Highlights, ToneCurvePV2012 (PRD §9.2 #3)."""

from __future__ import annotations

from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.io import LoadedImage, linear_to_srgb, srgb_to_linear
from lookmatch.params import sanitize_curve


def _gaussian_filter1d_nearest(arr: np.ndarray, sigma: float) -> np.ndarray:
    """1D Gaussian smoothing with nearest/edge border padding in pure NumPy."""
    if sigma <= 1e-6 or arr.size <= 1:
        return arr.astype(np.float64, copy=True)
    radius = max(1, int(4.0 * sigma + 0.5))
    x = np.arange(-radius, radius + 1, dtype=np.float64)
    kernel = np.exp(-0.5 * (x / sigma) ** 2)
    kernel /= kernel.sum()
    padded = np.pad(arr.astype(np.float64, copy=False), pad_width=radius, mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def _lab_l_to_linear_y(l_val: np.ndarray | float) -> np.ndarray:
    """Convert CIE L* (0..100) to relative linear luminance Y (0..1)."""
    l_arr = np.clip(np.asarray(l_val, dtype=np.float64), 0.0, 100.0)
    f = (l_arr + 16.0) / 116.0
    return np.where(l_arr > 8.0, f ** 3, l_arr / 903.296296)


def _linear_y_to_lab_l(y_val: np.ndarray | float) -> np.ndarray:
    """Convert relative linear luminance Y (0..1) to CIE L* (0..100)."""
    y_arr = np.clip(np.asarray(y_val, dtype=np.float64), 0.0, 1.0)
    return np.where(y_arr > 0.008856, 116.0 * np.cbrt(y_arr) - 16.0, 903.296296 * y_arr)


def apply_contrast_scurve(x: np.ndarray, contrast: float) -> np.ndarray:
    """Apply smooth monotonic power S-curve in [0, 1] matching Contrast2012."""
    x_c = np.clip(x.astype(np.float64, copy=False), 0.0, 1.0)
    slope = max(0.2, 1.0 + float(contrast) * config.TONE_CONTRAST_SLOPE_SCALE)
    if abs(slope - 1.0) < 1e-6:
        return x_c.astype(np.float32)
    low = 0.5 * np.power(np.clip(2.0 * x_c, 0.0, 1.0), slope)
    high = 1.0 - 0.5 * np.power(np.clip(2.0 * (1.0 - x_c), 0.0, 1.0), slope)
    return np.where(x_c < 0.5, low, high).astype(np.float32)


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def _apply_shadow_highlight_luma(luma: np.ndarray, shadows: float, highlights: float) -> np.ndarray:
    """Apply multiplicative Shadows2012 and Highlights2012 tonal shift to sRGB luma [0, 1]."""
    out = luma.astype(np.float32, copy=True)
    if abs(shadows) > 1e-4:
        w = (1.0 - _smoothstep(0.08, 0.55, out)) * _smoothstep(0.0, 0.14, out)
        gain = 1.0 + w * (shadows / 100.0) * 0.75
        out *= np.maximum(0.25, gain)
    if abs(highlights) > 1e-4:
        w = _smoothstep(0.45, 0.92, out)
        out += w * (highlights / 100.0) * config.TONE_HIGHLIGHTS_SCALE * (1.0 - out * 0.35)
    return np.clip(out, 0.0, 1.0)


def _match_cdf_curve_256(src_01: np.ndarray, ref_01: np.ndarray) -> np.ndarray:
    """Compute smoothed monotonic CDF-matching LUT (length 256, values in 0..255)."""
    bins = config.TONE_CDF_BINS
    edges = np.linspace(0.0, 1.0, bins + 1)

    src_hist, _ = np.histogram(np.clip(src_01, 0.0, 1.0), bins=edges)
    if src_hist.sum() <= 0 or ref_01.size == 0:
        return np.arange(bins, dtype=np.float64)

    src_cdf = np.cumsum(src_hist.astype(np.float64))
    src_cdf /= src_cdf[-1]

    probs = np.clip(src_cdf, 0.002, 0.998)
    lut = np.quantile(np.clip(ref_01, 0.0, 1.0) * 255.0, probs)

    lut_smooth = _gaussian_filter1d_nearest(lut, sigma=config.TONE_SMOOTH_SIGMA)
    grid = np.arange(bins, dtype=np.float64)
    delta = np.clip(lut_smooth - grid, -config.TONE_CURVE_MAX_DEVIATION, config.TONE_CURVE_MAX_DEVIATION)
    lut_smooth = np.clip(grid + delta, 0.0, 255.0)
    return np.maximum.accumulate(lut_smooth)


def _enforce_smooth_slope(anchors: list[int], ys: list[float]) -> list[int]:
    """Enforce monotonic slope bounds `[MIN_SLOPE, MAX_SLOPE]` between curve anchors.

    Prevents flat highlight/midtone plateaus (which cause face posterization)
    and steep cliffs while keeping black-point lift and white-point fade intact.
    """
    out = [float(np.clip(v, 0.0, 255.0)) for v in ys]
    # Forward pass from black point
    for i in range(1, len(out)):
        dx = float(anchors[i] - anchors[i - 1])
        lo = out[i - 1] + config.TONE_CURVE_MIN_SLOPE * dx
        hi = out[i - 1] + config.TONE_CURVE_MAX_SLOPE * dx
        # Keep the final white-point ceiling free to fade down if reference is faded
        if i == len(out) - 1:
            lo = out[i - 1]
        out[i] = float(np.clip(out[i], lo, min(255.0, hi)))
    # Backward pass to guarantee strict non-decreasing monotonicity
    for i in range(len(out) - 2, -1, -1):
        out[i] = min(out[i], out[i + 1])

    flat: list[int] = []
    for x, y in zip(anchors, out):
        flat.extend([x, int(round(y))])
    return sanitize_curve(flat)


def _rgb_srgb_luma(rgb: np.ndarray) -> np.ndarray:
    """Perceptual sRGB-gamma luma in [0, 1] matching CIE Y -> sRGB transfer."""
    lin = srgb_to_linear(rgb)
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    return linear_to_srgb(y)


def estimate_tone(ref: LoadedImage, target: LoadedImage) -> dict[str, Any]:
    """Estimate Exposure2012, Contrast2012, Shadows/Highlights, and ToneCurvePV2012 (PRD §9.2 #3).

    Decomposes the tonal transfer sequentially so sliders do not double-count:
    1. Highlight-safe `Exposure2012` from median linear luminance ratio.
    2. `Contrast2012` from IQR ratio after exposure.
    3. `Shadows2012` / `Highlights2012` for large shadow/highlight gaps (e.g. backlit interiors).
    4. Smooth, slope-bounded `ToneCurvePV2012` (7 monotonic points) for lifted blacks,
       faded highlights, and residual tonal shape.
    """
    ref_mask = ref.valid_mask
    tgt_mask = target.valid_mask
    if ref_mask.sum() < 16 or tgt_mask.sum() < 16:
        return {
            "Exposure2012": 0.0,
            "Contrast2012": 0,
            "Shadows2012": 0,
            "Highlights2012": 0,
            "ToneCurvePV2012": list(config.TONE_DEFAULT_CURVE),
            "ToneCurveName2012": "Linear",
            "EnableToneCurve": True,
        }

    # --- 1. Highlight-safe Exposure2012 from median linear luminance ---
    ref_l_valid = ref.lab[..., 0][ref_mask]
    tgt_l_valid = target.lab[..., 0][tgt_mask]

    ref_y = _lab_l_to_linear_y(ref_l_valid)
    tgt_y = _lab_l_to_linear_y(tgt_l_valid)

    ref_y50, ref_y90 = np.percentile(ref_y, (50.0, 90.0))
    tgt_y50, tgt_y90 = np.percentile(tgt_y, (50.0, 90.0))

    ev_raw = float(np.log2((float(ref_y50) + config.TONE_LINEAR_EPS) / (float(tgt_y50) + config.TONE_LINEAR_EPS)))

    # Protect target highlights from clipping worse than the reference
    if ev_raw > 0.0 and float(tgt_y90) > 0.05:
        highlight_ceiling = max(0.88, float(ref_y90))
        ev_hl_safe = float(np.log2(highlight_ceiling / float(tgt_y90)))
        if ev_raw > ev_hl_safe + 0.15:
            # Blend conservatively so dark-interior photos don't clip bright backgrounds/faces
            ev = max(0.0, 0.70 * max(0.0, ev_hl_safe) + 0.30 * min(ev_raw, 1.5))
        else:
            ev = ev_raw
    else:
        ev = ev_raw

    if abs(ev) < config.TONE_EXPOSURE_NOISE_EPS:
        ev = 0.0
    ev = float(np.clip(ev, -2.0, 2.0))

    # Apply estimated exposure before estimating Contrast, Shadows/Highlights & Curve
    tgt_lin = srgb_to_linear(target.rgb)
    tgt_lin_exp = np.clip(tgt_lin * (2.0 ** ev), 0.0, 1.0)
    tgt_srgb_exp = linear_to_srgb(tgt_lin_exp)

    ref_g_valid = _rgb_srgb_luma(ref.rgb)[ref_mask]
    tgt_g_exp_valid = _rgb_srgb_luma(tgt_srgb_exp)[tgt_mask]

    # --- 2. Contrast2012 from IQR ratio in sRGB tone space ---
    p25_r, _, p75_r = np.percentile(ref_g_valid, config.TONE_MID_PERCENTILES)
    p25_t, _, p75_t = np.percentile(tgt_g_exp_valid, config.TONE_MID_PERCENTILES)
    iqr_r = float(p75_r - p25_r)
    iqr_t = float(p75_t - p25_t)

    if iqr_t > 0.03 and iqr_r > 0.01:
        slope_ratio = iqr_r / iqr_t
        contrast = (slope_ratio - 1.0) / config.TONE_CONTRAST_SLOPE_SCALE
    else:
        contrast = 0.0

    if abs(contrast) < config.TONE_CONTRAST_NOISE_EPS:
        contrast = 0.0
    contrast = float(np.clip(contrast, config.TONE_CONTRAST_MIN_EST, config.TONE_CONTRAST_MAX_EST))

    tgt_g_exp_con = apply_contrast_scurve(tgt_g_exp_valid, contrast)

    # --- 3. Shadows2012 & Highlights2012 for remaining dark/bright tonal imbalance ---
    p15_r, p85_r = np.percentile(ref_g_valid, (15.0, 85.0))
    p15_t, p85_t = np.percentile(tgt_g_exp_con, (15.0, 85.0))

    shadow_gap = float(p15_r - p15_t)
    highlight_gap = float(p85_r - p85_t)

    shadows = 0.0
    if abs(shadow_gap) > config.TONE_SHADOW_HIGHLIGHT_DEADBAND:
        signed_excess = shadow_gap - np.sign(shadow_gap) * config.TONE_SHADOW_HIGHLIGHT_DEADBAND
        shadows = float(
            np.clip(
                (signed_excess / config.TONE_SHADOWS_SCALE) * 70.0,
                -config.TONE_SHADOWS_MAX_EST,
                config.TONE_SHADOWS_MAX_EST,
            )
        )

    highlights = 0.0
    if abs(highlight_gap) > config.TONE_SHADOW_HIGHLIGHT_DEADBAND:
        signed_excess = highlight_gap - np.sign(highlight_gap) * config.TONE_SHADOW_HIGHLIGHT_DEADBAND
        highlights = float(
            np.clip(
                (signed_excess / config.TONE_HIGHLIGHTS_SCALE) * 70.0,
                -config.TONE_HIGHLIGHTS_MAX_EST,
                config.TONE_HIGHLIGHTS_MAX_EST,
            )
        )

    # --- 4. Residual ToneCurvePV2012 via quantile CDF matching (7 smooth monotonic points) ---
    ref_g_all = _rgb_srgb_luma(ref.rgb).ravel()
    tgt_g_all = apply_contrast_scurve(_rgb_srgb_luma(tgt_srgb_exp).ravel(), contrast)
    tgt_g_all = _apply_shadow_highlight_luma(tgt_g_all, shadows, highlights)
    lut = _match_cdf_curve_256(tgt_g_all, ref_g_all)

    p_lo_r, p05_r, p_hi_r = np.percentile(ref_g_all * 255.0, (0.5, 5.0, 99.5))
    p_lo_t, p_hi_t = np.percentile(tgt_g_all * 255.0, (0.5, 99.5))

    # Only treat p_lo_r as a stylistic matte black lift when the reference actually
    # contains dark tones (p5 <= 60); otherwise it's just a bright high-key scene with
    # no black objects in frame, and lifting y(0) would wash out blacks in the target!
    ref_has_true_matte_blacks = (p_lo_t < 20.0) and (p05_r <= 75.0) and (p_lo_r >= 8.0)

    anchors = list(config.TONE_CURVE_ANCHORS)
    ys: list[float] = []
    max_dev = 0.0
    for x in anchors:
        if x == 0:
            if ref_has_true_matte_blacks:
                y_val = min(float(p_lo_r), config.TONE_CURVE_MAX_BLACK_LIFT)
            else:
                y_val = 0.0
        elif x == 255:
            y_val = float(p_hi_r) if p_hi_t > 235.0 else float(lut[255])
        else:
            # Damp interior anchors gently so cross-scene histograms don't wash out blacks/midtones
            y_val = float(x) + config.TONE_CURVE_INTERIOR_DAMPING * (float(lut[x]) - float(x))
        max_dev = max(max_dev, abs(y_val - x))
        ys.append(y_val)

    if max_dev < config.TONE_CURVE_RESIDUAL_EPS:
        curve = list(config.TONE_DEFAULT_CURVE)
        curve_name = "Linear"
    else:
        curve = _enforce_smooth_slope(anchors, ys)
        curve_name = "Custom"

    return {
        "Exposure2012": round(ev, 2),
        "Contrast2012": int(round(contrast)),
        "Shadows2012": int(round(shadows)),
        "Highlights2012": int(round(highlights)),
        "ToneCurvePV2012": curve,
        "ToneCurveName2012": curve_name,
        "EnableToneCurve": True,
    }
