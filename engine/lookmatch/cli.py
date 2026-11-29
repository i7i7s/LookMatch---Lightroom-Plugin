"""Command-line interface for LookMatch (`lookmatch analyze` and `lookmatch simulate`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from lookmatch import config
from lookmatch.io import ImageLoadError, load_image, save_rgb_image
from lookmatch.pipeline import analyze_paths
from lookmatch.preset import write_xmp_preset
from lookmatch.simulate import make_comparison_image, simulate_settings


def _load_json_dict(path: str | Path, label: str) -> dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise ImageLoadError(f"File {label} tidak ditemukan: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        raise ImageLoadError(f"File {label} bukan JSON valid ({p}): {exc}") from exc
    if not isinstance(data, dict):
        raise ImageLoadError(f"Isi file {label} harus berupa JSON object: {p}")
    return data


def _cmd_analyze(args: argparse.Namespace) -> int:
    try:
        baseline = _load_json_dict(args.baseline, "baseline") if args.baseline else {}
        opts_raw = _load_json_dict(args.options, "options") if args.options else {}
        # Infer is_raw from baseline if caller did not explicitly specify in options
        if "is_raw" not in opts_raw and baseline:
            if "fileFormat" in baseline:
                opts_raw["is_raw"] = str(baseline["fileFormat"]).upper() in ("RAW", "DNG")
            elif "IncrementalTemperature" in baseline and "Temperature" not in baseline:
                opts_raw["is_raw"] = False
        options = config.AnalysisOptions.from_dict(opts_raw)
    except ImageLoadError as exc:
        print(f"Error input: {exc}", file=sys.stderr)
        return config.EXIT_BAD_INPUT

    try:
        result = analyze_paths(
            ref_path=args.ref,
            target_path=args.target,
            baseline=baseline,
            options=options,
            ref_cache_path=args.ref_cache,
        )
    except ImageLoadError as exc:
        print(f"Error input: {exc}", file=sys.stderr)
        return config.EXIT_BAD_INPUT
    except Exception as exc:
        print(f"Analisis gagal: {exc}", file=sys.stderr)
        return config.EXIT_ANALYSIS_FAILED

    out_path = Path(args.out)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as exc:
        print(f"Gagal menulis output JSON ({out_path}): {exc}", file=sys.stderr)
        return config.EXIT_ANALYSIS_FAILED

    return config.EXIT_OK


def _cmd_simulate(args: argparse.Namespace) -> int:
    try:
        payload = _load_json_dict(args.settings, "settings")
        settings = payload["settings"] if "settings" in payload and isinstance(payload["settings"], dict) else payload
        baseline = _load_json_dict(args.baseline, "baseline") if args.baseline else {}

        long_edge = args.long_edge if args.long_edge and args.long_edge > 0 else None
        target_img = load_image(args.target, long_edge=long_edge)

        if args.compare and not args.ref:
            raise ImageLoadError("Opsi --compare memerlukan --ref <file_referensi>")
        ref_img = load_image(args.ref, long_edge=long_edge) if args.compare else None
    except ImageLoadError as exc:
        print(f"Error input: {exc}", file=sys.stderr)
        return config.EXIT_BAD_INPUT

    try:
        simulated_rgb = simulate_settings(target_img.rgb, settings, baseline=baseline)
        if args.compare and ref_img is not None:
            comp = make_comparison_image(ref_img.rgb, target_img.rgb, simulated_rgb)
            save_rgb_image(comp, args.out)
        else:
            save_rgb_image(simulated_rgb, args.out)
    except Exception as exc:
        print(f"Simulasi gagal: {exc}", file=sys.stderr)
        return config.EXIT_ANALYSIS_FAILED

    return config.EXIT_OK


def _cmd_export_preset(args: argparse.Namespace) -> int:
    try:
        payload = _load_json_dict(args.settings, "settings")
        settings = payload["settings"] if "settings" in payload and isinstance(payload["settings"], dict) else payload
        out_path, dropped = write_xmp_preset(
            settings=settings,
            name=args.name,
            out_path=args.out,
            group=args.group,
            force=args.force,
        )
    except (ImageLoadError, ValueError, OSError) as exc:
        print(f"Error preset: {exc}", file=sys.stderr)
        return config.EXIT_BAD_INPUT
    except Exception as exc:
        print(f"Gagal membuat preset XMP: {exc}", file=sys.stderr)
        return config.EXIT_ANALYSIS_FAILED

    if dropped:
        print(f"Peringatan: key non-LookMatch dilewati: {', '.join(dropped)}", file=sys.stderr)
    print(str(out_path))
    return config.EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lookmatch",
        description="LookMatch computer vision engine for Adobe Lightroom Classic",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="Estimasi slider Lightroom dari referensi ke target")
    p_analyze.add_argument("--ref", required=True, help="Path foto referensi (JPEG/PNG/WebP)")
    p_analyze.add_argument("--target", required=True, help="Path preview foto target")
    p_analyze.add_argument("--baseline", default=None, help="Opsional: JSON baseline develop settings target")
    p_analyze.add_argument("--options", default=None, help="Opsional: JSON opsi (strength, groups, skin_protect, use_xmp)")
    p_analyze.add_argument("--ref-cache", default=None, help="Opsional: path file cache .npz untuk statistik referensi (optimasi batch)")
    p_analyze.add_argument("--out", required=True, help="Path file output result.json")
    p_analyze.set_defaults(func=_cmd_analyze)

    p_sim = sub.add_parser("simulate", help="Render preview simulasi dari result.json ke foto target")
    p_sim.add_argument("--target", required=True, help="Path foto target")
    p_sim.add_argument("--settings", required=True, help="Path result.json atau JSON slider")
    p_sim.add_argument("--baseline", default=None, help="Opsional: JSON baseline develop settings target")
    p_sim.add_argument("--out", required=True, help="Path output preview image (.jpg/.png)")
    p_sim.add_argument("--compare", action="store_true", help="Buat gambar berdampingan (ref | target | hasil)")
    p_sim.add_argument("--ref", default=None, help="Path foto referensi (wajib jika --compare)")
    p_sim.add_argument("--long-edge", type=int, default=768, help="Sisi panjang maksimum output (0 = resolusi asli)")
    p_sim.set_defaults(func=_cmd_simulate)

    p_preset = sub.add_parser("export-preset", help="Simpan hasil slider LookMatch sebagai Develop Preset .xmp")
    p_preset.add_argument("--settings", required=True, help="Path result.json atau JSON slider LookMatch")
    p_preset.add_argument("--name", required=True, help="Nama Develop Preset di Lightroom Classic")
    p_preset.add_argument("--group", default="LookMatch", help="Nama folder/grup preset (default: LookMatch)")
    p_preset.add_argument("--out", required=True, help="Path output file .xmp")
    p_preset.add_argument("--force", action="store_true", help="Izinkan menimpa preset .xmp non-sidecar yang sudah ada")
    p_preset.set_defaults(func=_cmd_export_preset)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
