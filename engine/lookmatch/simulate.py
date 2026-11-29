"""Consistent Lightroom-style slider renderer for preview, comparison, and synthetic testing."""

from __future__ import annotations

from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from lookmatch import config
from lookmatch.estimators.color_grading import compute_zone_weights
from lookmatch.estimators.effects import _gaussian_blur_2d
from lookmatch.estimators.hsl import compute_hsl_band_weights
from lookmatch.estimators.tone import apply_contrast_scurve
from lookmatch.io import (
    hsv_deg_to_rgb,
    hsv_hue_to_lab_unit_ab,
    lab_to_rgb,
    linear_to_srgb,
    rgb_to_hsv_deg,
    rgb_to_lab,
    srgb_to_linear,
)
from lookmatch.params import XMP_KEY_ALIASES, sanitize_curve


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def _pchip_eval(xs: np.ndarray, ys: np.ndarray, x_eval: np.ndarray) -> np.ndarray:
    """Evaluate Fritsch-Carlson monotonic cubic Hermite spline (PCHIP) in pure NumPy."""
    n = xs.size
    if n < 2:
        return np.full_like(x_eval, ys[0] if n == 1 else 0.0, dtype=np.float64)
    if n == 2:
        t = (x_eval - xs[0]) / max(1e-12, float(xs[1] - xs[0]))
        return ys[0] + t * (ys[1] - ys[0])

    hk = np.diff(xs)
    mk = np.diff(ys) / np.maximum(hk, 1e-12)
    d = np.zeros(n, dtype=np.float64)

    # Interior slopes: weighted harmonic mean (exact Fritsch-Carlson / SciPy PCHIP)
    for k in range(1, n - 1):
        if mk[k - 1] * mk[k] > 0.0:
            w1 = 2.0 * hk[k] + hk[k - 1]
            w2 = hk[k] + 2.0 * hk[k - 1]
            d[k] = (w1 + w2) / (w1 / mk[k - 1] + w2 / mk[k])
        else:
            d[k] = 0.0

    # Endpoint slopes (exact SciPy PCHIP 3-point one-sided rule)
    def _edge_slope(h0: float, h1: float, m0: float, m1: float) -> float:
        slope = ((2.0 * h0 + h1) * m0 - h0 * m1) / max(1e-12, h0 + h1)
        if np.sign(slope) != np.sign(m0):
            return 0.0
        if np.sign(m0) != np.sign(m1) and abs(slope) > abs(3.0 * m0):
            return 3.0 * m0
        return float(slope)

    d[0] = _edge_slope(float(hk[0]), float(hk[1]), float(mk[0]), float(mk[1]))
    d[-1] = _edge_slope(float(hk[-1]), float(hk[-2]), float(mk[-1]), float(mk[-2]))

    seg = np.clip(np.searchsorted(xs, x_eval, side="right") - 1, 0, n - 2)
    h = hk[seg]
    t = (x_eval - xs[seg]) / np.maximum(h, 1e-12)
    t2 = t * t
    t3 = t2 * t
    h00 = 2.0 * t3 - 3.0 * t2 + 1.0
    h10 = t3 - 2.0 * t2 + t
    h01 = -2.0 * t3 + 3.0 * t2
    h11 = t3 - t2
    return h00 * ys[seg] + h10 * h * d[seg] + h01 * ys[seg + 1] + h11 * h * d[seg + 1]


def _apply_tone_curve_lut(rgb: np.ndarray, curve: list[int]) -> np.ndarray:
    """Apply monotonic PCHIP tone curve `[x1, y1, ...]` (0..255) to float32 sRGB."""
    clean = sanitize_curve(curve)
    if clean == list(config.TONE_DEFAULT_CURVE):
        return rgb

    xs = np.array(clean[0::2], dtype=np.float64) / 255.0
    ys = np.array(clean[1::2], dtype=np.float64) / 255.0
    if xs[0] > 0.0:
        xs = np.concatenate(([0.0], xs))
        ys = np.concatenate(([ys[0]], ys))
    if xs[-1] < 1.0:
        xs = np.concatenate((xs, [1.0]))
        ys = np.concatenate((ys, [ys[-1]]))

    lut_x = np.linspace(0.0, 1.0, 1024, dtype=np.float64)
    lut_y = np.clip(_pchip_eval(xs, ys, lut_x), 0.0, 1.0).astype(np.float32)

    idx = np.clip(rgb * 1023.0, 0.0, 1023.0)
    lo = np.floor(idx).astype(np.int32)
    hi = np.minimum(lo + 1, 1023)
    frac = (idx - lo).astype(np.float32)
    return (lut_y[lo] * (1.0 - frac) + lut_y[hi] * frac).astype(np.float32)


