"""Per-zone Color Grading estimation (Shadows / Midtones / Highlights) (PRD §9.2 #5).

Uses verified Lightroom Classic 15.5 SDK keys:
- `SplitToningShadowHue`, `SplitToningShadowSaturation`
- `ColorGradeMidtoneHue`, `ColorGradeMidtoneSat`
- `SplitToningHighlightHue`, `SplitToningHighlightSaturation`
- `ColorGradeBlending`, `SplitToningBalance`
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.io import LoadedImage, chroma_weighted_trimmed_mean, lab_ab_to_hsv_hue_deg


def compute_zone_weights(
    l_chan: np.ndarray,
    blending: float = config.CG_DEFAULT_BLENDING,
    balance: float = config.CG_DEFAULT_BALANCE,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute smooth Shadow / Midtone / Highlight luminance weights in [0, 1]."""
    l_f = l_chan.astype(np.float32, copy=False)
    split_center = 50.0 - (float(balance) / 100.0) * config.CG_BALANCE_MAX_SHIFT_L
    blend_w = config.CG_MIN_BLEND_WIDTH_L + (float(blending) / 100.0) * (
        config.CG_MAX_BLEND_WIDTH_L - config.CG_MIN_BLEND_WIDTH_L
    )
    tau = max(4.0, blend_w * 0.45)

    w_shadow = 1.0 / (1.0 + np.exp(np.clip((l_f - (split_center - 14.0)) / tau, -20.0, 20.0)))
    w_high = 1.0 / (1.0 + np.exp(np.clip(-(l_f - (split_center + 14.0)) / tau, -20.0, 20.0)))
    w_mid = np.exp(-0.5 * ((l_f - config.CG_MIDTONE_CENTER_L) / config.CG_MIDTONE_SIGMA_L) ** 2)

    # Guard extreme black/white clipping
    taper = np.clip(l_f / 4.0, 0.0, 1.0) * np.clip((100.0 - l_f) / 4.0, 0.0, 1.0)
    return (w_shadow * taper).astype(np.float32), (w_mid * taper).astype(np.float32), (w_high * taper).astype(np.float32)


def _select_zone_near_neutral(
    img: LoadedImage,
    l_lo: float,
    l_hi: float,
    exclude_mask: np.ndarray | None = None,
) -> tuple[np.ndarray, bool]:
    """Select near-neutral pixels inside luminance range [l_lo, l_hi]."""
    l_chan = img.lab[..., 0]
    chroma = img.chroma

    zone = img.valid_mask & (l_chan >= l_lo) & (l_chan <= l_hi)
    if exclude_mask is not None:
        non_skin = zone & (~exclude_mask)
        if non_skin.sum() >= config.NEAR_NEUTRAL_MIN_PIXELS:
            zone = non_skin

    strict = zone & (chroma < config.NEAR_NEUTRAL_CHROMA)
    if strict.sum() >= config.NEAR_NEUTRAL_MIN_PIXELS:
        return strict, True

    fallback = zone & (chroma < config.NEAR_NEUTRAL_FALLBACK_CHROMA)
    if fallback.sum() >= config.NEAR_NEUTRAL_MIN_PIXELS:
        return fallback, False

    if zone.sum() > 0:
        thresh = float(np.percentile(chroma[zone], 20.0))
        soft = zone & (chroma <= max(thresh, config.NEAR_NEUTRAL_SOFT_CHROMA))
        if soft.sum() > 0:
            return soft, False

    return zone, False


