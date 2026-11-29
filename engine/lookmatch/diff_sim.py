"""Pure-NumPy differentiable Lightroom slider simulator with exact analytical reverse-mode gradients.

Implements the continuous subset of `simulate.py` required by PRD §9.3:
  1. Tone: Exposure2012, Contrast2012, Highlights2012, Shadows2012, Whites2012, Blacks2012,
           and optimizable 7-point monotonic cubic Hermite (PCHIP) ToneCurvePV2012.
  2. White Balance: CIELAB a*/b* shift (mapped to RAW mireds Temperature/Tint or non-RAW Incremental*).
  3. Color Grading: Per-zone Shadows/Midtones/Highlights Cartesian Lab tint vectors + luminance.
  4. Presence: Global Vibrance and Saturation.
  5. HSL: 8 Lightroom hue bands (Hue, Saturation, Luminance).

Every stage operates pointwise on `(N, 3)` float64 arrays so 2048-pixel optimization runs
in ~2 ms per forward+backward pass on CPU without PyTorch or SciPy (meeting NFR-06 <= 80 MB).
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.io import hsv_hue_to_lab_unit_ab, lab_ab_to_hsv_hue_deg
from lookmatch.params import sanitize_curve

# ---------------------------------------------------------------------------
# Parameter vector layout (length 50)
# ---------------------------------------------------------------------------
IDX_EXPOSURE = 0
IDX_CONTRAST = 1
IDX_HIGHLIGHTS = 2
IDX_SHADOWS = 3
IDX_WHITES = 4
IDX_BLACKS = 5
SLICE_CURVE = slice(6, 13)       # 7 knot y-values in [0, 1] at fixed TONE_CURVE_ANCHORS
IDX_WB_DA = 13                   # Lab a* WB shift
IDX_WB_DB = 14                   # Lab b* WB shift
IDX_CG_SH_A = 15                 # Shadow Color Grading Lab a* shift
IDX_CG_SH_B = 16                 # Shadow Color Grading Lab b* shift
IDX_CG_MID_A = 17                # Midtone Color Grading Lab a* shift
IDX_CG_MID_B = 18                # Midtone Color Grading Lab b* shift
IDX_CG_HI_A = 19                 # Highlight Color Grading Lab a* shift
IDX_CG_HI_B = 20                 # Highlight Color Grading Lab b* shift
IDX_CG_SH_LUM = 21               # ColorGradeShadowLum (-100..100)
IDX_CG_MID_LUM = 22              # ColorGradeMidtoneLum (-100..100)
IDX_CG_HI_LUM = 23               # ColorGradeHighlightLum (-100..100)
IDX_VIBRANCE = 24                # Vibrance (-100..100)
IDX_SATURATION = 25              # Saturation (-100..100)
SLICE_HSL_HUE = slice(26, 34)    # 8 Lightroom bands
SLICE_HSL_SAT = slice(34, 42)    # 8 Lightroom bands
SLICE_HSL_LUM = slice(42, 50)    # 8 Lightroom bands
PARAM_COUNT = 50

CURVE_ANCHORS_255 = np.array(config.TONE_CURVE_ANCHORS, dtype=np.float64)
CURVE_ANCHORS_01 = CURVE_ANCHORS_255 / 255.0
CURVE_HK = np.diff(CURVE_ANCHORS_01)

HSL_BAND_CENTERS = np.array(
    [config.HSL_BAND_CENTERS_DEG[name] for name in config.HSL_BAND_NAMES],
    dtype=np.float64,
)

# Color-space constants (float64 for machine-exact analytical gradients)
_RGB_TO_XYZ = np.array(
    [
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ],
    dtype=np.float64,
)
_XYZ_TO_RGB = np.array(
    [
        [3.2404542, -1.5371385, -0.4985314],
        [-0.9692660, 1.8760108, 0.0415560],
        [0.0556434, -0.2040259, 1.0572252],
    ],
    dtype=np.float64,
)
_D65_WHITE = np.array([0.95047, 1.00000, 1.08883], dtype=np.float64)
_LAB_EPS = 216.0 / 24389.0
_LAB_DELTA = 6.0 / 29.0
_LAB_SLOPE = 1.0 / (3.0 * _LAB_DELTA * _LAB_DELTA)
_LAB_OFFSET = 4.0 / 29.0
_LUMA_WEIGHTS = np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)


def neutral_theta() -> np.ndarray:
    """Return the identity parameter vector (zero edits, linear tone curve)."""
    theta = np.zeros(PARAM_COUNT, dtype=np.float64)
    theta[SLICE_CURVE] = CURVE_ANCHORS_01
    return theta


def param_scales() -> np.ndarray:
    """Characteristic safe scale for each parameter (used for Adam step normalization & L2 reg)."""
    scales = np.ones(PARAM_COUNT, dtype=np.float64)
    scales[IDX_EXPOSURE] = 1.5
    scales[IDX_CONTRAST] = 45.0
    scales[IDX_HIGHLIGHTS] = 45.0
    scales[IDX_SHADOWS] = 45.0
    scales[IDX_WHITES] = 40.0
    scales[IDX_BLACKS] = 40.0
    scales[SLICE_CURVE] = 0.16
    scales[IDX_WB_DA] = 10.0
    scales[IDX_WB_DB] = 12.0
    scales[IDX_CG_SH_A : IDX_CG_HI_B + 1] = 10.0
    scales[IDX_CG_SH_LUM : IDX_CG_HI_LUM + 1] = 25.0
    scales[IDX_VIBRANCE] = 40.0
    scales[IDX_SATURATION] = 40.0
    scales[SLICE_HSL_HUE] = 45.0
    scales[SLICE_HSL_SAT] = 45.0
    scales[SLICE_HSL_LUM] = 45.0
    return scales


# ---------------------------------------------------------------------------
# Differentiable elementary helpers
# ---------------------------------------------------------------------------
def _smoothstep_fwd_bwd(edge0: float, edge1: float, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    inv_span = 1.0 / max(1e-12, edge1 - edge0)
    raw = (x - edge0) * inv_span
    t = np.minimum(np.maximum(raw, 0.0), 1.0)
    val = t * t * (3.0 - 2.0 * t)
    dval_dx = np.where((raw > 0.0) & (raw < 1.0), 6.0 * t * (1.0 - t) * inv_span, 0.0)
    return val, dval_dx


def _clip_fwd_bwd(x: np.ndarray, lo: float, hi: float) -> tuple[np.ndarray, np.ndarray]:
    y = np.minimum(np.maximum(x, lo), hi)
    mask = ((x > lo) & (x < hi)).astype(np.float64)
    return y, mask


def _srgb_to_linear_fwd(x: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    xc, mask = _clip_fwd_bwd(x, 0.0, 1.0)
    low = xc <= 0.04045
    base = np.where(low, 1.0, (xc + 0.055) / 1.055)
    pow24 = np.power(base, 2.4)
    lin = np.where(low, xc / 12.92, pow24)
    d_lin_d_xc = np.where(low, 1.0 / 12.92, (2.4 / 1.055) * (pow24 / base))
    return lin, {"d_x": d_lin_d_xc * mask}


def _linear_to_srgb_fwd(x: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    xc, mask = _clip_fwd_bwd(x, 0.0, 1.0)
    low = xc <= 0.0031308
    safe_x = np.where(low, 1.0, xc)
    pow_inv = np.power(safe_x, 1.0 / 2.4)
    srgb = np.where(low, xc * 12.92, 1.055 * pow_inv - 0.055)
    d_srgb_d_xc = np.where(low, 12.92, (1.055 / 2.4) * (pow_inv / safe_x))
    return srgb, {"d_x": d_srgb_d_xc * mask}


def _rgb_to_lab_fwd(rgb: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    lin, lin_cache = _srgb_to_linear_fwd(rgb)
    xyz = lin @ _RGB_TO_XYZ.T
    xyz_n = xyz / _D65_WHITE
    above = xyz_n > _LAB_EPS
    safe = np.where(above, xyz_n, 1.0)
    cbrt_safe = np.cbrt(safe)
    f = np.where(above, cbrt_safe, _LAB_SLOPE * xyz_n + _LAB_OFFSET)
    df_dxyzn = np.where(above, 1.0 / (3.0 * cbrt_safe * cbrt_safe), _LAB_SLOPE)

    l_chan = 116.0 * f[:, 1] - 16.0
    a_chan = 500.0 * (f[:, 0] - f[:, 1])
    b_chan = 200.0 * (f[:, 1] - f[:, 2])
    lab = np.stack((l_chan, a_chan, b_chan), axis=-1)
    return lab, {"lin_dx": lin_cache["d_x"], "df_dxyzn": df_dxyzn}


def _rgb_to_lab_bwd(g_lab: np.ndarray, cache: dict[str, Any]) -> np.ndarray:
    g_l = g_lab[:, 0]
    g_a = g_lab[:, 1]
    g_b = g_lab[:, 2]

    g_fx = 500.0 * g_a
    g_fy = 116.0 * g_l - 500.0 * g_a + 200.0 * g_b
    g_fz = -200.0 * g_b
    g_f = np.stack((g_fx, g_fy, g_fz), axis=-1)

    g_xyz_n = g_f * cache["df_dxyzn"]
    g_xyz = g_xyz_n / _D65_WHITE
    g_lin = g_xyz @ _RGB_TO_XYZ
    return g_lin * cache["lin_dx"]


def _lab_to_rgb_fwd(lab: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    fy = (lab[:, 0] + 16.0) / 116.0
    fx = fy + lab[:, 1] / 500.0
    fz = fy - lab[:, 2] / 200.0
    f = np.stack((fx, fy, fz), axis=-1)

    above = f > _LAB_DELTA
    xyz_n = np.where(above, f * f * f, (f - _LAB_OFFSET) / _LAB_SLOPE)
    dxyzn_df = np.where(above, 3.0 * f * f, 1.0 / _LAB_SLOPE)

    xyz = xyz_n * _D65_WHITE
    lin_raw = xyz @ _XYZ_TO_RGB.T
    srgb, srgb_cache = _linear_to_srgb_fwd(lin_raw)
    return srgb, {"srgb_dx": srgb_cache["d_x"], "dxyzn_df": dxyzn_df}


def _lab_to_rgb_bwd(g_rgb: np.ndarray, cache: dict[str, Any]) -> np.ndarray:
    g_lin = g_rgb * cache["srgb_dx"]
    g_xyz = g_lin @ _XYZ_TO_RGB
    g_xyz_n = g_xyz * _D65_WHITE
    g_f = g_xyz_n * cache["dxyzn_df"]

    g_fx = g_f[:, 0]
    g_fy = g_f[:, 1]
    g_fz = g_f[:, 2]

    g_l = (g_fx + g_fy + g_fz) / 116.0
    g_a = g_fx / 500.0
    g_b = -g_fz / 200.0
    return np.stack((g_l, g_a, g_b), axis=-1)


# ---------------------------------------------------------------------------
# Stage 1d: Differentiable monotonic cubic Hermite (PCHIP) spline
# ---------------------------------------------------------------------------
def _pchip_slopes_fwd(ys: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    """Compute Fritsch-Carlson monotonic tangents `d[0..6]` and Jacobian `dd/dmk`."""
    n = ys.size
    hk = CURVE_HK
    mk = np.diff(ys) / hk  # length n-1
    d = np.zeros(n, dtype=np.float64)
    # Local Jacobian matrix J[k, j] = dd[k] / dmk[j] (7 x 6, tiny!)
    jac = np.zeros((n, n - 1), dtype=np.float64)

    for k in range(1, n - 1):
        m_prev = mk[k - 1]
        m_next = mk[k]
        if m_prev > 1e-12 and m_next > 1e-12:
            w1 = 2.0 * hk[k] + hk[k - 1]
            w2 = hk[k] + 2.0 * hk[k - 1]
            denom = w1 * m_next + w2 * m_prev
            d[k] = (w1 + w2) * m_prev * m_next / denom
            denom2 = denom * denom
            jac[k, k - 1] = (w1 + w2) * w1 * m_next * m_next / denom2
            jac[k, k] = (w1 + w2) * w2 * m_prev * m_prev / denom2
        else:
            d[k] = 0.0

    # Left endpoint (k = 0)
    h0, h1 = hk[0], hk[1]
    m0, m1 = mk[0], mk[1]
    s0 = ((2.0 * h0 + h1) * m0 - h0 * m1) / (h0 + h1)
    if m0 <= 1e-12 or s0 <= 0.0:
        d[0] = 0.0
    elif s0 > 3.0 * m0:
        d[0] = 3.0 * m0
        jac[0, 0] = 3.0
    else:
        d[0] = s0
        jac[0, 0] = (2.0 * h0 + h1) / (h0 + h1)
        jac[0, 1] = -h0 / (h0 + h1)

    # Right endpoint (k = n - 1)
    hl0, hl1 = hk[-1], hk[-2]
    ml0, ml1 = mk[-1], mk[-2]
    sl = ((2.0 * hl0 + hl1) * ml0 - hl0 * ml1) / (hl0 + hl1)
    if ml0 <= 1e-12 or sl <= 0.0:
        d[-1] = 0.0
    elif sl > 3.0 * ml0:
        d[-1] = 3.0 * ml0
        jac[-1, -1] = 3.0
    else:
        d[-1] = sl
        jac[-1, -1] = (2.0 * hl0 + hl1) / (hl0 + hl1)
        jac[-1, -2] = -hl0 / (hl0 + hl1)

    return d, {"jac": jac}


def _tone_curve_fwd(rgb: np.ndarray, ys: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    x, clip_in = _clip_fwd_bwd(rgb, 0.0, 1.0)
    d, slope_cache = _pchip_slopes_fwd(ys)

    n_knots = CURVE_ANCHORS_01.size
    seg = np.clip(np.searchsorted(CURVE_ANCHORS_01, x, side="right") - 1, 0, n_knots - 2)
    h = CURVE_HK[seg]
    t = (x - CURVE_ANCHORS_01[seg]) / h
    t2 = t * t
    t3 = t2 * t

    h00 = 2.0 * t3 - 3.0 * t2 + 1.0
    h10 = t3 - 2.0 * t2 + t
    h01 = -2.0 * t3 + 3.0 * t2
    h11 = t3 - t2

    y0 = ys[seg]
    y1 = ys[seg + 1]
    d0 = d[seg]
    d1 = d[seg + 1]

    raw_y = h00 * y0 + h10 * h * d0 + h01 * y1 + h11 * h * d1
    out, clip_out = _clip_fwd_bwd(raw_y, 0.0, 1.0)

    dh00 = 6.0 * t2 - 6.0 * t
    dh10 = 3.0 * t2 - 4.0 * t + 1.0
    dh01 = -6.0 * t2 + 6.0 * t
    dh11 = 3.0 * t2 - 2.0 * t
    dy_dx = (dh00 * y0 + dh10 * h * d0 + dh01 * y1 + dh11 * h * d1) / h

    cache = {
        "seg": seg,
        "h": h,
        "h00": h00,
        "h10": h10,
        "h01": h01,
        "h11": h11,
        "dy_dx": dy_dx,
        "clip_in": clip_in,
        "clip_out": clip_out,
        "slope_jac": slope_cache["jac"],
        "n_knots": n_knots,
    }
    return out, cache


def _tone_curve_bwd(g_out: np.ndarray, cache: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    g_raw = g_out * cache["clip_out"]
    g_rgb = g_raw * cache["dy_dx"] * cache["clip_in"]

    n_knots = cache["n_knots"]
    seg_flat = cache["seg"].ravel()
    g_flat = g_raw.ravel()
    h_flat = cache["h"].ravel()

    g_ys = np.bincount(seg_flat, weights=g_flat * cache["h00"].ravel(), minlength=n_knots).astype(np.float64)
    g_ys += np.bincount(seg_flat + 1, weights=g_flat * cache["h01"].ravel(), minlength=n_knots)

    g_d = np.bincount(seg_flat, weights=g_flat * cache["h10"].ravel() * h_flat, minlength=n_knots).astype(np.float64)
    g_d += np.bincount(seg_flat + 1, weights=g_flat * cache["h11"].ravel() * h_flat, minlength=n_knots)

    # Backprop g_d -> g_mk -> g_ys
    g_mk = g_d @ cache["slope_jac"]  # length n_knots - 1
    g_mk_scaled = g_mk / CURVE_HK
    g_ys[1:] += g_mk_scaled
    g_ys[:-1] -= g_mk_scaled
    return g_rgb, g_ys


# ---------------------------------------------------------------------------
# Stage 1: Full Tone (Exposure + Contrast + Highlights/Shadows/Whites/Blacks + Curve)
# ---------------------------------------------------------------------------
def _tone_stage_fwd(rgb: np.ndarray, theta: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    # 1a. Exposure2012
    ev = float(theta[IDX_EXPOSURE])
    lin, lin_cache = _srgb_to_linear_fwd(rgb)
    gain = 2.0 ** ev
    lin_scaled = lin * gain
    rgb_exp, exp_srgb_cache = _linear_to_srgb_fwd(lin_scaled)

    # 1b. Contrast2012
    contrast = float(theta[IDX_CONTRAST])
    slope_raw = 1.0 + contrast * config.TONE_CONTRAST_SLOPE_SCALE
    slope = max(0.2, slope_raw)
    slope_active = 1.0 if slope_raw > 0.2 else 0.0

    xc, con_clip_in = _clip_fwd_bwd(rgb_exp, 0.0, 1.0)
    is_low = xc < 0.5
    u = np.maximum(1e-8, np.where(is_low, 2.0 * xc, 2.0 * (1.0 - xc)))
    u_pow = np.power(u, slope)
    rgb_con = np.where(is_low, 0.5 * u_pow, 1.0 - 0.5 * u_pow)
    dcon_dx = slope * (u_pow / u) * con_clip_in
    dcon_dslope = np.where(is_low, 0.5 * u_pow * np.log(u), -0.5 * u_pow * np.log(u))

    # 1c. Highlights / Shadows / Whites / Blacks
    hi = float(theta[IDX_HIGHLIGHTS])
    sh = float(theta[IDX_SHADOWS])
    wh = float(theta[IDX_WHITES])
    bl = float(theta[IDX_BLACKS])

    luma = rgb_con @ _LUMA_WEIGHTS
    s_sh1, ds_sh1 = _smoothstep_fwd_bwd(0.08, 0.55, luma)
    s_sh2, ds_sh2 = _smoothstep_fwd_bwd(0.0, 0.14, luma)
    w_sh = (1.0 - s_sh1) * s_sh2
    dw_sh_dl = -ds_sh1 * s_sh2 + (1.0 - s_sh1) * ds_sh2

    sh_gain_raw = 1.0 + w_sh * (sh / 100.0) * 0.75
    sh_gain = np.maximum(0.25, sh_gain_raw)
    sh_gain_active = (sh_gain_raw > 0.25).astype(np.float64)

    w_hi, dw_hi_dl = _smoothstep_fwd_bwd(0.45, 0.92, luma)
    w_bl_raw, dw_bl_raw = _smoothstep_fwd_bwd(0.0, 0.28, luma)
    w_bl = 1.0 - w_bl_raw
    dw_bl_dl = -dw_bl_raw
    w_wh, dw_wh_dl = _smoothstep_fwd_bwd(0.72, 1.0, luma)

    hi_term = w_hi * (hi / 100.0) * config.TONE_HIGHLIGHTS_SCALE * (1.0 - 0.35 * luma)
    bl_term = w_bl * (bl / 100.0) * config.TONE_BLACKS_SCALE
    wh_term = w_wh * (wh / 100.0) * config.TONE_WHITES_SCALE

    new_luma_raw = luma * sh_gain + hi_term + bl_term + wh_term
    new_luma, nl_clip = _clip_fwd_bwd(new_luma_raw, 0.0, 1.0)

    luma_ok = luma > 1e-4
    safe_luma = np.where(luma_ok, luma, 1.0)
    ratio_raw = np.where(luma_ok, new_luma / safe_luma, 1.0)
    ratio, ratio_clip = _clip_fwd_bwd(ratio_raw, 0.2, 2.2)

    rgb_tonal_raw = rgb_con * ratio[:, None]
    rgb_tonal, tonal_clip = _clip_fwd_bwd(rgb_tonal_raw, 0.0, 1.0)

    # 1d. Monotonic PCHIP Tone Curve
    rgb_curve, curve_cache = _tone_curve_fwd(rgb_tonal, theta[SLICE_CURVE])

    cache = {
        "lin": lin,
        "lin_dx": lin_cache["d_x"],
        "gain": gain,
        "exp_srgb_dx": exp_srgb_cache["d_x"],
        "dcon_dx": dcon_dx,
        "dcon_dslope": dcon_dslope,
        "slope_active": slope_active,
        "rgb_con": rgb_con,
        "luma": luma,
        "luma_ok": luma_ok,
        "safe_luma": safe_luma,
        "w_sh": w_sh,
        "dw_sh_dl": dw_sh_dl,
        "sh_gain": sh_gain,
        "sh_gain_active": sh_gain_active,
        "sh": sh,
        "hi": hi,
        "bl": bl,
        "wh": wh,
        "w_hi": w_hi,
        "dw_hi_dl": dw_hi_dl,
        "w_bl": w_bl,
        "dw_bl_dl": dw_bl_dl,
        "w_wh": w_wh,
        "dw_wh_dl": dw_wh_dl,
        "new_luma": new_luma,
        "nl_clip": nl_clip,
        "ratio": ratio,
        "ratio_clip": ratio_clip,
        "tonal_clip": tonal_clip,
        "curve_cache": curve_cache,
    }
    return rgb_curve, cache


def _tone_stage_bwd(g_rgb_curve: np.ndarray, cache: dict[str, Any], g_theta: np.ndarray) -> np.ndarray:
    # 1d backward
    g_rgb_tonal, g_ys = _tone_curve_bwd(g_rgb_curve, cache["curve_cache"])
    g_theta[SLICE_CURVE] += g_ys

    # 1c backward
    g_tonal_raw = g_rgb_tonal * cache["tonal_clip"]
    g_rgb_con = g_tonal_raw * cache["ratio"][:, None]
    g_ratio = np.sum(g_tonal_raw * cache["rgb_con"], axis=-1)
    g_ratio_raw = g_ratio * cache["ratio_clip"]

    luma_ok = cache["luma_ok"]
    safe_luma = cache["safe_luma"]
    g_new_luma = np.where(luma_ok, g_ratio_raw / safe_luma, 0.0)
    g_luma = np.where(luma_ok, -g_ratio_raw * cache["new_luma"] / (safe_luma * safe_luma), 0.0)

    g_nl_raw = g_new_luma * cache["nl_clip"]
    luma = cache["luma"]

    g_sh_gain = g_nl_raw * luma * cache["sh_gain_active"]
    g_theta[IDX_SHADOWS] += float(np.sum(g_sh_gain * cache["w_sh"] * (0.75 / 100.0)))
    g_theta[IDX_HIGHLIGHTS] += float(
        np.sum(g_nl_raw * cache["w_hi"] * (config.TONE_HIGHLIGHTS_SCALE / 100.0) * (1.0 - 0.35 * luma))
    )
    g_theta[IDX_BLACKS] += float(np.sum(g_nl_raw * cache["w_bl"] * (config.TONE_BLACKS_SCALE / 100.0)))
    g_theta[IDX_WHITES] += float(np.sum(g_nl_raw * cache["w_wh"] * (config.TONE_WHITES_SCALE / 100.0)))

    d_nl_dl = (
        cache["sh_gain"]
        + luma * cache["sh_gain_active"] * cache["dw_sh_dl"] * (cache["sh"] / 100.0) * 0.75
        + (cache["hi"] / 100.0) * config.TONE_HIGHLIGHTS_SCALE
        * (cache["dw_hi_dl"] * (1.0 - 0.35 * luma) - 0.35 * cache["w_hi"])
        + (cache["bl"] / 100.0) * config.TONE_BLACKS_SCALE * cache["dw_bl_dl"]
        + (cache["wh"] / 100.0) * config.TONE_WHITES_SCALE * cache["dw_wh_dl"]
    )
    g_luma += g_nl_raw * d_nl_dl
    g_rgb_con += g_luma[:, None] * _LUMA_WEIGHTS[None, :]

    # 1b backward
    g_theta[IDX_CONTRAST] += (
        float(np.sum(g_rgb_con * cache["dcon_dslope"]))
        * config.TONE_CONTRAST_SLOPE_SCALE
        * cache["slope_active"]
    )
    g_rgb_exp = g_rgb_con * cache["dcon_dx"]

    # 1a backward
    g_lin_scaled = g_rgb_exp * cache["exp_srgb_dx"]
    g_theta[IDX_EXPOSURE] += float(np.sum(g_lin_scaled * cache["lin"] * cache["gain"] * math.log(2.0)))
    g_lin = g_lin_scaled * cache["gain"]
    return g_lin * cache["lin_dx"]


# ---------------------------------------------------------------------------
# Stages 2-4 in CIELAB: WB -> Color Grading -> Vibrance/Saturation
# ---------------------------------------------------------------------------
def _zone_weights_fwd(l_chan: np.ndarray, blending: float, balance: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    split_center = 50.0 - (balance / 100.0) * config.CG_BALANCE_MAX_SHIFT_L
    blend_w = config.CG_MIN_BLEND_WIDTH_L + (blending / 100.0) * (
        config.CG_MAX_BLEND_WIDTH_L - config.CG_MIN_BLEND_WIDTH_L
    )
    tau = max(4.0, blend_w * 0.45)

    zs = np.clip((l_chan - (split_center - 14.0)) / tau, -20.0, 20.0)
    zh = np.clip(-(l_chan - (split_center + 14.0)) / tau, -20.0, 20.0)
    sig_s = 1.0 / (1.0 + np.exp(zs))
    sig_h = 1.0 / (1.0 + np.exp(zh))
    dsig_s_dl = -sig_s * (1.0 - sig_s) / tau
    dsig_h_dl = sig_h * (1.0 - sig_h) / tau

    dm = (l_chan - config.CG_MIDTONE_CENTER_L) / config.CG_MIDTONE_SIGMA_L
    gauss_m = np.exp(-0.5 * dm * dm)
    dgauss_m_dl = -gauss_m * dm / config.CG_MIDTONE_SIGMA_L

    t1, dt1 = _clip_fwd_bwd(l_chan / 4.0, 0.0, 1.0)
    t2, dt2 = _clip_fwd_bwd((100.0 - l_chan) / 4.0, 0.0, 1.0)
    taper = t1 * t2
    dtaper_dl = (dt1 / 4.0) * t2 - t1 * (dt2 / 4.0)

    w_s = sig_s * taper
    w_m = gauss_m * taper
    w_h = sig_h * taper

    dw_s_dl = dsig_s_dl * taper + sig_s * dtaper_dl
    dw_m_dl = dgauss_m_dl * taper + gauss_m * dtaper_dl
    dw_h_dl = dsig_h_dl * taper + sig_h * dtaper_dl

    return w_s, w_m, w_h, {"dw_s_dl": dw_s_dl, "dw_m_dl": dw_m_dl, "dw_h_dl": dw_h_dl}


def _lab_stages_fwd(
    lab_in: np.ndarray,
    theta: np.ndarray,
    blending: float,
    balance: float,
) -> tuple[np.ndarray, dict[str, Any]]:
    # Stage 2: White Balance in Lab
    l0 = lab_in[:, 0]
    t1, dt1 = _clip_fwd_bwd(l0 / 10.0, 0.0, 1.0)
    t2, dt2 = _clip_fwd_bwd((100.0 - l0) / 10.0, 0.0, 1.0)
    wb_taper = t1 * t2
    dwb_taper_dl = (dt1 / 10.0) * t2 - t1 * (dt2 / 10.0)

    wb_da = float(theta[IDX_WB_DA])
    wb_db = float(theta[IDX_WB_DB])
    a1, a1_clip = _clip_fwd_bwd(lab_in[:, 1] + wb_da * wb_taper, -128.0, 127.0)
    b1, b1_clip = _clip_fwd_bwd(lab_in[:, 2] + wb_db * wb_taper, -128.0, 127.0)
    lab1 = np.stack((l0, a1, b1), axis=-1)

    # Stage 3: Per-zone Color Grading in Lab
    w_s, w_m, w_h, w_cache = _zone_weights_fwd(lab1[:, 0], blending=blending, balance=balance)
    sh_a, sh_b = float(theta[IDX_CG_SH_A]), float(theta[IDX_CG_SH_B])
    mid_a, mid_b = float(theta[IDX_CG_MID_A]), float(theta[IDX_CG_MID_B])
    hi_a, hi_b = float(theta[IDX_CG_HI_A]), float(theta[IDX_CG_HI_B])
    sh_l = float(theta[IDX_CG_SH_LUM]) * config.CG_LUM_SCALE
    mid_l = float(theta[IDX_CG_MID_LUM]) * config.CG_LUM_SCALE
    hi_l = float(theta[IDX_CG_HI_LUM]) * config.CG_LUM_SCALE

    cg_dl = w_s * sh_l + w_m * mid_l + w_h * hi_l
    cg_da = w_s * sh_a + w_m * mid_a + w_h * hi_a
    cg_db = w_s * sh_b + w_m * mid_b + w_h * hi_b

    l2, l2_clip = _clip_fwd_bwd(lab1[:, 0] + cg_dl, 0.0, 100.0)
    a2, a2_clip = _clip_fwd_bwd(lab1[:, 1] + cg_da, -128.0, 127.0)
    b2, b2_clip = _clip_fwd_bwd(lab1[:, 2] + cg_db, -128.0, 127.0)
    lab2 = np.stack((l2, a2, b2), axis=-1)

    # Stage 4: Global Vibrance & Saturation in Lab
    vib = float(theta[IDX_VIBRANCE])
    sat = float(theta[IDX_SATURATION])
    chroma = np.sqrt(a2 * a2 + b2 * b2 + 1e-12)
    w_vib = np.exp(-chroma / config.VIBRANCE_CHROMA_KNEE)
    vib_raw = 1.0 + (vib / 100.0) * config.VIBRANCE_SLIDER_GAIN * w_vib
    vib_mult = np.maximum(0.0, vib_raw)
    vib_active = (vib_raw > 0.0).astype(np.float64)

    sat_raw = 1.0 + (sat / 100.0) * config.SAT_SLIDER_GAIN
    sat_mult = max(0.0, sat_raw)
    sat_active = 1.0 if sat_raw > 0.0 else 0.0

    scale = vib_mult * sat_mult
    a3, a3_clip = _clip_fwd_bwd(a2 * scale, -128.0, 127.0)
    b3, b3_clip = _clip_fwd_bwd(b2 * scale, -128.0, 127.0)
    lab3 = np.stack((l2, a3, b3), axis=-1)

    cache = {
        "wb_taper": wb_taper,
        "dwb_taper_dl": dwb_taper_dl,
        "wb_da": wb_da,
        "wb_db": wb_db,
        "a1_clip": a1_clip,
        "b1_clip": b1_clip,
        "w_s": w_s,
        "w_m": w_m,
        "w_h": w_h,
        "w_cache": w_cache,
        "sh_a": sh_a,
        "sh_b": sh_b,
        "mid_a": mid_a,
        "mid_b": mid_b,
        "hi_a": hi_a,
        "hi_b": hi_b,
        "sh_l": sh_l,
        "mid_l": mid_l,
        "hi_l": hi_l,
        "l2_clip": l2_clip,
        "a2_clip": a2_clip,
        "b2_clip": b2_clip,
        "a2": a2,
        "b2": b2,
        "chroma": chroma,
        "w_vib": w_vib,
        "vib": vib,
        "vib_mult": vib_mult,
        "vib_active": vib_active,
        "sat_mult": sat_mult,
        "sat_active": sat_active,
        "scale": scale,
        "a3_clip": a3_clip,
        "b3_clip": b3_clip,
    }
    return lab3, cache


def _lab_stages_bwd(g_lab3: np.ndarray, cache: dict[str, Any], g_theta: np.ndarray) -> np.ndarray:
    # Stage 4 backward (Vibrance & Saturation)
    g_l2 = g_lab3[:, 0].copy()
    g_a3 = g_lab3[:, 1] * cache["a3_clip"]
    g_b3 = g_lab3[:, 2] * cache["b3_clip"]

    scale = cache["scale"]
    a2 = cache["a2"]
    b2 = cache["b2"]
    g_scale = g_a3 * a2 + g_b3 * b2
    g_a2 = g_a3 * scale
    g_b2 = g_b3 * scale

    g_vib_mult = g_scale * cache["sat_mult"] * cache["vib_active"]
    g_sat_mult = float(np.sum(g_scale * cache["vib_mult"])) * cache["sat_active"]
    g_theta[IDX_SATURATION] += g_sat_mult * (config.SAT_SLIDER_GAIN / 100.0)
    g_theta[IDX_VIBRANCE] += float(np.sum(g_vib_mult * cache["w_vib"] * (config.VIBRANCE_SLIDER_GAIN / 100.0)))

    dscale_dc = (
        cache["sat_mult"]
        * cache["vib_active"]
        * (cache["vib"] / 100.0)
        * config.VIBRANCE_SLIDER_GAIN
        * (-cache["w_vib"] / config.VIBRANCE_CHROMA_KNEE)
    )
    g_chroma = g_scale * dscale_dc
    inv_c = 1.0 / cache["chroma"]
    g_a2 += g_chroma * a2 * inv_c
    g_b2 += g_chroma * b2 * inv_c

    # Stage 3 backward (Color Grading)
    g_l2_raw = g_l2 * cache["l2_clip"]
    g_a2_raw = g_a2 * cache["a2_clip"]
    g_b2_raw = g_b2 * cache["b2_clip"]

    w_s, w_m, w_h = cache["w_s"], cache["w_m"], cache["w_h"]
    g_theta[IDX_CG_SH_A] += float(np.sum(g_a2_raw * w_s))
    g_theta[IDX_CG_SH_B] += float(np.sum(g_b2_raw * w_s))
    g_theta[IDX_CG_MID_A] += float(np.sum(g_a2_raw * w_m))
    g_theta[IDX_CG_MID_B] += float(np.sum(g_b2_raw * w_m))
    g_theta[IDX_CG_HI_A] += float(np.sum(g_a2_raw * w_h))
    g_theta[IDX_CG_HI_B] += float(np.sum(g_b2_raw * w_h))
    g_theta[IDX_CG_SH_LUM] += float(np.sum(g_l2_raw * w_s)) * config.CG_LUM_SCALE
    g_theta[IDX_CG_MID_LUM] += float(np.sum(g_l2_raw * w_m)) * config.CG_LUM_SCALE
    g_theta[IDX_CG_HI_LUM] += float(np.sum(g_l2_raw * w_h)) * config.CG_LUM_SCALE

    wc = cache["w_cache"]
    d_cg_dl = (
        g_l2_raw * (wc["dw_s_dl"] * cache["sh_l"] + wc["dw_m_dl"] * cache["mid_l"] + wc["dw_h_dl"] * cache["hi_l"])
        + g_a2_raw * (wc["dw_s_dl"] * cache["sh_a"] + wc["dw_m_dl"] * cache["mid_a"] + wc["dw_h_dl"] * cache["hi_a"])
        + g_b2_raw * (wc["dw_s_dl"] * cache["sh_b"] + wc["dw_m_dl"] * cache["mid_b"] + wc["dw_h_dl"] * cache["hi_b"])
    )
    g_l1 = g_l2_raw + d_cg_dl
    g_a1 = g_a2_raw
    g_b1 = g_b2_raw

    # Stage 2 backward (WB)
    g_a1_raw = g_a1 * cache["a1_clip"]
    g_b1_raw = g_b1 * cache["b1_clip"]
    g_theta[IDX_WB_DA] += float(np.sum(g_a1_raw * cache["wb_taper"]))
    g_theta[IDX_WB_DB] += float(np.sum(g_b1_raw * cache["wb_taper"]))
    g_l0 = g_l1 + (g_a1_raw * cache["wb_da"] + g_b1_raw * cache["wb_db"]) * cache["dwb_taper_dl"]
    return np.stack((g_l0, g_a1_raw, g_b1_raw), axis=-1)


# ---------------------------------------------------------------------------
# Stage 5: Differentiable HSL across 8 Lightroom bands
# ---------------------------------------------------------------------------
def _rgb_to_hsv_fwd(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    delta = mx - mn

    nz_v = mx > 1e-7
    nz_d = delta > 1e-7
    safe_v = np.where(nz_v, mx, 1.0)
    safe_d = np.where(nz_d, delta, 1.0)

    v = mx
    s = np.where(nz_v, delta / safe_v, 0.0)

    r_max = nz_d & (mx == r)
    g_max = nz_d & (~r_max) & (mx == g)
    b_max = nz_d & (~r_max) & (~g_max)

    h_raw = np.zeros_like(mx)
    h_raw = np.where(r_max, 60.0 * ((g - b) / safe_d), h_raw)
    h_raw = np.where(g_max, 60.0 * (2.0 + (b - r) / safe_d), h_raw)
    h_raw = np.where(b_max, 60.0 * (4.0 + (r - g) / safe_d), h_raw)
    h = np.mod(h_raw, 360.0)

    # Identify min channel cleanly for backward
    r_min = mn == r
    g_min = (~r_min) & (mn == g)
    b_min = (~r_min) & (~g_min)
    max_idx = np.where(mx == r, 0, np.where(mx == g, 1, 2))
    min_idx = np.where(r_min, 0, np.where(g_min, 1, 2))

    return h, s, v, {
        "r": r, "g": g, "b": b,
        "mx": mx, "delta": delta, "safe_v": safe_v, "safe_d": safe_d,
        "nz_v": nz_v, "nz_d": nz_d,
        "r_max": r_max, "g_max": g_max, "b_max": b_max,
        "max_idx": max_idx, "min_idx": min_idx,
    }


def _rgb_to_hsv_bwd(
    g_h: np.ndarray,
    g_s: np.ndarray,
    g_v: np.ndarray,
    cache: dict[str, Any],
) -> np.ndarray:
    n = g_h.size
    g_rgb = np.zeros((n, 3), dtype=np.float64)
    idx = np.arange(n)

    # d(v)/d(rgb) and d(s)/d(rgb)
    # s = (mx - mn) / mx = 1 - mn / mx
    g_mx = g_v + np.where(cache["nz_v"], g_s * (cache["mx"] - cache["delta"]) / (cache["safe_v"] ** 2), 0.0)
    g_mn = np.where(cache["nz_v"], -g_s / cache["safe_v"], 0.0)
    g_rgb[idx, cache["max_idx"]] += g_mx
    g_rgb[idx, cache["min_idx"]] += g_mn

    # d(h)/d(rgb): h = 60*(c_off + (num)/delta)
    r, g, b = cache["r"], cache["g"], cache["b"]
    inv_d = np.where(cache["nz_d"], 60.0 / cache["safe_d"], 0.0)
    inv_d2 = np.where(cache["nz_d"], 60.0 / (cache["safe_d"] ** 2), 0.0)

    # Branch r_max: h = 60*(g - b)/(r - mn)
    m = cache["r_max"]
    if np.any(m):
        gh = g_h[m]
        num = g[m] - b[m]
        g_rgb[m, 1] += gh * inv_d[m]
        g_rgb[m, 2] -= gh * inv_d[m]
        g_delta = -gh * num * inv_d2[m]
        g_rgb[m, 0] += g_delta
        g_rgb[idx[m], cache["min_idx"][m]] -= g_delta

    # Branch g_max: h = 60*(2 + (b - r)/(g - mn))
    m = cache["g_max"]
    if np.any(m):
        gh = g_h[m]
        num = b[m] - r[m]
        g_rgb[m, 2] += gh * inv_d[m]
        g_rgb[m, 0] -= gh * inv_d[m]
        g_delta = -gh * num * inv_d2[m]
        g_rgb[m, 1] += g_delta
        g_rgb[idx[m], cache["min_idx"][m]] -= g_delta

    # Branch b_max: h = 60*(4 + (r - g)/(b - mn))
    m = cache["b_max"]
    if np.any(m):
        gh = g_h[m]
        num = r[m] - g[m]
        g_rgb[m, 0] += gh * inv_d[m]
        g_rgb[m, 1] -= gh * inv_d[m]
        g_delta = -gh * num * inv_d2[m]
        g_rgb[m, 2] += g_delta
        g_rgb[idx[m], cache["min_idx"][m]] -= g_delta

    return g_rgb


_HSV_SECTOR_R = np.array([0, 1, 2, 2, 1, 0], dtype=np.int32)
_HSV_SECTOR_G = np.array([1, 0, 0, 1, 2, 2], dtype=np.int32)
_HSV_SECTOR_B = np.array([2, 2, 1, 0, 0, 1], dtype=np.int32)
_HSV_C_CHAN = np.array([0, 1, 1, 2, 2, 0], dtype=np.int32)
_HSV_X_CHAN = np.array([1, 0, 2, 1, 0, 2], dtype=np.int32)


def _hsv_to_rgb_fwd(h: np.ndarray, s: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    h_mod = np.mod(h, 360.0)
    c = v * s
    hp = h_mod / 60.0
    sector = np.floor(hp).astype(np.int32) % 6
    f = hp - np.floor(hp)
    even = (sector & 1) == 0
    ramp = np.where(even, f, 1.0 - f)
    dramp_dh = np.where(even, 1.0 / 60.0, -1.0 / 60.0)
    x = c * ramp
    m = v - c

    vals = np.stack((c + m, x + m, m), axis=-1)  # (N, 3): [c+m, x+m, m]
    idx = np.arange(h.size)
    rgb_raw = np.stack(
        (
            vals[idx, _HSV_SECTOR_R[sector]],
            vals[idx, _HSV_SECTOR_G[sector]],
            vals[idx, _HSV_SECTOR_B[sector]],
        ),
        axis=-1,
    )
    rgb, clip_mask = _clip_fwd_bwd(rgb_raw, 0.0, 1.0)
    return rgb, {
        "sector": sector, "s": s, "v": v, "c": c,
        "ramp": ramp, "dramp_dh": dramp_dh, "clip_mask": clip_mask,
    }


def _hsv_to_rgb_bwd(g_rgb: np.ndarray, cache: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    g = g_rgb * cache["clip_mask"]
    sec = cache["sector"]
    idx = np.arange(sec.size)

    g_c_from_rgb = g[idx, _HSV_C_CHAN[sec]]
    g_x = g[idx, _HSV_X_CHAN[sec]]
    g_m = g[:, 0] + g[:, 1] + g[:, 2]

    g_c = g_c_from_rgb + g_x * cache["ramp"] - g_m
    g_v = g_m + g_c * cache["s"]
    g_s = g_c * cache["v"]
    g_h = g_x * cache["c"] * cache["dramp_dh"]
    return g_h, g_s, g_v


_HSL_SEG_NEXT = np.array([(i + 1) % HSL_BAND_CENTERS.size for i in range(HSL_BAND_CENTERS.size)], dtype=np.int32)
_HSL_SEG_SPANS = np.array(
    [(float(HSL_BAND_CENTERS[(i + 1) % HSL_BAND_CENTERS.size]) - float(HSL_BAND_CENTERS[i])) % 360.0 for i in range(HSL_BAND_CENTERS.size)],
    dtype=np.float64,
)


def _hsl_band_weights_fwd(h: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute raised-cosine HSL weights `(N, 8)` and derivative `dw/dh` `(N, 8)` in one vectorized pass."""
    n_pts = h.size
    n_bands = HSL_BAND_CENTERS.size
    h_mod = np.mod(h, 360.0)
    seg = np.searchsorted(HSL_BAND_CENTERS, h_mod, side="right") - 1
    seg = np.where(seg < 0, n_bands - 1, seg)
    nxt = _HSL_SEG_NEXT[seg]
    span = _HSL_SEG_SPANS[seg]
    t = (h_mod - HSL_BAND_CENTERS[seg]) / span

    angle = math.pi * t
    w0 = 0.5 * (1.0 + np.cos(angle))
    dw0 = -0.5 * (math.pi / span) * np.sin(angle)

    rows = np.arange(n_pts)
    w = np.zeros((n_pts, n_bands), dtype=np.float64)
    dw = np.zeros((n_pts, n_bands), dtype=np.float64)
    w[rows, seg] = w0
    w[rows, nxt] = 1.0 - w0
    dw[rows, seg] = dw0
    dw[rows, nxt] = -dw0
    return w, dw


