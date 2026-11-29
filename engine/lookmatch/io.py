"""Image loading, resizing, color-space conversions, and robust statistics."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from lookmatch import config

# Standard IEC 61966-2-1 sRGB <-> CIE XYZ (D65 2° observer) matrices
_RGB_TO_XYZ = np.array(
    [
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ],
    dtype=np.float32,
)
_XYZ_TO_RGB = np.array(
    [
        [3.2404542, -1.5371385, -0.4985314],
        [-0.9692660, 1.8760108, 0.0415560],
        [0.0556434, -0.2040259, 1.0572252],
    ],
    dtype=np.float32,
)
_D65_WHITE = np.array([0.95047, 1.00000, 1.08883], dtype=np.float32)
_LAB_EPS = np.float32(216.0 / 24389.0)  # (6/29)^3 ≈ 0.008856451679
_LAB_DELTA = np.float32(6.0 / 29.0)
_LAB_SLOPE = np.float32(1.0 / (3.0 * (6.0 / 29.0) ** 2))  # 7.787037037...
_LAB_OFFSET = np.float32(4.0 / 29.0)

# 4096-entry LUT for sRGB -> linear (piecewise linear interp max err < 3e-8, faster than np.power)
_SRGB_LUT_N = 4096
_SRGB_LUT_X = np.linspace(0.0, 1.0, _SRGB_LUT_N + 1, dtype=np.float64)
_SRGB_TO_LIN_LUT = np.where(
    _SRGB_LUT_X <= 0.04045,
    _SRGB_LUT_X / 12.92,
    np.power((_SRGB_LUT_X + 0.055) / 1.055, 2.4),
).astype(np.float32)


class ImageLoadError(ValueError):
    """Raised when an input image cannot be opened or is invalid."""


@dataclass(frozen=True)
class LoadedImage:
    """Preprocessed image representation for analysis."""

    rgb: np.ndarray            # float32 (H, W, 3) in [0, 1] sRGB
    lab: np.ndarray            # float32 (H, W, 3) CIELAB D65 (L:0..100, a/b:-128..127)
    valid_mask: np.ndarray     # bool (H, W), True where 1 <= L <= 99
    orig_width: int
    orig_height: int
    path: Path | None = None

    @property
    def shape(self) -> tuple[int, int]:
        return int(self.rgb.shape[0]), int(self.rgb.shape[1])

    @property
    def chroma(self) -> np.ndarray:
        return np.hypot(self.lab[..., 1], self.lab[..., 2])

    @property
    def min_orig_dim(self) -> int:
        return min(self.orig_width, self.orig_height)

    @property
    def max_orig_dim(self) -> int:
        return max(self.orig_width, self.orig_height)


def srgb_to_linear(rgb: np.ndarray) -> np.ndarray:
    """Convert gamma-encoded sRGB [0, 1] to linear RGB [0, 1] via exact-precision 4096-entry LUT."""
    x = np.clip(rgb.astype(np.float32, copy=False), np.float32(0.0), np.float32(1.0))
    scaled = x * np.float32(_SRGB_LUT_N)
    idx = scaled.astype(np.int32)
    idx_hi = np.minimum(idx + 1, _SRGB_LUT_N)
    frac = scaled - idx
    return (_SRGB_TO_LIN_LUT[idx] + frac * (_SRGB_TO_LIN_LUT[idx_hi] - _SRGB_TO_LIN_LUT[idx])).astype(np.float32)


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Convert float sRGB in [0, 1] to CIELAB (D65, 2° observer) float32."""
    lin = srgb_to_linear(rgb)
    xyz = lin @ _RGB_TO_XYZ.T
    xyz_n = xyz / _D65_WHITE
    f = np.where(xyz_n > _LAB_EPS, np.cbrt(np.maximum(xyz_n, np.float32(0.0))), _LAB_SLOPE * xyz_n + _LAB_OFFSET)
    l_chan = np.float32(116.0) * f[..., 1] - np.float32(16.0)
    a_chan = np.float32(500.0) * (f[..., 0] - f[..., 1])
    b_chan = np.float32(200.0) * (f[..., 1] - f[..., 2])
    return np.stack((l_chan, a_chan, b_chan), axis=-1).astype(np.float32)