def _zone_tint_delta(
    ref: LoadedImage,
    target: LoadedImage,
    l_lo: float,
    l_hi: float,
    weight_gain: float,
    ref_skin_mask: np.ndarray | None,
    target_skin_mask: np.ndarray | None,
) -> tuple[int, int, float, float]:
    """Return `(hue_deg, sat, da, db)` for one luminance zone."""
    ref_sel, ref_strict = _select_zone_near_neutral(ref, l_lo, l_hi, ref_skin_mask)
    tgt_sel, tgt_strict = _select_zone_near_neutral(target, l_lo, l_hi, target_skin_mask)

    if ref_sel.sum() < 10 or tgt_sel.sum() < 10:
        return 0, 0, 0.0, 0.0

    # Shrink tint delta smoothly when fallback pixels have high chroma (non-neutral scene content)
    trust = 1.0
    if not ref_strict or not tgt_strict:
        worst_c = max(float(np.median(ref.chroma[ref_sel])), float(np.median(target.chroma[tgt_sel])))
        trust = float(np.exp(-0.5 * max(0.0, worst_c - config.NEAR_NEUTRAL_CHROMA) / 10.0))

    ref_c = ref.chroma[ref_sel]
    tgt_c = target.chroma[tgt_sel]
    da = trust * (
        chroma_weighted_trimmed_mean(ref.lab[..., 1][ref_sel], ref_c)
        - chroma_weighted_trimmed_mean(target.lab[..., 1][tgt_sel], tgt_c)
    ) / max(0.25, weight_gain)
    db = trust * (
        chroma_weighted_trimmed_mean(ref.lab[..., 2][ref_sel], ref_c)
        - chroma_weighted_trimmed_mean(target.lab[..., 2][tgt_sel], tgt_c)
    ) / max(0.25, weight_gain)

    chroma_mag = math.hypot(da, db)
    sat = (chroma_mag / config.CG_LAB_CHROMA_AT_FULL_SAT) * 100.0
    if sat < config.CG_SAT_NOISE_FLOOR:
        return 0, 0, 0.0, 0.0

    ref_l = 0.5 * (l_lo + l_hi)
    hue = int(round(lab_ab_to_hsv_hue_deg(da, db, ref_l=max(35.0, min(70.0, ref_l))))) % 360
    return hue, int(round(sat)), float(da), float(db)


def estimate_color_grading(
    ref: LoadedImage,
    target: LoadedImage,
    ref_skin_mask: np.ndarray | None = None,
    target_skin_mask: np.ndarray | None = None,
) -> dict[str, Any]:
    """Estimate per-zone Color Grading sliders using verified LrC 15.5 key names."""
    # Evaluate average simulator weight in each zone so saturation recovery is calibrated
    w_s, w_m, w_h = compute_zone_weights(target.lab[..., 0])
    l_t = target.lab[..., 0]
    s_mask = target.valid_mask & (l_t < config.SHADOW_L_MAX)
    m_mask = target.valid_mask & (l_t >= config.MIDTONE_L_MIN) & (l_t <= config.MIDTONE_L_MAX)
    h_mask = target.valid_mask & (l_t > config.HIGHLIGHT_L_MIN)

    gain_s = float(np.median(w_s[s_mask])) if s_mask.sum() >= 10 else 0.85
    gain_m = float(np.median(w_m[m_mask])) if m_mask.sum() >= 10 else 0.85
    gain_h = float(np.median(w_h[h_mask])) if h_mask.sum() >= 10 else 0.85

    sh_hue, sh_sat, sh_da, sh_db = _zone_tint_delta(
        ref, target, config.CLIP_L_MIN, config.SHADOW_L_MAX, gain_s, ref_skin_mask, target_skin_mask
    )
    mid_hue, mid_sat, _, _ = _zone_tint_delta(
        ref, target, config.MIDTONE_L_MIN, config.MIDTONE_L_MAX, gain_m, ref_skin_mask, target_skin_mask
    )
    hi_hue, hi_sat, hi_da, hi_db = _zone_tint_delta(
        ref, target, config.HIGHLIGHT_L_MIN, config.CLIP_L_MAX, gain_h, ref_skin_mask, target_skin_mask
    )

    # Estimate Blending & Balance conservatively from Shadow vs Highlight relationship
    blending = config.CG_DEFAULT_BLENDING
    balance = config.CG_DEFAULT_BALANCE
    if sh_sat > 0 and hi_sat > 0:
        # Cosine similarity of shadow & highlight tint vectors: opposing tints -> crisper blend
        dot = (sh_da * hi_da + sh_db * hi_db) / max(1e-6, math.hypot(sh_da, sh_db) * math.hypot(hi_da, hi_db))
        blending = int(round(50.0 + 15.0 * dot))
        balance = int(round(np.clip((hi_sat - sh_sat) * 0.6, -25.0, 25.0)))

    return {
        "EnableSplitToning": True,
        "SplitToningShadowHue": sh_hue,
        "SplitToningShadowSaturation": sh_sat,
        "ColorGradeMidtoneHue": mid_hue,
        "ColorGradeMidtoneSat": mid_sat,
        "SplitToningHighlightHue": hi_hue,
        "SplitToningHighlightSaturation": hi_sat,
        "ColorGradeBlending": blending,
        "SplitToningBalance": balance,
    }