def _apply_tonal_regions(
    rgb: np.ndarray,
    highlights: float,
    shadows: float,
    whites: float,
    blacks: float,
) -> np.ndarray:
    """Apply Highlights/Shadows/Whites/Blacks using multiplicative luminance scaling.

    Scaling RGB proportionally by `new_luma / luma` preserves color saturation
    and true blacks instead of pasting milky gray fog over dark shadows.
    """
    if not any(abs(v) > 1e-4 for v in (highlights, shadows, whites, blacks)):
        return rgb

    luma = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    new_luma = luma.astype(np.float32, copy=True)

    if abs(shadows) > 1e-4:
        # Multiplicative gamma-like shadow recovery anchored at black (0 stays 0)
        w = (1.0 - _smoothstep(0.08, 0.55, luma)) * _smoothstep(0.0, 0.14, luma)
        gain = 1.0 + w * (shadows / 100.0) * 0.75
        new_luma *= np.maximum(0.25, gain)
    if abs(highlights) > 1e-4:
        w = _smoothstep(0.45, 0.92, luma)
        new_luma += w * (highlights / 100.0) * config.TONE_HIGHLIGHTS_SCALE * (1.0 - luma * 0.35)
    if abs(blacks) > 1e-4:
        w = 1.0 - _smoothstep(0.0, 0.28, luma)
        new_luma += w * (blacks / 100.0) * config.TONE_BLACKS_SCALE
    if abs(whites) > 1e-4:
        w = _smoothstep(0.72, 1.0, luma)
        new_luma += w * (whites / 100.0) * config.TONE_WHITES_SCALE

    new_luma = np.clip(new_luma, 0.0, 1.0)
    ratio = np.where(luma > 1e-4, new_luma / np.maximum(luma, 1e-4), 1.0)
    # Softly cap extreme gain on near-black pixels to avoid amplifying 8-bit JPEG shadow noise
    ratio = np.clip(ratio, 0.2, 2.2)
    return np.clip(rgb * ratio[..., None], 0.0, 1.0).astype(np.float32)


def apply_tone_stage(rgb: np.ndarray, settings: dict[str, Any]) -> np.ndarray:
    """Stage 1: Exposure (linear gain), Contrast (monotonic S-curve), tonal sliders, ToneCurve."""
    out = np.clip(rgb.astype(np.float32, copy=False), 0.0, 1.0)

    ev = float(settings.get("Exposure2012", 0.0))
    if abs(ev) > 1e-4:
        lin = srgb_to_linear(out)
        lin = np.clip(lin * (2.0 ** ev), 0.0, 1.0)
        out = linear_to_srgb(lin)

    contrast = float(settings.get("Contrast2012", 0.0))
    if abs(contrast) > 1e-4:
        out = apply_contrast_scurve(out, contrast)

    out = _apply_tonal_regions(
        out,
        highlights=float(settings.get("Highlights2012", 0.0)),
        shadows=float(settings.get("Shadows2012", 0.0)),
        whites=float(settings.get("Whites2012", 0.0)),
        blacks=float(settings.get("Blacks2012", 0.0)),
    )

    if settings.get("EnableToneCurve", True):
        if "ToneCurvePV2012" in settings:
            out = _apply_tone_curve_lut(out, settings["ToneCurvePV2012"])
        rgb_curve_keys = (
            (0, "ToneCurvePV2012Red"),
            (1, "ToneCurvePV2012Green"),
            (2, "ToneCurvePV2012Blue"),
        )
        if any(ck in settings for _, ck in rgb_curve_keys):
            out = out.copy()
            for ch_idx, ck in rgb_curve_keys:
                if ck in settings:
                    out[..., ch_idx] = _apply_tone_curve_lut(out[..., ch_idx], settings[ck])

    return np.clip(out, 0.0, 1.0).astype(np.float32)


