"""Per-band HSL estimation across Lightroom's 8 hue bands (PRD §9.2 #6)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.io import LoadedImage, circular_diff_deg, rgb_to_hsv_deg

_BAND_CENTERS = np.array(
    [config.HSL_BAND_CENTERS_DEG[name] for name in config.HSL_BAND_NAMES],
    dtype=np.float32,
)


def compute_hsl_band_weights(hue_deg: np.ndarray) -> np.ndarray:
    """Compute smooth raised-cosine weights `(..., 8)` partitioning [0, 360) with sum == 1."""
    h = np.mod(hue_deg.astype(np.float32, copy=False), 360.0)
    out = np.zeros(h.shape + (len(config.HSL_BAND_NAMES),), dtype=np.float32)

    n = len(_BAND_CENTERS)
    for i in range(n):
        c0 = float(_BAND_CENTERS[i])
        c1 = float(_BAND_CENTERS[(i + 1) % n])
        span = (c1 - c0) % 360.0
        # Angular offset from c0 in [0, 360)
        offset = np.mod(h - c0, 360.0)
        in_seg = offset < span
        if np.any(in_seg):
            t = offset[in_seg] / span
            w0 = 0.5 * (1.0 + np.cos(np.pi * t))
            w1 = 1.0 - w0
            out[..., i][in_seg] += w0.astype(np.float32)
            out[..., (i + 1) % n][in_seg] += w1.astype(np.float32)

    return out


def _circular_median_deg(angles_deg: np.ndarray) -> float:
    """Robust circular central angle in [0, 360) using vector median around mean direction."""
    if angles_deg.size == 0:
        return 0.0
    rad = np.deg2rad(angles_deg.astype(np.float64))
    mean_ang = math.degrees(math.atan2(float(np.mean(np.sin(rad))), float(np.mean(np.cos(rad))))) % 360.0
    offsets = circular_diff_deg(angles_deg.astype(np.float64), mean_ang)
    return float((mean_ang + float(np.median(offsets))) % 360.0)


def estimate_hsl(
    ref: LoadedImage,
    target: LoadedImage,
    ref_skin_mask: np.ndarray | None = None,
    target_skin_mask: np.ndarray | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Estimate Hue, Saturation, Luminance adjustments for Lightroom's 8 HSL bands.

    Skips any band present in < 2% of valid pixels in either image (PRD §9.2 #6).
    Returns `(settings, diagnostics)` including per-band pixel fractions.
    """
    ref_h, _, _ = rgb_to_hsv_deg(ref.rgb)
    tgt_h, _, _ = rgb_to_hsv_deg(target.rgb)

    ref_c = ref.chroma
    tgt_c = target.chroma
    ref_l = ref.lab[..., 0]
    tgt_l = target.lab[..., 0]

    ref_valid = ref.valid_mask
    tgt_valid = target.valid_mask
    if ref_skin_mask is not None:
        ref_valid = ref_valid & (~ref_skin_mask)
    if target_skin_mask is not None:
        tgt_valid = tgt_valid & (~target_skin_mask)

    ref_total = max(1, int(ref.valid_mask.sum()))
    tgt_total = max(1, int(target.valid_mask.sum()))

    ref_chrom = ref_valid & (ref_c >= config.HSL_MIN_CHROMA) & (ref_l >= config.HSL_MIN_LUMINANCE)
    tgt_chrom = tgt_valid & (tgt_c >= config.HSL_MIN_CHROMA) & (tgt_l >= config.HSL_MIN_LUMINANCE)

    ref_weights = compute_hsl_band_weights(ref_h)
    tgt_weights = compute_hsl_band_weights(tgt_h)

    ref_dom = np.argmax(ref_weights, axis=-1)
    tgt_dom = np.argmax(tgt_weights, axis=-1)

    settings: dict[str, Any] = {"EnableColorAdjustments": True}
    ref_active_bands = 0
    matched_bands: list[str] = []
    band_fractions: dict[str, tuple[float, float]] = {}

    for idx, band in enumerate(config.HSL_BAND_NAMES):
        ref_band = ref_chrom & (ref_dom == idx)
        tgt_band = tgt_chrom & (tgt_dom == idx)

        frac_ref = float(ref_band.sum()) / float(ref_total)
        frac_tgt = float(tgt_band.sum()) / float(tgt_total)
        band_fractions[band] = (round(frac_ref, 4), round(frac_tgt, 4))

        if frac_ref >= config.HSL_MIN_PIXEL_FRACTION:
            ref_active_bands += 1

        if frac_ref < config.HSL_MIN_PIXEL_FRACTION or frac_tgt < config.HSL_MIN_PIXEL_FRACTION:
            settings[f"HueAdjustment{band}"] = 0
            settings[f"SaturationAdjustment{band}"] = 0
            settings[f"LuminanceAdjustment{band}"] = 0
            continue

        matched_bands.append(band)
        band_conf = min(1.0, min(frac_ref, frac_tgt) / config.HSL_FULL_CONFIDENCE_FRACTION)

        # 1. Hue shift (circular median difference)
        h_ref_med = _circular_median_deg(ref_h[ref_band])
        h_tgt_med = _circular_median_deg(tgt_h[tgt_band])
        dh_deg = float(circular_diff_deg(h_ref_med, h_tgt_med)) * band_conf
        if abs(dh_deg) < config.HSL_HUE_NOISE_EPS:
            hue_adj = 0.0
        else:
            hue_adj = (dh_deg / config.HSL_MAX_HUE_SHIFT_DEG) * 100.0

        # 2. Saturation shift (median chroma ratio)
        c_ref_med = float(np.median(ref_c[ref_band]))
        c_tgt_med = float(np.median(tgt_c[tgt_band]))
        if c_tgt_med > 1.0:
            sat_adj = ((c_ref_med / c_tgt_med) - 1.0) / config.HSL_SAT_SCALE * 100.0 * band_conf
        else:
            sat_adj = 0.0
        if abs(sat_adj) < config.HSL_SAT_NOISE_EPS:
            sat_adj = 0.0

        # 3. Luminance shift (median L* difference)
        dl = (float(np.median(ref_l[ref_band])) - float(np.median(tgt_l[tgt_band]))) * band_conf
        lum_adj = float(np.clip((dl / (config.HSL_LUM_SCALE * 100.0)) * 100.0, -config.HSL_LUM_CROSS_MAX_EST, config.HSL_LUM_CROSS_MAX_EST))
        if abs(lum_adj) < config.HSL_LUM_NOISE_EPS:
            lum_adj = 0.0

        settings[f"HueAdjustment{band}"] = int(round(hue_adj))
        settings[f"SaturationAdjustment{band}"] = int(round(sat_adj))
        settings[f"LuminanceAdjustment{band}"] = int(round(lum_adj))

    diagnostics = {
        "ref_active_bands": ref_active_bands,
        "matched_bands": matched_bands,
        "band_fractions": band_fractions,
    }
    return settings, diagnostics
