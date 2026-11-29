"""Global White Balance estimation from near-neutral midtone pixels (PRD §9.2 #4)."""

from __future__ import annotations

from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.io import LoadedImage, chroma_weighted_trimmed_mean


def _select_midtone_near_neutral(
    img: LoadedImage,
    exclude_mask: np.ndarray | None = None,
) -> tuple[np.ndarray, bool]:
    """Select near-neutral midtone pixels (L in [30, 70], C* < 12 with safe fallback)."""
    l_chan = img.lab[..., 0]
    chroma = img.chroma

    base = img.valid_mask & (l_chan >= config.MIDTONE_L_MIN) & (l_chan <= config.MIDTONE_L_MAX)
    if exclude_mask is not None:
        non_skin = base & (~exclude_mask)
        if non_skin.sum() >= config.NEAR_NEUTRAL_MIN_PIXELS:
            base = non_skin

    strict = base & (chroma < config.NEAR_NEUTRAL_CHROMA)
    if strict.sum() >= config.NEAR_NEUTRAL_MIN_PIXELS:
        return strict, True

    fallback = base & (chroma < config.NEAR_NEUTRAL_FALLBACK_CHROMA)
    if fallback.sum() >= config.NEAR_NEUTRAL_MIN_PIXELS:
        return fallback, False

    # Last resort: lowest-chroma 15% of midtone pixels
    if base.sum() > 0:
        thresh = float(np.percentile(chroma[base], 15.0))
        soft = base & (chroma <= max(thresh, config.NEAR_NEUTRAL_SOFT_CHROMA))
        if soft.sum() > 0:
            return soft, False

    return base, False


def estimate_white_balance(
    ref: LoadedImage,
    target: LoadedImage,
    baseline: dict[str, Any] | None = None,
    ref_skin_mask: np.ndarray | None = None,
    target_skin_mask: np.ndarray | None = None,
    is_raw: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Estimate global WB (`Temperature`/`Tint` for RAW or `Incremental*` for non-RAW).

    Returns `(settings, diagnostics)` where diagnostics reports whether strict
    near-neutral pixels were sufficient.
    """
    base = baseline or {}
    ref_sel, ref_strict = _select_midtone_near_neutral(ref, ref_skin_mask)
    tgt_sel, tgt_strict = _select_midtone_near_neutral(target, target_skin_mask)

    if ref_sel.sum() == 0 or tgt_sel.sum() == 0:
        if is_raw:
            return {
                "WhiteBalance": base.get("WhiteBalance", "As Shot"),
                "Temperature": int(round(float(base.get("Temperature", config.WB_DEFAULT_BASELINE_TEMP)))),
                "Tint": int(round(float(base.get("Tint", config.WB_DEFAULT_BASELINE_TINT)))),
            }, {"strict_neutral": False, "delta_a": 0.0, "delta_b": 0.0}
        return {
            "IncrementalTemperature": int(round(float(base.get("IncrementalTemperature", 0)))),
            "IncrementalTint": int(round(float(base.get("IncrementalTint", 0)))),
        }, {"strict_neutral": False, "delta_a": 0.0, "delta_b": 0.0}

    ref_c = ref.chroma[ref_sel]
    tgt_c = target.chroma[tgt_sel]
    ref_a = chroma_weighted_trimmed_mean(ref.lab[..., 1][ref_sel], ref_c)
    ref_b = chroma_weighted_trimmed_mean(ref.lab[..., 2][ref_sel], ref_c)
    tgt_a = chroma_weighted_trimmed_mean(target.lab[..., 1][tgt_sel], tgt_c)
    tgt_b = chroma_weighted_trimmed_mean(target.lab[..., 2][tgt_sel], tgt_c)

    # Shrink shift conservatively when either image lacked strict near-neutral (C* < 12) pixels
    # so brightly colored scene content never hijacks White Balance (PRD §9.1)
    neutral_trust = 1.0
    if not ref_strict or not tgt_strict:
        ref_med_c = float(np.median(ref.chroma[ref_sel]))
        tgt_med_c = float(np.median(target.chroma[tgt_sel]))
        worst_c = max(ref_med_c, tgt_med_c)
        neutral_trust = float(np.exp(-0.5 * max(0.0, worst_c - config.NEAR_NEUTRAL_CHROMA) / 10.0))

    delta_a = (ref_a - tgt_a) * neutral_trust
    delta_b = (ref_b - tgt_b) * neutral_trust

    if abs(delta_a) < config.WB_A_NOISE_EPS:
        delta_a = 0.0
    if abs(delta_b) < config.WB_B_NOISE_EPS:
        delta_b = 0.0

    diagnostics = {
        "strict_neutral": bool(ref_strict and tgt_strict),
        "ref_neutral_px": int(ref_sel.sum()),
        "target_neutral_px": int(tgt_sel.sum()),
        "delta_a": round(float(delta_a), 3),
        "delta_b": round(float(delta_b), 3),
    }

    if is_raw:
        base_temp = float(base.get("Temperature", config.WB_DEFAULT_BASELINE_TEMP))
        base_temp = max(2000.0, min(50000.0, base_temp))
        base_tint = float(base.get("Tint", config.WB_DEFAULT_BASELINE_TINT))

        # Compute Kelvin change in mireds (1e6 / K); +b* (warmer) => lower mireds => higher Kelvin
        base_mired = 1_000_000.0 / base_temp
        new_mired = base_mired - delta_b * config.WB_MIRED_PER_LAB_B
        new_mired = max(1_000_000.0 / 50000.0, min(1_000_000.0 / 2000.0, new_mired))
        new_temp = 1_000_000.0 / new_mired

        if abs(new_temp - base_temp) < config.WB_MIN_KELVIN_DELTA:
            new_temp = base_temp

        tint_delta = float(np.clip(delta_a * config.WB_TINT_PER_LAB_A, -config.WB_MAX_TINT_DELTA_EST, config.WB_MAX_TINT_DELTA_EST))
        new_tint = base_tint + tint_delta
        if abs(new_tint - base_tint) < config.WB_MIN_TINT_DELTA:
            new_tint = base_tint

        changed = (abs(new_temp - base_temp) >= 1.0) or (abs(new_tint - base_tint) >= 1.0)
        return {
            "WhiteBalance": "Custom" if changed else base.get("WhiteBalance", "As Shot"),
            "Temperature": int(round(new_temp)),
            "Tint": int(round(new_tint)),
        }, diagnostics

    # Non-RAW (JPEG / TIFF / PNG) incremental WB branch
    base_inc_t = float(base.get("IncrementalTemperature", 0))
    base_inc_tint = float(base.get("IncrementalTint", 0))
    new_inc_t = base_inc_t + delta_b * config.WB_INC_TEMP_PER_LAB_B
    new_inc_tint = base_inc_tint + delta_a * config.WB_INC_TINT_PER_LAB_A

    if abs(new_inc_t - base_inc_t) < config.WB_MIN_INC_DELTA:
        new_inc_t = base_inc_t
    if abs(new_inc_tint - base_inc_tint) < config.WB_MIN_INC_DELTA:
        new_inc_tint = base_inc_tint

    return {
        "IncrementalTemperature": int(round(new_inc_t)),
        "IncrementalTint": int(round(new_inc_tint)),
    }, diagnostics