def apply_presence_stage(rgb: np.ndarray, settings: dict[str, Any]) -> np.ndarray:
    """Stage 1b (v2+): Presence (`Dehaze`, `Clarity2012`, `Texture`) in pure NumPy."""
    clarity = float(settings.get("Clarity2012", 0.0))
    texture = float(settings.get("Texture", 0.0))
    dehaze = float(settings.get("Dehaze", 0.0))
    if abs(clarity) < 1e-4 and abs(texture) < 1e-4 and abs(dehaze) < 1e-4:
        return rgb

    out = np.clip(rgb.astype(np.float32, copy=True), 0.0, 1.0)
    h, w = out.shape[:2]
    long_edge = float(max(h, w))

    # 1. Dehaze: atmospheric veil removal / subtle local contrast + chroma recovery
    if abs(dehaze) > 1e-4:
        d = dehaze / 100.0
        luma = 0.2126 * out[..., 0] + 0.7152 * out[..., 1] + 0.0722 * out[..., 2]
        if d > 0.0:
            # Remove dark-channel atmospheric veil gently and deepen contrast
            veil = float(np.percentile(np.min(out, axis=-1), 5.0))
            t_strength = min(0.45, d * 0.42)
            transmission = np.clip(1.0 - t_strength * (1.0 - luma * 0.65), 0.55, 1.0)
            out = np.clip((out - veil * t_strength * 0.65) / transmission[..., None], 0.0, 1.0)
            # Mild clarity/saturation boost associated with positive Dehaze
            mean_rgb = luma[..., None]
            out = np.clip(mean_rgb + (out - mean_rgb) * (1.0 + d * 0.14), 0.0, 1.0)
        else:
            # Negative Dehaze adds airy atmospheric haze lift
            veil_add = (-d) * 0.14 * (1.0 - 0.5 * luma)
            out = np.clip(out * (1.0 + d * 0.12) + veil_add[..., None], 0.0, 1.0)

    # 2. Clarity2012: mid-frequency local contrast weighted strongly in midtones
    if abs(clarity) > 1e-4:
        luma = (0.2126 * out[..., 0] + 0.7152 * out[..., 1] + 0.0722 * out[..., 2]).astype(np.float32)
        sigma_c = float(np.clip(long_edge * 0.015, 3.0, 10.0))
        blurred = _gaussian_blur_2d(luma, sigma=sigma_c)
        detail = luma - blurred
        midtone_w = np.clip(4.0 * luma * (1.0 - luma), 0.15, 1.0)
        # Positive boosts mid-frequency edge contrast; negative produces dreamy diffusion glow
        gain = (clarity / 100.0) * 0.85
        new_luma = np.clip(luma + detail * gain * midtone_w, 0.0, 1.0)
        delta_l = (new_luma - luma)[..., None]
        if clarity < 0.0:
            # Negative clarity also adds subtle halation/bloom on bright areas
            bloom_w = _smoothstep(0.55, 0.95, blurred)
            bloom = (-clarity / 100.0) * 0.045 * bloom_w * (blurred - luma + 0.35)
            delta_l = delta_l + np.clip(bloom, 0.0, 0.06)[..., None]
        out = np.clip(out + delta_l, 0.0, 1.0)

    # 3. Texture: fine-frequency micro-detail softening / crispening
    if abs(texture) > 1e-4:
        luma = (0.2126 * out[..., 0] + 0.7152 * out[..., 1] + 0.0722 * out[..., 2]).astype(np.float32)
        fine_blur = _gaussian_blur_2d(luma, sigma=1.35)
        fine_detail = luma - fine_blur
        gain_t = (texture / 100.0) * 0.55
        out = np.clip(out + (fine_detail * gain_t)[..., None], 0.0, 1.0)

    return out.astype(np.float32)