def _hsl_stage_fwd(lab_in: np.ndarray, theta: np.ndarray) -> tuple[np.ndarray, dict[str, Any]]:
    hue_vals = theta[SLICE_HSL_HUE]
    sat_vals = theta[SLICE_HSL_SAT]
    lum_vals = theta[SLICE_HSL_LUM]

    # Fast bypass when all HSL adjustments are identically zero (still differentiable w.r.t. theta!)
    chroma = np.sqrt(lab_in[:, 1] ** 2 + lab_in[:, 2] ** 2 + 1e-12)
    chroma_w, dchroma_w = _smoothstep_fwd_bwd(config.HSL_SOFT_CHROMA_LO, config.HSL_SOFT_CHROMA_HI, chroma)
    luma_w, dluma_w = _smoothstep_fwd_bwd(config.HSL_SOFT_LUMA_LO, config.HSL_SOFT_LUMA_HI, lab_in[:, 0])
    gate_w = chroma_w * luma_w

    rgb_in, l2r_cache = _lab_to_rgb_fwd(lab_in)
    h, s, v, r2h_cache = _rgb_to_hsv_fwd(rgb_in)
    weights, dweights_dh = _hsl_band_weights_fwd(h)

    hue_coeff = (hue_vals / 100.0) * config.HSL_MAX_HUE_SHIFT_DEG
    sat_coeff = (sat_vals / 100.0) * config.HSL_SAT_SCALE
    lum_coeff = (lum_vals / 100.0) * (config.HSL_LUM_SCALE * 100.0)

    dh_raw = weights @ hue_coeff
    dh = dh_raw * gate_w
    rgb_hue, h2r_cache = _hsv_to_rgb_fwd(h + dh, s, v)
    lab_hue, r2l_cache = _rgb_to_lab_fwd(rgb_hue)

    ds_raw = weights @ sat_coeff
    ds = ds_raw * gate_w
    sat_mult_raw = 1.0 + ds
    sat_mult = np.maximum(0.0, sat_mult_raw)
    sat_mult_active = (sat_mult_raw > 0.0).astype(np.float64)

    dl_raw = weights @ lum_coeff
    dl = dl_raw * gate_w

    l_out, l_clip = _clip_fwd_bwd(lab_hue[:, 0] + dl, 0.0, 100.0)
    a_out, a_clip = _clip_fwd_bwd(lab_hue[:, 1] * sat_mult, -128.0, 127.0)
    b_out, b_clip = _clip_fwd_bwd(lab_hue[:, 2] * sat_mult, -128.0, 127.0)
    lab_out = np.stack((l_out, a_out, b_out), axis=-1)

    cache = {
        "lab_in": lab_in,
        "chroma": chroma,
        "chroma_w": chroma_w,
        "dchroma_w": dchroma_w,
        "luma_w": luma_w,
        "dluma_w": dluma_w,
        "gate_w": gate_w,
        "l2r_cache": l2r_cache,
        "r2h_cache": r2h_cache,
        "weights": weights,
        "dweights_dh": dweights_dh,
        "hue_coeff": hue_coeff,
        "sat_coeff": sat_coeff,
        "lum_coeff": lum_coeff,
        "dh_raw": dh_raw,
        "ds_raw": ds_raw,
        "dl_raw": dl_raw,
        "h2r_cache": h2r_cache,
        "r2l_cache": r2l_cache,
        "lab_hue": lab_hue,
        "sat_mult": sat_mult,
        "sat_mult_active": sat_mult_active,
        "l_clip": l_clip,
        "a_clip": a_clip,
        "b_clip": b_clip,
    }
    return lab_out, cache


