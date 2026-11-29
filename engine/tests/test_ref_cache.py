"""Tests for `--ref-cache` batch optimization in LookMatch engine."""

from __future__ import annotations

import json
from pathlib import Path

from lookmatch.cli import main as cli_main
from lookmatch.io import LoadedImage, save_rgb_image
from lookmatch.pipeline import analyze_paths
from lookmatch.simulate import simulate_settings


def test_ref_cache_produces_identical_results_and_handles_xmp_fallback(
    neutral_img: LoadedImage,
    tmp_path: Path,
) -> None:
    gt = {
        "Exposure2012": 0.4,
        "Contrast2012": 18,
        "Temperature": 6100,
        "Tint": 6,
        "SplitToningShadowHue": 200,
        "SplitToningShadowSaturation": 22,
        "Saturation": -15,
    }
    baseline = {"Temperature": 5500, "Tint": 0}
    ref_rgb = simulate_settings(neutral_img.rgb, gt, baseline=baseline)

    ref_path = save_rgb_image(ref_rgb, tmp_path / "ref with space.jpg")
    tgt_path = save_rgb_image(neutral_img.rgb, tmp_path / "target with space.jpg")
    cache_path = tmp_path / "ref_cache.npz"

    res_uncached = analyze_paths(ref_path, tgt_path, baseline=baseline)
    res_first = analyze_paths(ref_path, tgt_path, baseline=baseline, ref_cache_path=cache_path)
    assert cache_path.is_file()
    res_second = analyze_paths(ref_path, tgt_path, baseline=baseline, ref_cache_path=cache_path)

    assert res_first == res_uncached
    assert res_second == res_uncached


def test_cli_ref_cache_end_to_end_and_corrupt_cache_recovery(
    neutral_img: LoadedImage,
    tmp_path: Path,
) -> None:
    ref_path = save_rgb_image(neutral_img.rgb, tmp_path / "ref.jpg")
    tgt_path = save_rgb_image(neutral_img.rgb, tmp_path / "tgt.jpg")
    cache_path = tmp_path / "ref_cache.npz"
    out1 = tmp_path / "out1.json"
    out2 = tmp_path / "out2.json"

    # Seed a corrupt cache file to verify graceful rebuild
    cache_path.write_bytes(b"not-a-valid-npz")

    rc1 = cli_main(
        ["analyze", "--ref", str(ref_path), "--target", str(tgt_path), "--ref-cache", str(cache_path), "--out", str(out1)]
    )
    assert rc1 == 0
    rc2 = cli_main(
        ["analyze", "--ref", str(ref_path), "--target", str(tgt_path), "--ref-cache", str(cache_path), "--out", str(out2)]
    )
    assert rc2 == 0

    d1 = json.loads(out1.read_text(encoding="utf-8"))
    d2 = json.loads(out2.read_text(encoding="utf-8"))
    assert d1 == d2