def lab_to_rgb(lab: np.ndarray) -> np.ndarray:
    """Convert CIELAB (D65, 2° observer) to clipped float32 sRGB in [0, 1]."""
    arr = lab.astype(np.float32, copy=False)
    fy = (arr[..., 0] + np.float32(16.0)) / np.float32(116.0)
    fx = fy + arr[..., 1] / np.float32(500.0)
    fz = fy - arr[..., 2] / np.float32(200.0)
    f = np.stack((fx, fy, fz), axis=-1)
    xyz_n = np.where(f > _LAB_DELTA, f * f * f, (f - _LAB_OFFSET) / _LAB_SLOPE)
    xyz = xyz_n * _D65_WHITE
    lin = np.clip(xyz @ _XYZ_TO_RGB.T, np.float32(0.0), np.float32(1.0))
    srgb = np.where(
        lin <= np.float32(0.0031308),
        lin * np.float32(12.92),
        np.float32(1.055) * np.power(lin, np.float32(1.0 / 2.4)) - np.float32(0.055),
    )
    return np.clip(srgb, np.float32(0.0), np.float32(1.0)).astype(np.float32)


def linear_to_srgb(linear: np.ndarray) -> np.ndarray:
    """Convert linear RGB [0, 1] to gamma-encoded sRGB [0, 1]."""
    x = np.clip(linear.astype(np.float32, copy=False), 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1.0 / 2.4) - 0.055).astype(np.float32)


