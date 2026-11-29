"""Shared synthetic test image fixtures for LookMatch unit tests."""

from __future__ import annotations

import numpy as np
import pytest

from lookmatch.io import LoadedImage, from_rgb_array, hsv_deg_to_rgb


def build_neutral_test_scene(height: int = 256, width: int = 384, include_skin: bool = False) -> np.ndarray:
    """Create a synthetic full-range neutral test scene with:
    - Top band (45% height): smooth full-range neutral grayscale ramp & neutral tonal steps
      spanning deep shadows (L~8) through midtones (L~50) to bright highlights (L~92),
      giving rich near-neutral pixels across all 3 luminance zones.
    - Bottom band (55% height): chromatic swatches covering all 8 Lightroom hue bands
      at varied saturation & lightness, plus an optional realistic skin patch.
    """
    rgb = np.zeros((height, width, 3), dtype=np.float32)

    split_y = int(height * 0.48)

    # Top half: horizontal smooth grayscale ramp (0.04 .. 0.96) with subtle vertical tonal bands
    gx = np.linspace(0.04, 0.96, width, dtype=np.float32)
    gy = np.linspace(-0.04, 0.04, split_y, dtype=np.float32)
    gray = np.clip(gx[None, :] + gy[:, None], 0.03, 0.97)
    rgb[:split_y, :, :] = gray[:, :, None]

    # Bottom half: 8 chromatic columns for the 8 Lightroom HSL bands (Red..Magenta)
    # Plus optional skin patch in one sub-row if requested
    hue_centers = [0.0, 30.0, 60.0, 120.0, 180.0, 240.0, 275.0, 315.0]
    band_h = height - split_y
    col_w = width // len(hue_centers)

    for i, hue_deg in enumerate(hue_centers):
        x0 = i * col_w
        x1 = width if i == len(hue_centers) - 1 else (i + 1) * col_w
        bw = x1 - x0

        # Saturation varies vertically from 0.25 to 0.85, Value varies horizontally from 0.45 to 0.85
        s_grid = np.linspace(0.25, 0.85, band_h, dtype=np.float32)[:, None] * np.ones((1, bw), dtype=np.float32)
        v_grid = np.ones((band_h, 1), dtype=np.float32) * np.linspace(0.45, 0.85, bw, dtype=np.float32)[None, :]
        h_grid = np.full((band_h, bw), hue_deg, dtype=np.float32)
        rgb[split_y:, x0:x1, :] = hsv_deg_to_rgb(h_grid, s_grid, v_grid)

    if include_skin:
        # Place a realistic medium skin-tone block in the upper-right area (~8% of image)
        sy0, sy1 = int(height * 0.05), int(height * 0.42)
        sx0, sx1 = int(width * 0.72), int(width * 0.96)
        skin_rgb = np.array([214.0 / 255.0, 165.0 / 255.0, 134.0 / 255.0], dtype=np.float32)
        rgb[sy0:sy1, sx0:sx1, :] = skin_rgb

    return np.clip(rgb, 0.0, 1.0).astype(np.float32)


@pytest.fixture
def neutral_rgb() -> np.ndarray:
    return build_neutral_test_scene(include_skin=False)


@pytest.fixture
def neutral_img(neutral_rgb: np.ndarray) -> LoadedImage:
    return from_rgb_array(neutral_rgb)


@pytest.fixture
def portrait_rgb() -> np.ndarray:
    return build_neutral_test_scene(include_skin=True)
