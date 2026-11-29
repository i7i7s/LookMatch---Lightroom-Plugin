"""Synthetic recovery tests for White Balance estimator (RAW & non-RAW, near-neutral focus)."""

from __future__ import annotations

import numpy as np

from lookmatch.estimators.white_balance import estimate_white_balance
from lookmatch.io import LoadedImage, from_rgb_array
from lookmatch.simulate import apply_wb_stage


def test_recover_warm_raw_white_balance(neutral_img: LoadedImage) -> None:
    baseline = {"Temperature": 5500, "Tint": 0}
    gt = {"Temperature": 6400, "Tint": 12}
    ref_img = from_rgb_array(apply_wb_stage(neutral_img.rgb, gt, baseline=baseline))

    est, diag = estimate_white_balance(ref_img, neutral_img, baseline=baseline, is_raw=True)
    assert diag["strict_neutral"] is True
    assert est["WhiteBalance"] == "Custom"
    assert abs(est["Temperature"] - 6400) <= 200
    assert abs(est["Tint"] - 12) <= 4


def test_recover_cool_raw_white_balance(neutral_img: LoadedImage) -> None:
    baseline = {"Temperature": 5500, "Tint": 5}
    gt = {"Temperature": 4500, "Tint": -8}
    ref_img = from_rgb_array(apply_wb_stage(neutral_img.rgb, gt, baseline=baseline))

    est, _ = estimate_white_balance(ref_img, neutral_img, baseline=baseline, is_raw=True)
    assert abs(est["Temperature"] - 4500) <= 200
    assert abs(est["Tint"] - (-8)) <= 4


def test_recover_non_raw_incremental_white_balance(neutral_img: LoadedImage) -> None:
    baseline = {"IncrementalTemperature": 0, "IncrementalTint": 0}
    gt = {"IncrementalTemperature": 18, "IncrementalTint": -10}
    ref_img = from_rgb_array(apply_wb_stage(neutral_img.rgb, gt, baseline=baseline))

    est, _ = estimate_white_balance(ref_img, neutral_img, baseline=baseline, is_raw=False)
    assert "Temperature" not in est
    assert abs(est["IncrementalTemperature"] - 18) <= 4
    assert abs(est["IncrementalTint"] - (-10)) <= 4


def test_wb_ignores_strongly_colored_scene_content() -> None:
    """PRD §9.1: WB must rely on near-neutral pixels, not overall image mean color."""
    # Target: half neutral mid-gray, half bright blue sky
    tgt = np.zeros((200, 200, 3), dtype=np.float32)
    tgt[:, :100] = [0.5, 0.5, 0.5]
    tgt[:, 100:] = [0.15, 0.45, 0.90]

    # Reference: same neutral gray (no WB shift!), but other half is bright green grass
    ref = np.zeros((200, 200, 3), dtype=np.float32)
    ref[:, :100] = [0.5, 0.5, 0.5]
    ref[:, 100:] = [0.15, 0.80, 0.20]

    baseline = {"Temperature": 5500, "Tint": 0}
    est, _ = estimate_white_balance(from_rgb_array(ref), from_rgb_array(tgt), baseline=baseline, is_raw=True)
    assert abs(est["Temperature"] - 5500) <= 80
    assert abs(est["Tint"] - 0) <= 2