def apply_calibration_stage(rgb: np.ndarray, settings: dict[str, Any]) -> np.ndarray:
    """Stage 5b (v2+): Camera Calibration primaries (`Red/Green/Blue Hue/Sat` + `ShadowTint`).

    Uses a row-normalized linear-RGB primary mixing matrix so pure neutral grays
    (R=G=B) remain strictly neutral while primary chromaticities shift smoothly
    (matching Lightroom Classic Calibration behavior).
    """
    if not settings.get("EnableCalibration", True):
        return rgb

    sh_tint = float(settings.get("ShadowTint", 0.0))
    r_h = float(settings.get("RedHue", 0.0))
    r_s = float(settings.get("RedSaturation", 0.0))
    g_h = float(settings.get("GreenHue", 0.0))
    g_s = float(settings.get("GreenSaturation", 0.0))
    b_h = float(settings.get("BlueHue", 0.0))
    b_s = float(settings.get("BlueSaturation", 0.0))

    if not any(abs(v) > 1e-4 for v in (sh_tint, r_h, r_s, g_h, g_s, b_h, b_s)):
        return rgb

    lin = srgb_to_linear(rgb)

    # Build 3x3 primary matrix M applied as `lin @ M.T`
    # Column 0 = output color for pure Red (1,0,0), Col 1 = pure Green, Col 2 = pure Blue.
    # Each row sums to 1.0 so (1,1,1) maps to (1,1,1) (gray invariance).
    m = np.eye(3, dtype=np.float32)

    # Primary hue shifts (small cross-channel coupling)
    # RedHue > 0 -> Red shifts toward Orange/Yellow (+G); < 0 -> Magenta (+B)
    rh = (r_h / 100.0) * 0.20
    if rh >= 0.0:
        m[1, 0] += rh
        m[0, 0] -= rh * 0.5
        m[2, 0] -= rh * 0.5
    else:
        m[2, 0] += -rh
        m[0, 0] += rh * 0.5
        m[1, 0] += rh * 0.5

    # GreenHue > 0 -> Green shifts toward Aqua/Cyan (+B); < 0 -> Yellow (+R)
    gh = (g_h / 100.0) * 0.22
    if gh >= 0.0:
        m[2, 1] += gh
        m[1, 1] -= gh * 0.5
        m[0, 1] -= gh * 0.5
    else:
        m[0, 1] += -gh
        m[1, 1] += gh * 0.5
        m[2, 1] += gh * 0.5

    # BlueHue < 0 -> Blue shifts toward Cyan/Teal (+G, classic Korean/cinematic look); > 0 -> Purple (+R)
    bh = (b_h / 100.0) * 0.24
    if bh < 0.0:
        m[1, 2] += -bh
        m[2, 2] += bh * 0.45
        m[0, 2] += bh * 0.55
    else:
        m[0, 2] += bh
        m[2, 2] -= bh * 0.45
        m[1, 2] -= bh * 0.55

    # Primary saturation adjustments: scale each primary's departure from neutral gray
    for col_idx, sat_val in ((0, r_s), (1, g_s), (2, b_s)):
        if abs(sat_val) > 1e-4:
            k = (sat_val / 100.0) * 0.32
            col = m[:, col_idx].copy()
            mean_c = float(np.mean(col))
            m[:, col_idx] = mean_c + (col - mean_c) * (1.0 + k)

    # Enforce strict row-sum = 1.0 (white/gray balance preservation)
    row_sums = np.sum(m, axis=1, keepdims=True)
    m = m / np.where(np.abs(row_sums) > 1e-6, row_sums, 1.0)

    cal_lin = np.clip(lin @ m.T, 0.0, 1.0)
    out = linear_to_srgb(cal_lin)

    # ShadowTint: Green (-100) to Magenta (+100) subtle shift in dark shadows
    if abs(sh_tint) > 1e-4:
        lab = rgb_to_lab(out)
        w_sh = 1.0 - _smoothstep(6.0, 42.0, lab[..., 0])
        taper = np.clip(lab[..., 0] / 4.0, 0.0, 1.0)
        lab[..., 1] = np.clip(lab[..., 1] + (sh_tint / 100.0) * 14.0 * w_sh * taper, -128.0, 127.0)
        out = lab_to_rgb(lab)

    return np.clip(out, 0.0, 1.0).astype(np.float32)


