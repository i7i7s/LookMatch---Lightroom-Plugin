"""Effects estimator: Post-crop Vignette and Film Grain (PRD §9.2 #8, P1).

- Vignette: compares edge/corner luminance against center luminance across 4
  quadrants so asymmetric scene compositions (e.g. bright sky + dark ground)
  do not create false vignette estimates.
- Grain: measures high-frequency noise energy on flat, non-clipped patches via
  the Immerkaer 3x3 Laplacian MAD estimator, which is invariant to smooth
  gradients and excludes textured/high-edge areas.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.io import LoadedImage

# L2 norm of Immerkaer 3x3 kernel [[1,-2,1],[-2,4,-2],[1,-2,1]] is sqrt(36) = 6.0;
# MAD of N(0, 1) is 0.67448975.
_IMMERKAER_MAD_DIVISOR: float = 6.0 * 0.67448975


def _gaussian_blur_2d(img: np.ndarray, sigma: float) -> np.ndarray:
    """Separable 2D Gaussian blur with reflect border in pure NumPy."""
    if sigma <= 1e-6:
        return img.astype(np.float32, copy=True)
    radius = max(1, int(round(3.0 * sigma)))
    x = np.arange(-radius, radius + 1, dtype=np.float32)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()

    # Horizontal pass
    pad_x = np.pad(img.astype(np.float32, copy=False), ((0, 0), (radius, radius)), mode="reflect")
    horiz = np.zeros_like(img, dtype=np.float32)
    w = img.shape[1]
    for i, coeff in enumerate(k):
        horiz += coeff * pad_x[:, i : i + w]

    # Vertical pass
    pad_y = np.pad(horiz, ((radius, radius), (0, 0)), mode="reflect")
    out = np.zeros_like(img, dtype=np.float32)
    h = img.shape[0]
    for i, coeff in enumerate(k):
        out += coeff * pad_y[i : i + h, :]
    return out


def _sobel_3x3(img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Exact 3x3 Sobel gradients gx, gy with reflect border in pure NumPy."""
    p = np.pad(img.astype(np.float32, copy=False), ((1, 1), (1, 1)), mode="reflect")
    gx = (
        -p[:-2, :-2] + p[:-2, 2:]
        - 2.0 * p[1:-1, :-2] + 2.0 * p[1:-1, 2:]
        - p[2:, :-2] + p[2:, 2:]
    )
    gy = (
        -p[:-2, :-2] - 2.0 * p[:-2, 1:-1] - p[:-2, 2:]
        + p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]
    )
    return gx, gy


def _immerkaer_laplacian(img: np.ndarray) -> np.ndarray:
    """Separable 3x3 Immerkaer noise filter [1, -2, 1]^T * [1, -2, 1] in pure NumPy."""
    p = np.pad(img.astype(np.float32, copy=False), ((1, 1), (1, 1)), mode="reflect")
    # Horizontal: p[:, :-2] - 2*p[:, 1:-1] + p[:, 2:]
    h = p[:, :-2] - 2.0 * p[:, 1:-1] + p[:, 2:]
    # Vertical: h[:-2, :] - 2*h[1:-1, :] + h[2:, :]
    return (h[:-2, :] - 2.0 * h[1:-1, :] + h[2:, :]).astype(np.float32)


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def _srgb_luma(rgb: np.ndarray) -> np.ndarray:
    return (
        0.2126 * rgb[..., 0]
        + 0.7152 * rgb[..., 1]
        + 0.0722 * rgb[..., 2]
    ).astype(np.float32)


def _corner_to_center_ratio(img: LoadedImage) -> tuple[float, float, float]:
    """Measure robust corner-to-center luminance ratio and corner spread.

    Returns `(ratio, mean_edge_falloff, corner_spread)` where `ratio` is the
    median of the 4 quadrant corner luminance medians divided by center median.
    """
    rgb = img.rgb
    h, w = rgb.shape[:2]
    luma = _srgb_luma(rgb)
    valid = img.valid_mask & (luma > 0.02)

    yy, xx = np.mgrid[0:h, 0:w]
    ny = (yy - 0.5 * (h - 1)) / max(1.0, 0.5 * h)
    nx = (xx - 0.5 * (w - 1)) / max(1.0, 0.5 * w)
    r = np.hypot(nx, ny)

    center_mask = valid & (r <= config.VIGNETTE_CENTER_R_MAX)
    if int(center_mask.sum()) < config.VIGNETTE_MIN_CORNER_PX:
        return 1.0, 0.75, 1.0

    center_luma = float(np.median(luma[center_mask]))
    if center_luma < 0.05:
        return 1.0, 0.75, 1.0

    falloff = _smoothstep(0.5 * 0.6, 1.4, r)
    edge_mask = valid & (r >= config.VIGNETTE_EDGE_R_MIN)
    if int(edge_mask.sum()) < config.VIGNETTE_MIN_CORNER_PX:
        return 1.0, 0.75, 1.0

    quadrants = (
        edge_mask & (ny < 0.0) & (nx < 0.0),
        edge_mask & (ny < 0.0) & (nx >= 0.0),
        edge_mask & (ny >= 0.0) & (nx < 0.0),
        edge_mask & (ny >= 0.0) & (nx >= 0.0),
    )

    corner_ratios: list[float] = []
    corner_falloffs: list[float] = []
    for qm in quadrants:
        if int(qm.sum()) >= config.VIGNETTE_MIN_CORNER_PX:
            corner_ratios.append(float(np.median(luma[qm])) / center_luma)
            corner_falloffs.append(float(np.median(falloff[qm])))

    if len(corner_ratios) < 3:
        return 1.0, 0.75, 1.0

    ratios_arr = np.asarray(corner_ratios, dtype=np.float64)
    med_ratio = float(np.median(ratios_arr))
    mean_falloff = float(np.mean(corner_falloffs))
    spread = float(np.max(ratios_arr) - np.min(ratios_arr))
    return med_ratio, max(0.25, mean_falloff), spread


