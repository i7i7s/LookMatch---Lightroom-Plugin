"""Global Vibrance & Saturation estimation from chroma percentiles (PRD §9.2 #7)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.io import LoadedImage


def _select_chroma_values(img: LoadedImage, exclude_mask: np.ndarray | None) -> np.ndarray:
    """Return chroma values of valid non-skin chromatic pixels above floor."""
    mask = img.valid_mask
    if exclude_mask is not None:
        non_skin = mask & (~exclude_mask)
        if non_skin.sum() >= 64:
            mask = non_skin

    chroma = img.chroma[mask]
    above_floor = chroma[chroma >= config.SAT_MIN_CHROMA_FLOOR]
    if above_floor.size >= 64:
        return above_floor
    fallback = chroma[chroma >= 4.0]
    if fallback.size >= 32:
        return fallback
    return chroma


def estimate_saturation(
    ref: LoadedImage,
    target: LoadedImage,
    ref_skin_mask: np.ndarray | None = None,
    target_skin_mask: np.ndarray | None = None,
) -> dict[str, Any]:
    """Estimate global `Vibrance` and `Saturation` from chroma percentiles.

    Uses a ridge-regularized inverse of the simulator's Vibrance + Saturation
    model and guards against opposing extremes on mismatched scenes.
    """
    ref_c = _select_chroma_values(ref, ref_skin_mask)
    tgt_c = _select_chroma_values(target, target_skin_mask)

    if ref_c.size < 16 or tgt_c.size < 16:
        return {"Vibrance": 0, "Saturation": 0}

    p_lo_r, p_hi_r = np.percentile(ref_c, (config.SAT_PERCENTILE_LOW, config.SAT_PERCENTILE_HIGH))
    p_lo_t, p_hi_t = np.percentile(tgt_c, (config.SAT_PERCENTILE_LOW, config.SAT_PERCENTILE_HIGH))

    if p_hi_t < 4.0 or p_lo_t < 1.0:
        return {"Vibrance": 0, "Saturation": 0}

    r_lo = float(np.clip(float(p_lo_r) / float(p_lo_t), 0.55, 1.65))
    r_hi = float(np.clip(float(p_hi_r) / float(p_hi_t), 0.55, 1.65))

    w_lo = math.exp(-float(p_lo_t) / config.VIBRANCE_CHROMA_KNEE)
    w_hi = math.exp(-float(p_hi_t) / config.VIBRANCE_CHROMA_KNEE)

    ratio = r_lo / max(1e-4, r_hi)
    denom = w_lo - ratio * w_hi

    if abs(denom) > 0.05 and abs(ratio - 1.0) > 0.03:
        vib_g = (ratio - 1.0) * denom / (denom * denom + config.VIBRANCE_RIDGE_REG)
        max_vib_g = (config.VIBRANCE_MAX_EST / 100.0) * config.VIBRANCE_SLIDER_GAIN
        vib_g = float(np.clip(vib_g, -max_vib_g, max_vib_g))
        sat_g = (r_hi / max(0.25, 1.0 + vib_g * w_hi)) - 1.0
    else:
        vib_g = 0.0
        sat_g = 0.5 * (r_lo + r_hi) - 1.0

    vibrance = (vib_g / config.VIBRANCE_SLIDER_GAIN) * 100.0
    saturation = (sat_g / config.SAT_SLIDER_GAIN) * 100.0

    # Prevent extreme opposing Vibrance vs Saturation fighting each other on cross-scene pairs
    if vibrance * saturation < 0 and (abs(vibrance) > 20.0 and abs(saturation) > 20.0):
        vibrance *= 0.45
        saturation *= 0.65

    vibrance = float(np.clip(vibrance, -config.VIBRANCE_MAX_EST, config.VIBRANCE_MAX_EST))
    saturation = float(np.clip(saturation, -config.SAT_MAX_EST, config.SAT_MAX_EST))

    if abs(vibrance) < config.VIBRANCE_NOISE_EPS:
        vibrance = 0.0
    if abs(saturation) < config.SAT_NOISE_EPS:
        saturation = 0.0

    return {
        "Vibrance": int(round(vibrance)),
        "Saturation": int(round(saturation)),
    }