def apply_wb_stage(
    rgb: np.ndarray,
    settings: dict[str, Any],
    baseline: dict[str, Any] | None = None,
) -> np.ndarray:
    """Stage 2: White Balance shift in CIELAB a*/b* with endpoint highlight/black guard."""
    base = baseline or {}
    delta_a = 0.0
    delta_b = 0.0

    if "Temperature" in settings or "Tint" in settings:
        base_temp = max(2000.0, min(50000.0, float(base.get("Temperature", config.WB_DEFAULT_BASELINE_TEMP))))
        temp = max(2000.0, min(50000.0, float(settings.get("Temperature", base_temp))))
        delta_mired = (1_000_000.0 / temp) - (1_000_000.0 / base_temp)
        delta_b = -delta_mired / config.WB_MIRED_PER_LAB_B

        base_tint = float(base.get("Tint", config.WB_DEFAULT_BASELINE_TINT))
        tint = float(settings.get("Tint", base_tint))
        delta_a = (tint - base_tint) / config.WB_TINT_PER_LAB_A
    elif "IncrementalTemperature" in settings or "IncrementalTint" in settings:
        base_inc_t = float(base.get("IncrementalTemperature", 0.0))
        base_inc_tint = float(base.get("IncrementalTint", 0.0))
        delta_b = (float(settings.get("IncrementalTemperature", base_inc_t)) - base_inc_t) / config.WB_INC_TEMP_PER_LAB_B
        delta_a = (float(settings.get("IncrementalTint", base_inc_tint)) - base_inc_tint) / config.WB_INC_TINT_PER_LAB_A

    if abs(delta_a) < 1e-4 and abs(delta_b) < 1e-4:
        return rgb

    lab = rgb_to_lab(rgb)
    l_chan = lab[..., 0]
    taper = np.clip(l_chan / 10.0, 0.0, 1.0) * np.clip((100.0 - l_chan) / 10.0, 0.0, 1.0)
    lab[..., 1] = np.clip(lab[..., 1] + delta_a * taper, -128.0, 127.0)
    lab[..., 2] = np.clip(lab[..., 2] + delta_b * taper, -128.0, 127.0)
    return lab_to_rgb(lab)


