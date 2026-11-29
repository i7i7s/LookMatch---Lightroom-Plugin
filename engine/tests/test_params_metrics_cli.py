"""Tests for params clamping/scaling, SWD metrics, end-to-end pipeline, and CLI contract."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from lookmatch import config
from lookmatch.cli import main as cli_main
from lookmatch.io import LoadedImage, save_rgb_image
from lookmatch.metrics import compute_zone_swd, reduction_percent
from lookmatch.params import PARAM_SPECS, finalize_settings
from lookmatch.pipeline import analyze_paths
from lookmatch.simulate import simulate_settings


def test_params_clamp_unknown_drop_and_strength_scaling() -> None:
    raw = {
        "Exposure2012": 4.2,          # Should clamp to 2.0
        "Saturation": -85,            # Should clamp to -50
        "SplitToningShadowHue": 190,
        "SplitToningShadowSaturation": 30,
        "Temperature": 9000,          # Baseline 5500 -> clamp to 7000
        "InventedFakeSlider": 99,     # Must be dropped with warning
    }
    baseline = {"Temperature": 5500, "Tint": 0}
    opts = config.AnalysisOptions(strength=0.5, skin_protect=False)

    final, warnings = finalize_settings(raw, baseline=baseline, options=opts, source="pixel")
    assert "InventedFakeSlider" not in final
    assert any("InventedFakeSlider" in w for w in warnings)

    # Strength 0.5 applied before clamp: Exposure 0 + 0.5*4.2 = 2.1 -> clamped to 2.0
    assert final["Exposure2012"] == 2.0
    assert final["Saturation"] == -42 or final["Saturation"] == -43
    # Color grading hue must stay at 190° while saturation halves to 15!
    assert final["SplitToningShadowHue"] == 190
    assert final["SplitToningShadowSaturation"] == 15
    # Temperature: 5500 + 0.5*(9000-5500) = 7250 -> clamped to baseline+1500 = 7000
    assert final["Temperature"] == 7000


def test_swd_metric_drops_after_lookmatch_on_combined_grade(
    neutral_img: LoadedImage,
    tmp_path: Path,
) -> None:
    gt = {
        "Exposure2012": 0.45,
        "Contrast2012": 20,
        "Temperature": 6300,
        "Tint": 8,
        "SplitToningShadowHue": 195,
        "SplitToningShadowSaturation": 24,
        "Saturation": -18,
    }
    baseline = {"Temperature": 5500, "Tint": 0}
    ref_rgb = simulate_settings(neutral_img.rgb, gt, baseline=baseline)

    ref_path = save_rgb_image(ref_rgb, tmp_path / "ref.jpg")
    tgt_path = save_rgb_image(neutral_img.rgb, tmp_path / "target.jpg")

    t0 = time.perf_counter()
    res = analyze_paths(ref_path, tgt_path, baseline=baseline)
    elapsed = time.perf_counter() - t0

    assert elapsed < 3.0, f"Analysis took {elapsed:.2f}s (budget < 3.0s)"
    assert res["version"] == 1
    assert res["source"] == "pixel"
    assert 0.1 <= res["confidence"] <= 1.0
    # All emitted keys must exist in verified PARAM_SPECS
    for key in res["settings"]:
        assert key in PARAM_SPECS, f"Unverified key emitted: {key}"

    sim_rgb = simulate_settings(neutral_img.rgb, res["settings"], baseline=baseline)
    base_swd = compute_zone_swd(ref_rgb, neutral_img.rgb)
    res_swd = compute_zone_swd(ref_rgb, sim_rgb)
    drop = reduction_percent(base_swd.overall, res_swd.overall)

    assert drop >= 50.0, f"Expected >=50% SWD drop on synthetic grade, got {drop:.1f}%"


def test_cli_analyze_and_simulate_compare(neutral_img: LoadedImage, tmp_path: Path) -> None:
    gt = {"Exposure2012": 0.5, "SplitToningShadowHue": 190, "SplitToningShadowSaturation": 25, "Saturation": -20}
    ref_rgb = simulate_settings(neutral_img.rgb, gt)

    ref_path = save_rgb_image(ref_rgb, tmp_path / "ref.jpg")
    tgt_path = save_rgb_image(neutral_img.rgb, tmp_path / "target.jpg")
    res_json = tmp_path / "result.json"
    preview_jpg = tmp_path / "preview.jpg"
    compare_jpg = tmp_path / "compare.jpg"

    rc = cli_main(["analyze", "--ref", str(ref_path), "--target", str(tgt_path), "--out", str(res_json)])
    assert rc == 0
    data = json.loads(res_json.read_text(encoding="utf-8"))
    assert data["version"] == 1
    assert data["source"] == "pixel"
    assert isinstance(data["settings"], dict)
    assert isinstance(data["warnings"], list)

    rc_sim = cli_main(
        ["simulate", "--target", str(tgt_path), "--settings", str(res_json), "--out", str(preview_jpg)]
    )
    assert rc_sim == 0
    assert preview_jpg.is_file() and preview_jpg.stat().st_size > 1000

    rc_cmp = cli_main(
        [
            "simulate",
            "--target",
            str(tgt_path),
            "--settings",
            str(res_json),
            "--ref",
            str(ref_path),
            "--compare",
            "--out",
            str(compare_jpg),
        ]
    )
    assert rc_cmp == 0
    assert compare_jpg.is_file() and compare_jpg.stat().st_size > 1000


def test_cli_bad_input_returns_exit_code_2(tmp_path: Path) -> None:
    rc = cli_main(
        [
            "analyze",
            "--ref",
            str(tmp_path / "does_not_exist.jpg"),
            "--target",
            str(tmp_path / "also_missing.jpg"),
            "--out",
            str(tmp_path / "out.json"),
        ]
    )
    assert rc == config.EXIT_BAD_INPUT


def test_cli_version_command_writes_valid_json(tmp_path):
    out_path = tmp_path / "version.json"
    rc = cli_main(["version", "--out", str(out_path)])
    assert rc == config.EXIT_OK
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data["name"] == "LookMatch Engine"
    assert data["version"] == "1.5.0"
    assert data["schema_version"] == config.SCHEMA_VERSION
    assert data["presets_count"] == 10