def rgb_to_hsv_deg(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Convert float32 sRGB [0, 1] to HSV where H is in [0, 360), S/V in [0, 1]."""
    rgb_c = np.clip(rgb.astype(np.float32, copy=False), 0.0, 1.0)
    r = rgb_c[..., 0]
    g = rgb_c[..., 1]
    b = rgb_c[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    delta = mx - mn

    s = np.where(mx > 1e-7, delta / np.maximum(mx, 1e-7), 0.0).astype(np.float32)
    h = np.zeros_like(mx, dtype=np.float32)
    nz = delta > 1e-7
    safe_d = np.where(nz, delta, 1.0)

    r_max = nz & (mx == r)
    g_max = nz & (~r_max) & (mx == g)
    b_max = nz & (~r_max) & (~g_max)

    h = np.where(r_max, 60.0 * ((g - b) / safe_d), h)
    h = np.where(g_max, 60.0 * (2.0 + (b - r) / safe_d), h)
    h = np.where(b_max, 60.0 * (4.0 + (r - g) / safe_d), h)
    h = np.mod(h, 360.0).astype(np.float32)
    v = mx.astype(np.float32)
    return h, np.clip(s, 0.0, 1.0).astype(np.float32), np.clip(v, 0.0, 1.0).astype(np.float32)


def hsv_deg_to_rgb(h: np.ndarray, s: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Convert H in [0, 360), S/V in [0, 1] to float32 sRGB [0, 1]."""
    h_mod = np.mod(np.asarray(h, dtype=np.float32), 360.0)
    s_c = np.clip(np.asarray(s, dtype=np.float32), 0.0, 1.0)
    v_c = np.clip(np.asarray(v, dtype=np.float32), 0.0, 1.0)

    c = v_c * s_c
    hp = h_mod / 60.0
    x = c * (1.0 - np.abs(np.mod(hp, 2.0) - 1.0))
    m = v_c - c

    sector = np.floor(hp).astype(np.int32) % 6
    z = np.zeros_like(c)

    r1 = np.select([sector == 0, sector == 1, sector == 2, sector == 3, sector == 4, sector == 5], [c, x, z, z, x, c], default=z)
    g1 = np.select([sector == 0, sector == 1, sector == 2, sector == 3, sector == 4, sector == 5], [x, c, c, x, z, z], default=z)
    b1 = np.select([sector == 0, sector == 1, sector == 2, sector == 3, sector == 4, sector == 5], [z, z, x, c, c, x], default=z)

    rgb = np.stack((r1 + m, g1 + m, b1 + m), axis=-1)
    return np.clip(rgb, 0.0, 1.0).astype(np.float32)


def hsv_hue_to_lab_unit_ab(hue_deg: float) -> tuple[float, float]:
    """Convert a Lightroom/HSV hue angle (0..359°) to unit direction `(ua, ub)` in CIELAB a*b*."""
    sample_rgb = hsv_deg_to_rgb(
        np.array([[hue_deg]], dtype=np.float32),
        np.array([[config.CG_HSV_SAMPLE_S]], dtype=np.float32),
        np.array([[config.CG_HSV_SAMPLE_V]], dtype=np.float32),
    )
    sample_lab = rgb_to_lab(sample_rgb)
    a = float(sample_lab[0, 0, 1])
    b = float(sample_lab[0, 0, 2])
    norm = float(np.hypot(a, b))
    if norm < 1e-6:
        return 1.0, 0.0
    return a / norm, b / norm


def lab_ab_to_hsv_hue_deg(a: float, b: float, ref_l: float = 55.0) -> float:
    """Convert a CIELAB `(a*, b*)` tint vector into Lightroom/HSV hue degrees [0, 360)."""
    norm = float(np.hypot(a, b))
    if norm < 1e-6:
        return 0.0
    # Normalize to a moderate visible chroma so lab->rgb stays cleanly inside sRGB gamut
    scale = 24.0 / norm
    sample_lab = np.array([[[ref_l, a * scale, b * scale]]], dtype=np.float32)
    sample_rgb = lab_to_rgb(sample_lab)
    h, _, _ = rgb_to_hsv_deg(sample_rgb)
    return float(h[0, 0]) % 360.0


def build_valid_mask(lab: np.ndarray) -> np.ndarray:
    """Return boolean mask of non-clipped pixels (CLIP_L_MIN <= L* <= CLIP_L_MAX)."""
    l_chan = lab[..., 0]
    return (l_chan >= config.CLIP_L_MIN) & (l_chan <= config.CLIP_L_MAX)


def from_rgb_array(
    rgb: np.ndarray,
    orig_size: tuple[int, int] | None = None,
    long_edge: int | None = None,
    path: Path | None = None,
) -> LoadedImage:
    """Build a LoadedImage from an in-memory sRGB array (uint8 or float [0, 1])."""
    arr = np.asarray(rgb)
    if arr.ndim != 3 or arr.shape[2] < 3:
        raise ImageLoadError(f"Expected HxWx3 RGB array, got shape {arr.shape}")
    arr = arr[..., :3]
    if arr.dtype == np.uint8:
        rgb_f = arr.astype(np.float32) / 255.0
    else:
        rgb_f = np.clip(arr.astype(np.float32), 0.0, 1.0)

    h, w = rgb_f.shape[:2]
    orig_w, orig_h = orig_size if orig_size is not None else (w, h)

    if long_edge is not None and max(h, w) > long_edge:
        scale = long_edge / float(max(h, w))
        new_w = max(1, int(round(w * scale)))
        new_h = max(1, int(round(h * scale)))
        chans = [
            np.asarray(
                Image.fromarray(rgb_f[..., c], mode="F").resize((new_w, new_h), Image.Resampling.BOX),
                dtype=np.float32,
            )
            for c in range(3)
        ]
        rgb_f = np.clip(np.stack(chans, axis=-1), 0.0, 1.0).astype(np.float32)

    lab = rgb_to_lab(rgb_f)
    valid = build_valid_mask(lab)
    return LoadedImage(
        rgb=rgb_f,
        lab=lab,
        valid_mask=valid,
        orig_width=orig_w,
        orig_height=orig_h,
        path=path,
    )


def load_image(path: str | Path, long_edge: int | None = config.ANALYSIS_LONG_EDGE) -> LoadedImage:
    """Load an image file (JPEG/PNG/WebP/TIFF), respect EXIF orientation, resize, and convert to Lab."""
    p = Path(path)
    if not p.is_file():
        raise ImageLoadError(f"File tidak ditemukan: {p}")

    old_limit = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = config.MAX_IMAGE_PIXELS * 2
    try:
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im)
            orig_w, orig_h = im.size
            if orig_w * orig_h > config.MAX_IMAGE_PIXELS:
                raise ImageLoadError(
                    f"Resolusi gambar terlalu besar ({orig_w}x{orig_h}, maks 50 MP): {p}"
                )
            im = im.convert("RGB")
            if long_edge is not None and max(orig_w, orig_h) > long_edge:
                scale = long_edge / float(max(orig_w, orig_h))
                new_w = max(1, int(round(orig_w * scale)))
                new_h = max(1, int(round(orig_h * scale)))
                im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
            rgb_u8 = np.asarray(im, dtype=np.uint8)
    except ImageLoadError:
        raise
    except Exception as exc:
        raise ImageLoadError(f"Gagal membaca gambar {p}: {exc}") from exc
    finally:
        Image.MAX_IMAGE_PIXELS = old_limit

    return from_rgb_array(rgb_u8, orig_size=(orig_w, orig_h), long_edge=None, path=p)