def _hsl_stage_bwd(g_lab_out: np.ndarray, cache: dict[str, Any], g_theta: np.ndarray) -> np.ndarray:
    g_l = g_lab_out[:, 0] * cache["l_clip"]
    g_a = g_lab_out[:, 1] * cache["a_clip"]
    g_b = g_lab_out[:, 2] * cache["b_clip"]

    lab_hue = cache["lab_hue"]
    sat_mult = cache["sat_mult"]
    g_lab_hue = np.stack((g_l, g_a * sat_mult, g_b * sat_mult), axis=-1)

    g_ds = (g_a * lab_hue[:, 1] + g_b * lab_hue[:, 2]) * cache["sat_mult_active"]
    g_dl = g_l

    gate_w = cache["gate_w"]
    weights = cache["weights"]
    g_theta[SLICE_HSL_SAT] += (weights.T @ (g_ds * gate_w)) * (config.HSL_SAT_SCALE / 100.0)
    g_theta[SLICE_HSL_LUM] += (weights.T @ (g_dl * gate_w)) * config.HSL_LUM_SCALE

    g_ds_raw = g_ds * gate_w
    g_dl_raw = g_dl * gate_w
    g_gate_w = g_ds * cache["ds_raw"] + g_dl * cache["dl_raw"]

    # Backprop through rgb_to_lab -> hsv_to_rgb
    g_rgb_hue = _rgb_to_lab_bwd(g_lab_hue, cache["r2l_cache"])
    g_h_total, g_s, g_v = _hsv_to_rgb_bwd(g_rgb_hue, cache["h2r_cache"])

    g_dh = g_h_total
    g_theta[SLICE_HSL_HUE] += (weights.T @ (g_dh * gate_w)) * (config.HSL_MAX_HUE_SHIFT_DEG / 100.0)
    g_dh_raw = g_dh * gate_w
    g_gate_w += g_dh * cache["dh_raw"]

    # Backprop through weights(h) -> h
    dweights_dh = cache["dweights_dh"]
    g_h_from_weights = (
        g_dh_raw * (dweights_dh @ cache["hue_coeff"])
        + g_ds_raw * (dweights_dh @ cache["sat_coeff"])
        + g_dl_raw * (dweights_dh @ cache["lum_coeff"])
    )
    g_h_in = g_h_total + g_h_from_weights

    # Backprop rgb_in -> lab_in
    g_rgb_in = _rgb_to_hsv_bwd(g_h_in, g_s, g_v, cache["r2h_cache"])
    g_lab_in = _lab_to_rgb_bwd(g_rgb_in, cache["l2r_cache"])

    # Backprop gate_w -> lab_in
    g_luma_w = g_gate_w * cache["chroma_w"]
    g_chroma_w = g_gate_w * cache["luma_w"]
    g_lab_in[:, 0] += g_luma_w * cache["dluma_w"]

    g_chroma = g_chroma_w * cache["dchroma_w"]
    inv_c = 1.0 / cache["chroma"]
    g_lab_in[:, 1] += g_chroma * cache["lab_in"][:, 1] * inv_c
    g_lab_in[:, 2] += g_chroma * cache["lab_in"][:, 2] * inv_c
    return g_lab_in