def apply_color_grading_stage(rgb: np.ndarray, settings: dict[str, Any]) -> np.ndarray:
    """Stage 3: Per-zone Color Grading (Shadow/Midtone/Highlight/Global) in CIELAB."""
    if not settings.get("EnableSplitToning", True):
        return rgb

    sh_h = float(settings.get("SplitToningShadowHue", 0.0))
    sh_s = float(settings.get("SplitToningShadowSaturation", 0.0))
    sh_l = float(settings.get("ColorGradeShadowLum", 0.0))

    mid_h = float(settings.get("ColorGradeMidtoneHue", 0.0))
    mid_s = float(settings.get("ColorGradeMidtoneSat", 0.0))
    mid_l = float(settings.get("ColorGradeMidtoneLum", 0.0))

    hi_h = float(settings.get("SplitToningHighlightHue", 0.0))
    hi_s = float(settings.get("SplitToningHighlightSaturation", 0.0))
    hi_l = float(settings.get("ColorGradeHighlightLum", 0.0))

    gl_h = float(settings.get("ColorGradeGlobalHue", 0.0))
    gl_s = float(settings.get("ColorGradeGlobalSat", 0.0))
    gl_l = float(settings.get("ColorGradeGlobalLum", 0.0))

    if not any(abs(v) > 1e-4 for v in (sh_s, sh_l, mid_s, mid_l, hi_s, hi_l, gl_s, gl_l)):
        return rgb

    blending = float(settings.get("ColorGradeBlending", config.CG_DEFAULT_BLENDING))
    balance = float(settings.get("SplitToningBalance", config.CG_DEFAULT_BALANCE))

    lab = rgb_to_lab(rgb)
    w_s, w_m, w_h = compute_zone_weights(lab[..., 0], blending=blending, balance=balance)
    taper = np.clip(lab[..., 0] / 4.0, 0.0, 1.0) * np.clip((100.0 - lab[..., 0]) / 4.0, 0.0, 1.0)

    da = np.zeros_like(lab[..., 1], dtype=np.float32)
    db = np.zeros_like(lab[..., 2], dtype=np.float32)
    dl = np.zeros_like(lab[..., 0], dtype=np.float32)

    zones = (
        (w_s, sh_h, sh_s, sh_l),
        (w_m, mid_h, mid_s, mid_l),
        (w_h, hi_h, hi_s, hi_l),
        (taper, gl_h, gl_s, gl_l),
    )
    for weight, hue, sat, lum in zones:
        if abs(sat) > 1e-4:
            ua, ub = hsv_hue_to_lab_unit_ab(hue)
            mag = (sat / 100.0) * config.CG_LAB_CHROMA_AT_FULL_SAT
            da += weight * (mag * ua)
            db += weight * (mag * ub)
        if abs(lum) > 1e-4:
            dl += weight * (lum / 100.0) * (config.CG_LUM_SCALE * 100.0)

    lab[..., 0] = np.clip(lab[..., 0] + dl, 0.0, 100.0)
    lab[..., 1] = np.clip(lab[..., 1] + da, -128.0, 127.0)
    lab[..., 2] = np.clip(lab[..., 2] + db, -128.0, 127.0)
    return lab_to_rgb(lab)


def apply_saturation_stage(rgb: np.ndarray, settings: dict[str, Any]) -> np.ndarray:
    """Stage 4: Global Vibrance (low-chroma weighted) and Saturation (uniform chroma)."""
    vib = float(settings.get("Vibrance", 0.0))
    sat = float(settings.get("Saturation", 0.0))
    if abs(vib) < 1e-4 and abs(sat) < 1e-4:
        return rgb

    lab = rgb_to_lab(rgb)
    chroma = np.hypot(lab[..., 1], lab[..., 2])

    scale = np.ones_like(chroma, dtype=np.float32)
    if abs(vib) > 1e-4:
        w_vib = np.exp(-chroma / config.VIBRANCE_CHROMA_KNEE)
        scale *= np.maximum(0.0, 1.0 + (vib / 100.0) * config.VIBRANCE_SLIDER_GAIN * w_vib)
    if abs(sat) > 1e-4:
        scale *= max(0.0, 1.0 + (sat / 100.0) * config.SAT_SLIDER_GAIN)

    lab[..., 1] = np.clip(lab[..., 1] * scale, -128.0, 127.0)
    lab[..., 2] = np.clip(lab[..., 2] * scale, -128.0, 127.0)
    return lab_to_rgb(lab)


