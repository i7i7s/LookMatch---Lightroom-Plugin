#!/usr/bin/env python3
"""Batch evaluation script for LookMatch pairs (Task 7).

Runs every pair inside `tests/fixtures/pairs/*/` (`ref.*` and `target.*`),
computes per-zone Sliced Wasserstein Distance (baseline vs LookMatch result),
prints a summary table, and writes comparison strips + a combined grid image
to `tests/output/`.

Pass `--synthetic` to generate and evaluate 5 synthetic cross-scene look pairs
in `tests/fixtures/synthetic_pairs/` while waiting for real user photo pairs.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from lookmatch import config
from lookmatch.io import load_image, save_rgb_image, hsv_deg_to_rgb
from lookmatch.metrics import compute_zone_swd, reduction_percent
from lookmatch.pipeline import analyze_paths
from lookmatch.simulate import make_comparison_image, simulate_settings

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PAIRS_DIR = REPO_ROOT / "tests" / "fixtures" / "pairs"
DEFAULT_SYNTHETIC_DIR = REPO_ROOT / "tests" / "fixtures" / "synthetic_pairs"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "tests" / "output"


def _find_image_by_stem(folder: Path, stem: str) -> Path | None:
    for ext in config.SUPPORTED_IMAGE_EXTS:
        candidate = folder / f"{stem}{ext}"
        if candidate.is_file():
            return candidate
    return None


def _make_scene(seed: int, style: str, width: int = 480, height: int = 320) -> np.ndarray:
    """Create procedural photo-like synthetic test scenes with distinct content."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    ny = yy / max(1, height - 1)
    nx = xx / max(1, width - 1)

    img = np.zeros((height, width, 3), dtype=np.float32)

    if style == "landscape":
        # Sky gradient + horizon neutral clouds + mountains + meadow
        sky_r = 0.25 + 0.55 * (1.0 - np.clip(ny * 2.2, 0, 1))
        sky_g = 0.45 + 0.42 * (1.0 - np.clip(ny * 2.2, 0, 1))
        sky_b = 0.80 + 0.15 * (1.0 - np.clip(ny * 2.2, 0, 1))
        img[:, :, 0] = sky_r
        img[:, :, 1] = sky_g
        img[:, :, 2] = sky_b

        # Neutral cloud band
        cloud = np.exp(-((ny - 0.22) ** 2) / 0.008) * (0.5 + 0.5 * np.sin(nx * 9.0 + seed))
        img = img * (1.0 - 0.65 * cloud[..., None]) + 0.90 * (0.65 * cloud[..., None])

        # Distant gray mountain ridge
        ridge_y = 0.48 + 0.08 * np.sin(nx * 5.0 + seed) + 0.04 * np.cos(nx * 13.0)
        mtn = ny >= ridge_y
        mtn_val = np.clip(0.22 + 0.30 * (ny - ridge_y) * 2.5, 0.12, 0.45)
        img[mtn] = np.stack([mtn_val[mtn] * 0.95, mtn_val[mtn], mtn_val[mtn] * 1.05], axis=-1)

        # Foreground foliage + stone road (neutral)
        fg = ny >= 0.64
        grass = np.stack(
            [
                np.clip(0.18 + 0.12 * nx, 0, 1),
                np.clip(0.45 + 0.18 * (1 - ny), 0, 1),
                np.clip(0.16 + 0.08 * nx, 0, 1),
            ],
            axis=-1,
        )
        img[fg] = grass[fg]
        road = fg & (np.abs(nx - 0.5) < (0.06 + 0.22 * (ny - 0.64)))
        road_g = np.clip(0.18 + 0.55 * (1.0 - ny), 0.08, 0.62)
        img[road] = np.repeat(road_g[road, None], 3, axis=-1)

    elif style == "street":
        # Architectural neutral concrete + dark shadows + warm signage + blue windows
        wall = np.clip(0.10 + 0.78 * nx, 0.06, 0.92)
        img[:, :, :] = wall[:, :, None]
        # Dark shadow alley on left
        alley = nx < 0.28
        img[alley] = np.clip(0.05 + 0.18 * ny[alley, None], 0.04, 0.25)
        # Bright sky strip on top
        sky = ny < 0.25
        img[sky] = np.stack(
            [
                np.full(sky.sum(), 0.78, dtype=np.float32),
                np.full(sky.sum(), 0.84, dtype=np.float32),
                np.full(sky.sum(), 0.92, dtype=np.float32),
            ],
            axis=-1,
        )
        # Colored shop signs (red, orange, aqua)
        img[140:210, 150:230] = [0.80, 0.24, 0.18]
        img[140:210, 250:330] = [0.16, 0.65, 0.68]
        img[140:210, 350:430] = [0.85, 0.58, 0.20]

    else:
        # Balanced studio + color checker + subtle skin portrait silhouette
        gx = np.linspace(0.05, 0.95, width, dtype=np.float32)
        img[: height // 2] = gx[None, :, None]
        hues = [0, 30, 60, 120, 180, 240, 275, 315]
        cw = width // len(hues)
        for i, h_deg in enumerate(hues):
            x0, x1 = i * cw, (width if i == len(hues) - 1 else (i + 1) * cw)
            h_arr = np.full((height - height // 2, x1 - x0), h_deg, dtype=np.float32)
            s_arr = np.full_like(h_arr, 0.55)
            v_arr = np.linspace(0.35, 0.85, height - height // 2, dtype=np.float32)[:, None] * np.ones((1, x1 - x0), dtype=np.float32)
            img[height // 2 :, x0:x1] = hsv_deg_to_rgb(h_arr, s_arr, v_arr)
        # Skin oval
        oval = (((nx - 0.78) / 0.13) ** 2 + ((ny - 0.26) / 0.18) ** 2) <= 1.0
        img[oval] = [0.82, 0.63, 0.51]

    # Subtle realistic micro-texture
    noise = rng.normal(0.0, 0.012, size=img.shape).astype(np.float32)
    return np.clip(img + noise, 0.0, 1.0)


def generate_synthetic_pairs(base_dir: Path) -> Path:
    """Create 5 cross-scene synthetic pairs (different scenes, known color grades)."""
    grades: list[tuple[str, str, str, dict[str, Any]]] = [
        (
            "01_teal_orange_cinema",
            "street",
            "landscape",
            {
                "Exposure2012": -0.25,
                "Contrast2012": 22,
                "Temperature": 5900,
                "SplitToningShadowHue": 195,
                "SplitToningShadowSaturation": 26,
                "SplitToningHighlightHue": 38,
                "SplitToningHighlightSaturation": 20,
                "Saturation": -12,
            },
        ),
        (
            "02_moody_matte_film",
            "landscape",
            "street",
            {
                "Exposure2012": -0.35,
                "Contrast2012": -10,
                "ToneCurvePV2012": [0, 26, 64, 70, 128, 124, 192, 180, 255, 228],
                "SplitToningShadowHue": 160,
                "SplitToningShadowSaturation": 18,
                "Saturation": -25,
            },
        ),
        (
            "03_warm_golden_hour",
            "studio",
            "landscape",
            {
                "Exposure2012": 0.40,
                "Temperature": 6600,
                "Tint": 8,
                "SplitToningHighlightHue": 45,
                "SplitToningHighlightSaturation": 24,
                "Vibrance": 20,
            },
        ),
        (
            "04_cool_nordic_minimal",
            "landscape",
            "studio",
            {
                "Exposure2012": 0.25,
                "Contrast2012": -15,
                "Temperature": 4600,
                "Tint": -6,
                "SplitToningShadowHue": 215,
                "SplitToningShadowSaturation": 20,
                "Saturation": -28,
            },
        ),
        (
            "05_high_contrast_punch",
            "street",
            "studio",
            {
                "Exposure2012": 0.15,
                "Contrast2012": 32,
                "SplitToningShadowHue": 225,
                "SplitToningShadowSaturation": 18,
                "Saturation": 18,
                "HueAdjustmentBlue": -20,
            },
        ),
    ]

    baseline = {"Temperature": 5500, "Tint": 0}
    for idx, (name, ref_style, tgt_style, grade) in enumerate(grades):
        pair_dir = base_dir / name
        pair_dir.mkdir(parents=True, exist_ok=True)
        # Note: ref and target have DIFFERENT scene content to test transferable grading!
        ref_base = _make_scene(seed=100 + idx, style=ref_style)
        tgt_base = _make_scene(seed=200 + idx, style=tgt_style)
        ref_graded = simulate_settings(ref_base, grade, baseline=baseline)

        save_rgb_image(ref_graded, pair_dir / "ref.jpg")
        save_rgb_image(tgt_base, pair_dir / "target.jpg")
        (pair_dir / "baseline.json").write_text(json.dumps(baseline, indent=2), encoding="utf-8")

    return base_dir


def build_overview_grid(strip_paths: list[tuple[str, Path, float]], out_path: Path) -> Path | None:
    """Stack per-pair comparison strips vertically into one overview grid image."""
    if not strip_paths:
        return None

    loaded: list[tuple[str, Image.Image, float]] = []
    max_w = 0
    for name, path, drop in strip_paths:
        im = Image.open(path).convert("RGB")
        loaded.append((name, im, drop))
        max_w = max(max_w, im.width)

    banner_h = 28
    pad = 12
    total_h = sum(im.height + banner_h + pad for _, im, _ in loaded) + pad
    canvas = Image.new("RGB", (max_w + pad * 2, total_h), color=(16, 16, 20))
    draw = ImageDraw.Draw(canvas)

    y = pad
    for name, im, drop in loaded:
        title = f"{name}   |   SWD Reduction: {drop:+.1f}%"
        draw.text((pad + 4, y + 6), title, fill=(220, 235, 255))
        canvas.paste(im, (pad, y + banner_h))
        y += im.height + banner_h + pad

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)
    return out_path


def evaluate_pairs(pairs_dir: Path, out_dir: Path) -> list[dict[str, Any]]:
    """Run LookMatch evaluation across all subdirectories in `pairs_dir`."""
    if not pairs_dir.is_dir():
        return []

    pair_folders = sorted(p for p in pairs_dir.iterdir() if p.is_dir())
    records: list[dict[str, Any]] = []
    strip_entries: list[tuple[str, Path, float]] = []
    out_dir.mkdir(parents=True, exist_ok=True)

    for folder in pair_folders:
        ref_path = _find_image_by_stem(folder, "ref")
        tgt_path = _find_image_by_stem(folder, "target")
        if ref_path is None or tgt_path is None:
            continue

        baseline_path = folder / "baseline.json"
        options_path = folder / "options.json"
        baseline = json.loads(baseline_path.read_text(encoding="utf-8-sig")) if baseline_path.is_file() else {}
        opts_raw = json.loads(options_path.read_text(encoding="utf-8-sig")) if options_path.is_file() else {}
        options = config.AnalysisOptions.from_dict(opts_raw)

        t0 = time.perf_counter()
        res = analyze_paths(ref_path, tgt_path, baseline=baseline, options=options)
        elapsed_s = time.perf_counter() - t0

        ref_img = load_image(ref_path, long_edge=config.ANALYSIS_LONG_EDGE)
        tgt_img = load_image(tgt_path, long_edge=config.ANALYSIS_LONG_EDGE)
        sim_rgb = simulate_settings(tgt_img.rgb, res["settings"], baseline=baseline)

        base_swd = compute_zone_swd(ref_img, tgt_img)
        res_swd = compute_zone_swd(ref_img, sim_rgb)
        drop_overall = reduction_percent(base_swd.overall, res_swd.overall)
        drop_global = reduction_percent(base_swd.global_lab, res_swd.global_lab)

        comp = make_comparison_image(
            ref_img.rgb,
            tgt_img.rgb,
            sim_rgb,
            labels=("Reference", "Target (Before)", f"LookMatch ({drop_overall:+.1f}% SWD)"),
        )
        strip_path = save_rgb_image(comp, out_dir / f"{folder.name}_compare.jpg")
        (out_dir / f"{folder.name}_result.json").write_text(
            json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        strip_entries.append((folder.name, strip_path, drop_overall))

        records.append(
            {
                "pair": folder.name,
                "source": res["source"],
                "confidence": res["confidence"],
                "elapsed_s": round(elapsed_s, 3),
                "baseline_swd": base_swd.to_dict(),
                "result_swd": res_swd.to_dict(),
                "reduction_pct": round(drop_overall, 2),
                "global_reduction_pct": round(drop_global, 2),
                "warnings": res["warnings"],
                "compare_image": str(strip_path),
            }
        )

    if strip_entries:
        build_overview_grid(strip_entries, out_dir / "eval_grid.jpg")
        (out_dir / "eval_report.json").write_text(
            json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    return records


def print_summary_table(records: list[dict[str, Any]]) -> None:
    header = (
        f"{'Pair':<26} | {'Base SWD':>8} | {'Res SWD':>8} | {'Drop %':>8} | "
        f"{'Global %':>8} | {'Conf':>5} | {'Time':>6} | {'Src':<5}"
    )
    sep = "-" * len(header)
    print(header)
    print(sep)
    for r in records:
        print(
            f"{r['pair']:<26} | "
            f"{r['baseline_swd']['overall']:>8.2f} | "
            f"{r['result_swd']['overall']:>8.2f} | "
            f"{r['reduction_pct']:>+7.1f}% | "
            f"{r['global_reduction_pct']:>+7.1f}% | "
            f"{r['confidence']:>5.2f} | "
            f"{r['elapsed_s']:>5.2f}s | "
            f"{r['source']:<5}"
        )
    print(sep)
    if records:
        avg_drop = float(np.mean([r["reduction_pct"] for r in records]))
        avg_time = float(np.mean([r["elapsed_s"] for r in records]))
        print(f"Average per-zone SWD reduction: {avg_drop:+.1f}%   |   Average runtime: {avg_time:.2f}s/pair")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate LookMatch on fixture pairs")
    parser.add_argument("--pairs-dir", type=Path, default=DEFAULT_PAIRS_DIR, help="Folder containing pair subfolders")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Output folder for comparison grids")
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="Generate and evaluate 5 synthetic cross-scene pairs in tests/fixtures/synthetic_pairs/",
    )
    args = parser.parse_args(argv)

    pairs_dir = args.pairs_dir
    out_dir = args.out_dir
    if args.synthetic:
        pairs_dir = generate_synthetic_pairs(DEFAULT_SYNTHETIC_DIR)
        out_dir = DEFAULT_OUTPUT_DIR / "synthetic"

    records = evaluate_pairs(pairs_dir, out_dir)
    if not records:
        print(
            f"Tidak ada pasangan ditemukan di {pairs_dir}.\n"
            "Isi minimal 5 folder pasangan (masing-masing berisi ref.jpg dan target.jpg),\n"
            "atau jalankan dengan flag `--synthetic` untuk uji pada pasangan sintetis."
        )
        return 1

    print_summary_table(records)
    print(f"\nGrid perbandingan tersimpan di: {out_dir / 'eval_grid.jpg'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