def save_rgb_image(rgb: np.ndarray, out_path: str | Path, quality: int = 92) -> Path:
    """Save a float [0, 1] or uint8 sRGB array to disk."""
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(rgb)
    if arr.dtype != np.uint8:
        arr = np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)
    im = Image.fromarray(arr)
    save_kwargs = {}
    if p.suffix.lower() in (".jpg", ".jpeg"):
        save_kwargs["quality"] = quality
        save_kwargs["subsampling"] = 0
    im.save(p, **save_kwargs)
    return p


def robust_trimmed_mean(values: np.ndarray, proportion: float = config.TRIM_PROPORTION) -> float:
    """Compute trimmed mean (never plain mean) with graceful fallback for tiny arrays."""
    flat = np.asarray(values, dtype=np.float64).ravel()
    n = flat.size
    if n == 0:
        return 0.0
    if n < 5:
        return float(np.median(flat))
    cut = int(proportion * n)
    if cut > 0 and n - 2 * cut >= 1:
        ordered = np.sort(flat)
        return float(np.mean(ordered[cut : n - cut]))
    return float(np.mean(flat))


def chroma_weighted_trimmed_mean(
    values: np.ndarray,
    chroma: np.ndarray,
    sigma: float = config.NEAR_NEUTRAL_WEIGHT_SIGMA,
    proportion: float = config.TRIM_PROPORTION,
) -> float:
    """Compute inverse-chroma-weighted trimmed mean so true neutral grays outvote faded clothing."""
    v = np.asarray(values, dtype=np.float64).ravel()
    c = np.asarray(chroma, dtype=np.float64).ravel()
    if v.size == 0:
        return 0.0
    if v.size < 5:
        return float(np.median(v))

    # Trim extreme tails in value first (outlier protection)
    order = np.argsort(v)
    cut = int(v.size * proportion)
    if cut > 0 and v.size - 2 * cut >= 3:
        keep = order[cut : v.size - cut]
        v = v[keep]
        c = c[keep]

    w = np.exp(-0.5 * (c / max(1e-3, sigma)) ** 2)
    w_sum = float(w.sum())
    if w_sum <= 1e-9:
        return float(np.median(v))
    return float(np.dot(v, w) / w_sum)


def circular_diff_deg(target_deg: np.ndarray | float, source_deg: np.ndarray | float) -> np.ndarray | float:
    """Shortest signed angular difference `target - source` in [-180, 180)."""
    return (target_deg - source_deg + 180.0) % 360.0 - 180.0