def apply_hsl_stage(rgb: np.ndarray, settings: dict[str, Any]) -> np.ndarray:
    """Stage 5: Per-band HSL (Hue, Saturation, Luminance across 8 Lightroom bands)."""
    if not settings.get("EnableColorAdjustments", True):
        return rgb

    hue_vals = np.array([float(settings.get(f"HueAdjustment{b}", 0.0)) for b in config.HSL_BAND_NAMES], dtype=np.float32)
    sat_vals = np.array([float(settings.get(f"SaturationAdjustment{b}", 0.0)) for b in config.HSL_BAND_NAMES], dtype=np.float32)
    lum_vals = np.array([float(settings.get(f"LuminanceAdjustment{b}", 0.0)) for b in config.HSL_BAND_NAMES], dtype=np.float32)

    if not (np.any(np.abs(hue_vals) > 1e-4) or np.any(np.abs(sat_vals) > 1e-4) or np.any(np.abs(lum_vals) > 1e-4)):
        return rgb

    lab_orig = rgb_to_lab(rgb)
    chroma = np.hypot(lab_orig[..., 1], lab_orig[..., 2])
    chroma_w = _smoothstep(config.HSL_SOFT_CHROMA_LO, config.HSL_SOFT_CHROMA_HI, chroma)
    luma_w = _smoothstep(config.HSL_SOFT_LUMA_LO, config.HSL_SOFT_LUMA_HI, lab_orig[..., 0])
    gate_w = chroma_w * luma_w

    h, s, v = rgb_to_hsv_deg(rgb)
    weights = compute_hsl_band_weights(h)  # (H, W, 8)

    out = rgb
    if np.any(np.abs(hue_vals) > 1e-4):
        dh = np.tensordot(weights, (hue_vals / 100.0) * config.HSL_MAX_HUE_SHIFT_DEG, axes=([-1], [0])) * gate_w
        out = hsv_deg_to_rgb(h + dh, s, v)

    if np.any(np.abs(sat_vals) > 1e-4) or np.any(np.abs(lum_vals) > 1e-4):
        lab = rgb_to_lab(out)
        if np.any(np.abs(sat_vals) > 1e-4):
            ds = np.tensordot(weights, (sat_vals / 100.0) * config.HSL_SAT_SCALE, axes=([-1], [0])) * gate_w
            sat_mult = np.maximum(0.0, 1.0 + ds)
            lab[..., 1] = np.clip(lab[..., 1] * sat_mult, -128.0, 127.0)
            lab[..., 2] = np.clip(lab[..., 2] * sat_mult, -128.0, 127.0)
        if np.any(np.abs(lum_vals) > 1e-4):
            dl = np.tensordot(weights, (lum_vals / 100.0) * (config.HSL_LUM_SCALE * 100.0), axes=([-1], [0])) * gate_w
            lab[..., 0] = np.clip(lab[..., 0] + dl, 0.0, 100.0)
        out = lab_to_rgb(lab)

    return out


def apply_effects_stage(rgb: np.ndarray, settings: dict[str, Any]) -> np.ndarray:
    """Stage 6 (optional P1): Post-crop Vignette and Film Grain."""
    if not settings.get("EnableEffects", True):
        return rgb

    vig = float(settings.get("PostCropVignetteAmount", 0.0))
    grain = float(settings.get("GrainAmount", 0.0))
    if abs(vig) < 1e-4 and abs(grain) < 1e-4:
        return rgb

    out = rgb.copy()
    h, w = out.shape[:2]

    if abs(vig) > 1e-4:
        yy, xx = np.mgrid[0:h, 0:w]
        ny = (yy - 0.5 * (h - 1)) / max(1.0, 0.5 * h)
        nx = (xx - 0.5 * (w - 1)) / max(1.0, 0.5 * w)
        r = np.hypot(nx, ny)
        midpoint = float(settings.get("PostCropVignetteMidpoint", 50.0)) / 100.0
        feather = float(settings.get("PostCropVignetteFeather", 50.0)) / 100.0
        inner_r = max(0.05, midpoint * 0.65 - feather * 0.15)
        outer_r = max(inner_r + 0.15, 1.25 + feather * 0.30)
        falloff = _smoothstep(inner_r, outer_r, r)
        factor = 1.0 + (vig / 100.0) * config.VIGNETTE_MAX_STRENGTH * falloff
        out = np.clip(out * np.maximum(0.0, factor)[..., None], 0.0, 1.0)

    if grain > 1e-4:
        rng = np.random.default_rng(config.GRAIN_SEED)
        std = (grain / 100.0) * config.GRAIN_MAX_STD
        grain_size = float(settings.get("GrainSize", 25.0))
        grain_freq = float(settings.get("GrainFrequency", 50.0))
        noise = rng.normal(0.0, std, size=(h, w)).astype(np.float32)
        # Larger GrainSize or lower GrainFrequency softens grain into slightly coarser film clumps
        blur_sigma = max(0.0, (grain_size - 20.0) / 55.0 + (50.0 - grain_freq) / 140.0)
        if blur_sigma > 0.25:
            noise = _gaussian_blur_2d(noise, sigma=min(1.5, blur_sigma))
        out = np.clip(out + noise[..., None], 0.0, 1.0)

    return out.astype(np.float32)