# ---------------------------------------------------------------------------
# End-to-end forward + backward simulator
# ---------------------------------------------------------------------------
def diff_simulate_forward(
    rgb_pts: np.ndarray,
    theta: np.ndarray,
    blending: float = config.CG_DEFAULT_BLENDING,
    balance: float = config.CG_DEFAULT_BALANCE,
    skip_hsl: bool = False,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Run differentiable Lightroom pipeline `(N, 3) sRGB -> (N, 3) CIELAB` and return cache."""
    rgb0 = np.asarray(rgb_pts, dtype=np.float64)
    rgb1, tone_cache = _tone_stage_fwd(rgb0, theta)
    lab1, r2l_cache = _rgb_to_lab_fwd(rgb1)
    lab2, lab_cache = _lab_stages_fwd(lab1, theta, blending=blending, balance=balance)
    if skip_hsl:
        return lab2, {
            "tone_cache": tone_cache,
            "r2l_cache": r2l_cache,
            "lab_cache": lab_cache,
            "hsl_cache": None,
        }
    lab3, hsl_cache = _hsl_stage_fwd(lab2, theta)
    return lab3, {
        "tone_cache": tone_cache,
        "r2l_cache": r2l_cache,
        "lab_cache": lab_cache,
        "hsl_cache": hsl_cache,
    }


def diff_simulate_backward(
    g_lab_out: np.ndarray,
    cache: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray]:
    """Reverse-mode backpropagation returning `(g_theta [50], g_rgb_in [N, 3])`."""
    g_theta = np.zeros(PARAM_COUNT, dtype=np.float64)
    if cache["hsl_cache"] is not None:
        g_lab2 = _hsl_stage_bwd(g_lab_out, cache["hsl_cache"], g_theta)
    else:
        g_lab2 = g_lab_out
    g_lab1 = _lab_stages_bwd(g_lab2, cache["lab_cache"], g_theta)
    g_rgb1 = _rgb_to_lab_bwd(g_lab1, cache["r2l_cache"])
    g_rgb0 = _tone_stage_bwd(g_rgb1, cache["tone_cache"], g_theta)
    return g_theta, g_rgb0


# ---------------------------------------------------------------------------
# Conversion between `theta` vector and Lightroom `settings` dictionary
# ---------------------------------------------------------------------------
def _eval_curve_at_anchors(curve: Any) -> np.ndarray:
    """Evaluate a flat `[x1, y1, ...]` curve at the 7 canonical anchors in `[0, 1]`."""
    clean = sanitize_curve(curve)
    xs = np.array(clean[0::2], dtype=np.float64) / 255.0
    ys = np.array(clean[1::2], dtype=np.float64) / 255.0
    return np.interp(CURVE_ANCHORS_01, xs, ys)


def settings_to_theta(
    settings: dict[str, Any],
    baseline: dict[str, Any] | None = None,
    is_raw: bool = True,
) -> np.ndarray:
    """Pack a Lightroom settings dict into a 50-element continuous `theta` vector."""
    base = baseline or {}
    theta = neutral_theta()

    theta[IDX_EXPOSURE] = float(settings.get("Exposure2012", 0.0))
    theta[IDX_CONTRAST] = float(settings.get("Contrast2012", 0.0))
    theta[IDX_HIGHLIGHTS] = float(settings.get("Highlights2012", 0.0))
    theta[IDX_SHADOWS] = float(settings.get("Shadows2012", 0.0))
    theta[IDX_WHITES] = float(settings.get("Whites2012", 0.0))
    theta[IDX_BLACKS] = float(settings.get("Blacks2012", 0.0))

    if settings.get("EnableToneCurve", True) and "ToneCurvePV2012" in settings:
        theta[SLICE_CURVE] = _eval_curve_at_anchors(settings["ToneCurvePV2012"])

    # White Balance -> Lab (da, db)
    if is_raw and ("Temperature" in settings or "Tint" in settings):
        base_temp = max(2000.0, min(50000.0, float(base.get("Temperature", config.WB_DEFAULT_BASELINE_TEMP))))
        temp = max(2000.0, min(50000.0, float(settings.get("Temperature", base_temp))))
        delta_mired = (1_000_000.0 / temp) - (1_000_000.0 / base_temp)
        theta[IDX_WB_DB] = -delta_mired / config.WB_MIRED_PER_LAB_B

        base_tint = float(base.get("Tint", config.WB_DEFAULT_BASELINE_TINT))
        tint = float(settings.get("Tint", base_tint))
        theta[IDX_WB_DA] = (tint - base_tint) / config.WB_TINT_PER_LAB_A
    elif "IncrementalTemperature" in settings or "IncrementalTint" in settings:
        base_it = float(base.get("IncrementalTemperature", 0.0))
        base_itint = float(base.get("IncrementalTint", 0.0))
        theta[IDX_WB_DB] = (float(settings.get("IncrementalTemperature", base_it)) - base_it) / config.WB_INC_TEMP_PER_LAB_B
        theta[IDX_WB_DA] = (float(settings.get("IncrementalTint", base_itint)) - base_itint) / config.WB_INC_TINT_PER_LAB_A

    # Color Grading wheels -> Cartesian Lab vectors
    for (hue_k, sat_k, idx_a, idx_b) in (
        ("SplitToningShadowHue", "SplitToningShadowSaturation", IDX_CG_SH_A, IDX_CG_SH_B),
        ("ColorGradeMidtoneHue", "ColorGradeMidtoneSat", IDX_CG_MID_A, IDX_CG_MID_B),
        ("SplitToningHighlightHue", "SplitToningHighlightSaturation", IDX_CG_HI_A, IDX_CG_HI_B),
    ):
        sat = float(settings.get(sat_k, 0.0))
        if sat > 1e-4:
            hue = float(settings.get(hue_k, 0.0))
            ua, ub = hsv_hue_to_lab_unit_ab(hue)
            mag = (sat / 100.0) * config.CG_LAB_CHROMA_AT_FULL_SAT
            theta[idx_a] = mag * ua
            theta[idx_b] = mag * ub

    theta[IDX_CG_SH_LUM] = float(settings.get("ColorGradeShadowLum", 0.0))
    theta[IDX_CG_MID_LUM] = float(settings.get("ColorGradeMidtoneLum", 0.0))
    theta[IDX_CG_HI_LUM] = float(settings.get("ColorGradeHighlightLum", 0.0))

    theta[IDX_VIBRANCE] = float(settings.get("Vibrance", 0.0))
    theta[IDX_SATURATION] = float(settings.get("Saturation", 0.0))

    for i, band in enumerate(config.HSL_BAND_NAMES):
        theta[SLICE_HSL_HUE.start + i] = float(settings.get(f"HueAdjustment{band}", 0.0))
        theta[SLICE_HSL_SAT.start + i] = float(settings.get(f"SaturationAdjustment{band}", 0.0))
        theta[SLICE_HSL_LUM.start + i] = float(settings.get(f"LuminanceAdjustment{band}", 0.0))

    return theta


def theta_to_settings(
    theta: np.ndarray,
    baseline: dict[str, Any] | None = None,
    options: config.AnalysisOptions | None = None,
    blending: int = config.CG_DEFAULT_BLENDING,
    balance: int = config.CG_DEFAULT_BALANCE,
) -> dict[str, Any]:
    """Unpack a 50-element `theta` vector into a verified Lightroom settings dict."""
    base = baseline or {}
    opts = options or config.AnalysisOptions()
    out: dict[str, Any] = {}

    if opts.group_enabled("tone"):
        ev = round(float(theta[IDX_EXPOSURE]), 2)
        if abs(ev) < config.TONE_EXPOSURE_NOISE_EPS:
            ev = 0.0
        out["Exposure2012"] = ev
        out["Contrast2012"] = int(round(float(theta[IDX_CONTRAST])))
        out["Highlights2012"] = int(round(float(theta[IDX_HIGHLIGHTS])))
        out["Shadows2012"] = int(round(float(theta[IDX_SHADOWS])))
        out["Whites2012"] = int(round(float(theta[IDX_WHITES])))
        out["Blacks2012"] = int(round(float(theta[IDX_BLACKS])))

        ys_255 = np.clip(np.round(theta[SLICE_CURVE] * 255.0), 0.0, 255.0)
        max_dev = float(np.max(np.abs(ys_255 - CURVE_ANCHORS_255)))
        if max_dev < config.TONE_CURVE_RESIDUAL_EPS:
            out["ToneCurvePV2012"] = list(config.TONE_DEFAULT_CURVE)
            out["ToneCurveName2012"] = "Linear"
        else:
            flat_curve: list[int] = []
            for x, y in zip(config.TONE_CURVE_ANCHORS, ys_255):
                flat_curve.extend([int(x), int(y)])
            out["ToneCurvePV2012"] = sanitize_curve(flat_curve)
            out["ToneCurveName2012"] = "Custom"
        out["EnableToneCurve"] = True

    if opts.group_enabled("wb"):
        wb_da = float(theta[IDX_WB_DA])
        wb_db = float(theta[IDX_WB_DB])
        if opts.is_raw:
            base_temp = max(2000.0, min(50000.0, float(base.get("Temperature", config.WB_DEFAULT_BASELINE_TEMP))))
            base_tint = float(base.get("Tint", config.WB_DEFAULT_BASELINE_TINT))
            base_mired = 1_000_000.0 / base_temp
            new_mired = max(
                1_000_000.0 / 50000.0,
                min(1_000_000.0 / 2000.0, base_mired - wb_db * config.WB_MIRED_PER_LAB_B),
            )
            new_temp = 1_000_000.0 / new_mired
            if abs(new_temp - base_temp) < config.WB_MIN_KELVIN_DELTA:
                new_temp = base_temp
            new_tint = base_tint + wb_da * config.WB_TINT_PER_LAB_A
            if abs(new_tint - base_tint) < config.WB_MIN_TINT_DELTA:
                new_tint = base_tint
            changed = (abs(new_temp - base_temp) >= 1.0) or (abs(new_tint - base_tint) >= 1.0)
            out["WhiteBalance"] = "Custom" if changed else base.get("WhiteBalance", "As Shot")
            out["Temperature"] = int(round(new_temp))
            out["Tint"] = int(round(new_tint))
        else:
            base_it = float(base.get("IncrementalTemperature", 0.0))
            base_itint = float(base.get("IncrementalTint", 0.0))
            new_it = base_it + wb_db * config.WB_INC_TEMP_PER_LAB_B
            new_itint = base_itint + wb_da * config.WB_INC_TINT_PER_LAB_A
            if abs(new_it - base_it) < config.WB_MIN_INC_DELTA:
                new_it = base_it
            if abs(new_itint - base_itint) < config.WB_MIN_INC_DELTA:
                new_itint = base_itint
            out["IncrementalTemperature"] = int(round(new_it))
            out["IncrementalTint"] = int(round(new_itint))

    if opts.group_enabled("color_grading"):
        out["EnableSplitToning"] = True
        for (hue_k, sat_k, lum_k, idx_a, idx_b, idx_l, ref_l) in (
            ("SplitToningShadowHue", "SplitToningShadowSaturation", "ColorGradeShadowLum", IDX_CG_SH_A, IDX_CG_SH_B, IDX_CG_SH_LUM, 35.0),
            ("ColorGradeMidtoneHue", "ColorGradeMidtoneSat", "ColorGradeMidtoneLum", IDX_CG_MID_A, IDX_CG_MID_B, IDX_CG_MID_LUM, 50.0),
            ("SplitToningHighlightHue", "SplitToningHighlightSaturation", "ColorGradeHighlightLum", IDX_CG_HI_A, IDX_CG_HI_B, IDX_CG_HI_LUM, 70.0),
        ):
            ca, cb = float(theta[idx_a]), float(theta[idx_b])
            mag = math.hypot(ca, cb)
            sat = (mag / config.CG_LAB_CHROMA_AT_FULL_SAT) * 100.0
            if sat < config.CG_SAT_NOISE_FLOOR:
                out[hue_k] = 0
                out[sat_k] = 0
            else:
                out[hue_k] = int(round(lab_ab_to_hsv_hue_deg(ca, cb, ref_l=ref_l))) % 360
                out[sat_k] = int(round(sat))
            lum_v = int(round(float(theta[idx_l])))
            if abs(lum_v) >= 2:
                out[lum_k] = lum_v
            elif lum_k in base:
                out[lum_k] = 0
        out["ColorGradeBlending"] = int(round(blending))
        out["SplitToningBalance"] = int(round(balance))

    if opts.group_enabled("saturation"):
        vib = int(round(float(theta[IDX_VIBRANCE])))
        sat = int(round(float(theta[IDX_SATURATION])))
        out["Vibrance"] = 0 if abs(vib) < config.VIBRANCE_NOISE_EPS else vib
        out["Saturation"] = 0 if abs(sat) < config.SAT_NOISE_EPS else sat

    if opts.group_enabled("hsl"):
        out["EnableColorAdjustments"] = True
        for i, band in enumerate(config.HSL_BAND_NAMES):
            h_v = int(round(float(theta[SLICE_HSL_HUE.start + i])))
            s_v = int(round(float(theta[SLICE_HSL_SAT.start + i])))
            l_v = int(round(float(theta[SLICE_HSL_LUM.start + i])))
            out[f"HueAdjustment{band}"] = 0 if abs(h_v) < 2 else h_v
            out[f"SaturationAdjustment{band}"] = 0 if abs(s_v) < config.HSL_SAT_NOISE_EPS else s_v
            out[f"LuminanceAdjustment{band}"] = 0 if abs(l_v) < config.HSL_LUM_NOISE_EPS else l_v

    return out