def estimate_vignette_amount(ref: LoadedImage, target: LoadedImage) -> tuple[int, dict[str, float]]:
    """Estimate `PostCropVignetteAmount` from corner/center luminance ratio."""
    ref_ratio, ref_falloff, ref_spread = _corner_to_center_ratio(ref)
    tgt_ratio, _, _ = _corner_to_center_ratio(target)

    # Relative radial darkening/brightening of reference vs target
    rel_ratio = ref_ratio / max(0.15, tgt_ratio)

    # Dampen if corners strongly disagree (likely scene composition, not radial vignette)
    consistency = float(
        np.exp(-0.5 * max(0.0, ref_spread - 0.08) / max(1e-3, config.VIGNETTE_CORNER_CONSISTENCY_SPREAD))
    )

    # Invert simulate.py: factor = 1 + (vig / 100) * VIGNETTE_MAX_STRENGTH * falloff
    raw_vig = ((rel_ratio - 1.0) / (config.VIGNETTE_MAX_STRENGTH * ref_falloff)) * 100.0
    raw_vig *= consistency

    if abs(raw_vig) < config.VIGNETTE_NOISE_EPS:
        raw_vig = 0.0

    amount = int(round(raw_vig))
    diag = {
        "ref_corner_ratio": round(ref_ratio, 4),
        "target_corner_ratio": round(tgt_ratio, 4),
        "ref_corner_spread": round(ref_spread, 4),
        "consistency": round(consistency, 3),
    }
    return amount, diag


def _measure_flat_grain_sigma(img: LoadedImage) -> tuple[float, int]:
    """Estimate high-frequency noise std on flat non-clipped luminance regions."""
    luma = _srgb_luma(img.rgb)

    # Smooth slightly before computing gradient so film grain itself does not mask out flat areas
    smooth = _gaussian_blur_2d(luma, sigma=config.GRAIN_FLAT_SMOOTH_SIGMA)
    gx_raw, gy_raw = _sobel_3x3(smooth)
    gx = gx_raw * 0.25
    gy = gy_raw * 0.25
    grad_mag = np.hypot(gx, gy)

    # Exclude 2px border where convolution taps wrap/reflect
    interior = np.zeros(luma.shape, dtype=bool)
    if luma.shape[0] > 4 and luma.shape[1] > 4:
        interior[2:-2, 2:-2] = True
    else:
        return 0.0, 0

    usable = (
        interior
        & img.valid_mask
        & (luma >= config.GRAIN_LUMA_MIN)
        & (luma <= config.GRAIN_LUMA_MAX)
    )
    if int(usable.sum()) < config.GRAIN_MIN_FLAT_PIXELS:
        return 0.0, int(usable.sum())

    grad_thresh = min(
        config.GRAIN_FLAT_GRAD_MAX,
        float(np.percentile(grad_mag[usable], config.GRAIN_FLAT_GRAD_PERCENTILE)),
    )
    flat_mask = usable & (grad_mag <= max(grad_thresh, 1e-4))
    if int(flat_mask.sum()) < config.GRAIN_MIN_FLAT_PIXELS:
        # Relax slightly to lowest-gradient 25% of usable pixels
        relaxed = float(np.percentile(grad_mag[usable], 25.0))
        flat_mask = usable & (grad_mag <= max(relaxed, 1e-4))

    flat_count = int(flat_mask.sum())
    if flat_count < config.GRAIN_MIN_FLAT_PIXELS:
        return 0.0, flat_count

    lap = _immerkaer_laplacian(luma)
    flat_lap = lap[flat_mask]
    mad = float(np.median(np.abs(flat_lap - float(np.median(flat_lap)))))
    sigma = mad / _IMMERKAER_MAD_DIVISOR
    return max(0.0, sigma), flat_count


def estimate_grain_amount(ref: LoadedImage, target: LoadedImage) -> tuple[int, dict[str, float]]:
    """Estimate `GrainAmount` from excess high-frequency energy in flat regions."""
    ref_sigma, ref_flat = _measure_flat_grain_sigma(ref)
    tgt_sigma, tgt_flat = _measure_flat_grain_sigma(target)

    excess_var = max(0.0, ref_sigma * ref_sigma - tgt_sigma * tgt_sigma)
    excess_sigma = float(np.sqrt(excess_var))

    raw_grain = (excess_sigma / config.GRAIN_MAX_STD) * 100.0
    if raw_grain < config.GRAIN_NOISE_EPS:
        raw_grain = 0.0

    amount = int(round(raw_grain))
    diag = {
        "ref_sigma": round(ref_sigma, 5),
        "target_sigma": round(tgt_sigma, 5),
        "excess_sigma": round(excess_sigma, 5),
        "ref_flat_px": float(ref_flat),
        "target_flat_px": float(tgt_flat),
    }
    return amount, diag


def estimate_effects(
    ref: LoadedImage,
    target: LoadedImage,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Estimate Effects group sliders (`PostCropVignetteAmount`, `GrainAmount`)."""
    vig_amount, vig_diag = estimate_vignette_amount(ref, target)
    grain_amount, grain_diag = estimate_grain_amount(ref, target)

    settings: dict[str, Any] = {
        "PostCropVignetteAmount": vig_amount,
        "GrainAmount": grain_amount,
    }
    if vig_amount != 0 or grain_amount > 0:
        settings["EnableEffects"] = True

    diagnostics = {
        "vignette": vig_diag,
        "grain": grain_diag,
    }
    return settings, diagnostics
