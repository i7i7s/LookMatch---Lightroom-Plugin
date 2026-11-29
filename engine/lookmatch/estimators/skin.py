"""Skin-tone masking in YCrCb color space (PRD §9.2 #2, FR-11)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from lookmatch import config


def _morph_erode_cross3(mask: np.ndarray) -> np.ndarray:
    """Binary 3x3 cross (ellipse) erosion matching cv2.MORPH_ELLIPSE (3, 3)."""
    p = np.pad(mask, pad_width=1, mode="edge")
    return p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]


def _morph_dilate_cross3(mask: np.ndarray) -> np.ndarray:
    """Binary 3x3 cross (ellipse) dilation matching cv2.MORPH_ELLIPSE (3, 3)."""
    p = np.pad(mask, pad_width=1, mode="edge")
    return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


@dataclass(frozen=True)
class SkinMaskResult:
    """Result of YCrCb skin-pixel detection."""

    mask: np.ndarray            # bool (H, W), True on detected skin pixels
    fraction: float             # Fraction of total image pixels classified as skin
    has_significant_skin: bool  # True if fraction >= SKIN_SIGNIFICANT_FRACTION


def detect_skin_mask(rgb: np.ndarray) -> SkinMaskResult:
    """Detect skin pixels using standard YCrCb chrominance bounds (PRD §9.2 #2)."""
    arr = np.asarray(rgb)
    if arr.dtype != np.uint8:
        rgb_u8 = np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)
    else:
        rgb_u8 = arr

    rf = rgb_u8[..., 0].astype(np.float32)
    gf = rgb_u8[..., 1].astype(np.float32)
    bf = rgb_u8[..., 2].astype(np.float32)

    # Exact OpenCV COLOR_RGB2YCrCb 8-bit conversion formulas
    yf = 0.299 * rf + 0.587 * gf + 0.114 * bf
    y = np.clip(np.round(yf), 0.0, 255.0).astype(np.uint8)
    cr = np.clip(np.round((rf - yf) * 0.713 + 128.0), 0.0, 255.0).astype(np.uint8)
    cb = np.clip(np.round((bf - yf) * 0.564 + 128.0), 0.0, 255.0).astype(np.uint8)

    r = rgb_u8[..., 0].astype(np.int16)
    g = rgb_u8[..., 1].astype(np.int16)
    b = rgb_u8[..., 2].astype(np.int16)

    raw_mask = (
        (y >= config.SKIN_Y_MIN)
        & (y <= config.SKIN_Y_MAX)
        & (cr >= config.SKIN_CR_MIN)
        & (cr <= config.SKIN_CR_MAX)
        & (cb >= config.SKIN_CB_MIN)
        & (cb <= config.SKIN_CB_MAX)
        & (r > g)
        & (g > b)
        & ((r - b) >= config.SKIN_MIN_R_MINUS_B)
    )

    k = config.SKIN_MORPH_KERNEL
    if k >= 3:
        # Morphological OPEN (erode -> dilate) then CLOSE (dilate -> erode)
        opened = _morph_dilate_cross3(_morph_erode_cross3(raw_mask))
        mask = _morph_erode_cross3(_morph_dilate_cross3(opened))
    else:
        mask = raw_mask

    fraction = float(mask.mean()) if mask.size > 0 else 0.0
    return SkinMaskResult(
        mask=mask,
        fraction=fraction,
        has_significant_skin=fraction > config.SKIN_SIGNIFICANT_FRACTION,
    )