def simulate_settings(
    rgb: np.ndarray,
    settings: dict[str, Any],
    baseline: dict[str, Any] | None = None,
) -> np.ndarray:
    """Apply a Lightroom settings dict to a float [0, 1] or uint8 sRGB image."""
    arr = np.asarray(rgb)
    if arr.dtype == np.uint8:
        out = arr.astype(np.float32) / 255.0
    else:
        out = np.clip(arr.astype(np.float32, copy=True), 0.0, 1.0)

    # Canonicalize any alias keys so simulation always works even on raw dicts
    canon = {XMP_KEY_ALIASES.get(k, k): v for k, v in settings.items()}

    out = apply_tone_stage(out, canon)
    out = apply_presence_stage(out, canon)
    out = apply_wb_stage(out, canon, baseline=baseline)
    out = apply_color_grading_stage(out, canon)
    out = apply_saturation_stage(out, canon)
    out = apply_hsl_stage(out, canon)
    out = apply_calibration_stage(out, canon)
    out = apply_effects_stage(out, canon)
    return np.clip(out, 0.0, 1.0).astype(np.float32)


def make_before_after_image(
    before_rgb: np.ndarray,
    after_rgb: np.ndarray,
    labels: tuple[str, str] = ("Sebelum", "Sesudah (Simulasi)"),
    panel_height: int = 240,
) -> np.ndarray:
    """Build a 2-panel side-by-side strip `before | after` (used for Idol Preset Preview US-09)."""
    header_h = 30
    gap = 8
    panels: list[Image.Image] = []

    for arr in (before_rgb, after_rgb):
        u8 = arr if arr.dtype == np.uint8 else np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)
        im = Image.fromarray(u8)
        scale = panel_height / float(max(1, im.height))
        new_w = max(1, int(round(im.width * scale)))
        panels.append(im.resize((new_w, panel_height), Image.Resampling.LANCZOS))

    total_w = sum(p.width for p in panels) + gap * (len(panels) + 1)
    total_h = panel_height + header_h + gap * 2
    canvas = Image.new("RGB", (total_w, total_h), color=(24, 24, 28))
    draw = ImageDraw.Draw(canvas)

    x_cursor = gap
    for panel, label in zip(panels, labels):
        draw.text((x_cursor + 6, 7), label, fill=(235, 235, 240))
        canvas.paste(panel, (x_cursor, header_h + gap))
        x_cursor += panel.width + gap

    return np.asarray(canvas, dtype=np.uint8)


def make_comparison_image(
    ref_rgb: np.ndarray,
    target_rgb: np.ndarray,
    result_rgb: np.ndarray,
    labels: tuple[str, str, str] = ("Reference", "Target (Before)", "LookMatch (Simulated)"),
    panel_height: int = 384,
) -> np.ndarray:
    """Build a side-by-side comparison strip: `ref | target | result` with top labels."""
    header_h = 32
    gap = 8
    panels: list[Image.Image] = []

    for arr in (ref_rgb, target_rgb, result_rgb):
        u8 = arr if arr.dtype == np.uint8 else np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)
        im = Image.fromarray(u8)
        scale = panel_height / float(max(1, im.height))
        new_w = max(1, int(round(im.width * scale)))
        panels.append(im.resize((new_w, panel_height), Image.Resampling.LANCZOS))

    total_w = sum(p.width for p in panels) + gap * (len(panels) + 1)
    total_h = panel_height + header_h + gap * 2
    canvas = Image.new("RGB", (total_w, total_h), color=(24, 24, 28))
    draw = ImageDraw.Draw(canvas)

    x_cursor = gap
    for panel, label in zip(panels, labels):
        draw.text((x_cursor + 6, 8), label, fill=(235, 235, 240))
        canvas.paste(panel, (x_cursor, header_h + gap))
        x_cursor += panel.width + gap

    return np.asarray(canvas, dtype=np.uint8)
