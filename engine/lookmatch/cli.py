"""Command-line interface for LookMatch (`analyze`, `apply-preset`, `list-presets`, `refine`, `simulate`, `export-preset`, `version`)."""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path
from typing import Any

from lookmatch import __version__, config
from lookmatch.idol_presets import PRESET_CATEGORIES, list_idol_presets
from lookmatch.io import ImageLoadError, load_image, save_rgb_image
from lookmatch.metrics import compute_zone_swd, reduction_percent
from lookmatch.pipeline import analyze_paths, refine_paths
from lookmatch.preset import write_xmp_preset
from lookmatch.scene_adapt import apply_idol_preset_paths
from lookmatch.simulate import make_before_after_image, make_comparison_image, simulate_settings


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
        if args.compare_out:
            ref_img = load_image(args.ref, long_edge=config.ANALYSIS_LONG_EDGE)
            tgt_img = load_image(args.target, long_edge=config.ANALYSIS_LONG_EDGE)
            sim_rgb = simulate_settings(tgt_img.rgb, result["settings"], baseline=baseline)
            base_swd = compute_zone_swd(ref_img, tgt_img)
            sim_swd = compute_zone_swd(ref_img, sim_rgb)
            zone_drop = round(reduction_percent(base_swd.overall, sim_swd.overall), 1)
            global_drop = round(reduction_percent(base_swd.global_lab, sim_swd.global_lab), 1)
            comp = make_comparison_image(
                ref_img.rgb,
                tgt_img.rgb,
                sim_rgb,
                labels=("Referensi", "Sebelum", f"Sesudah (Simulasi {zone_drop:+.1f}%)"),
                panel_height=int(args.compare_height),
            )
            save_rgb_image(comp, args.compare_out, quality=90)
            result.setdefault("meta", {})["metrics"] = {
                "base_zone_swd": round(base_swd.overall, 3),
                "sim_zone_swd": round(sim_swd.overall, 3),
                "zone_reduction_pct": zone_drop,
                "base_global_swd": round(base_swd.global_lab, 3),
                "sim_global_swd": round(sim_swd.global_lab, 3),
                "global_reduction_pct": global_drop,
            }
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


def _cmd_refine(args: argparse.Namespace) -> int:
    try:
        curr_payload = _load_json_dict(args.current, "current")
        current_settings = (
            curr_payload["settings"]
            if "settings" in curr_payload and isinstance(curr_payload["settings"], dict)
            else curr_payload
        )
        baseline = _load_json_dict(args.baseline, "baseline") if args.baseline else {}
        opts_raw = _load_json_dict(args.options, "options") if args.options else {}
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
        result = refine_paths(
            ref_path=args.ref,
            rendered_path=args.rendered,
            current_settings=current_settings,
            baseline=baseline,
            options=options,
            ref_cache_path=args.ref_cache,
            prev_swd=args.prev_swd,
        )
    except ImageLoadError as exc:
        print(f"Error input: {exc}", file=sys.stderr)
        return config.EXIT_BAD_INPUT
    except Exception as exc:
        print(f"Refinement closed-loop gagal: {exc}", file=sys.stderr)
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


def _cmd_apply_preset(args: argparse.Namespace) -> int:
    try:
        baseline = _load_json_dict(args.baseline, "baseline") if args.baseline else {}
        opts_raw = _load_json_dict(args.options, "options") if args.options else {}
        if "is_raw" not in opts_raw and baseline:
            if "fileFormat" in baseline:
                opts_raw["is_raw"] = str(baseline["fileFormat"]).upper() in ("RAW", "DNG")
            elif "IncrementalTemperature" in baseline and "Temperature" not in baseline:
                opts_raw["is_raw"] = False
        if "idol_skin_guard" not in opts_raw:
            opts_raw["idol_skin_guard"] = True
        options = config.AnalysisOptions.from_dict(opts_raw)
    except ImageLoadError as exc:
        print(f"Error input: {exc}", file=sys.stderr)
        return config.EXIT_BAD_INPUT

    try:
        result = apply_idol_preset_paths(
            preset_id=args.preset,
            target_path=args.target,
            baseline=baseline,
            options=options,
        )
        if args.compare_out:
            tgt_img = load_image(args.target, long_edge=config.ANALYSIS_LONG_EDGE)
            sim_rgb = simulate_settings(tgt_img.rgb, result["settings"], baseline=baseline)
            preset_label = str(result.get("meta", {}).get("preset_name", args.preset))
            comp = make_before_after_image(
                tgt_img.rgb,
                sim_rgb,
                labels=("Sebelum", f"Sesudah ({preset_label})"),
                panel_height=int(args.compare_height),
            )
            save_rgb_image(comp, args.compare_out, quality=90)
    except (ImageLoadError, ValueError) as exc:
        print(f"Error input: {exc}", file=sys.stderr)
        return config.EXIT_BAD_INPUT
    except Exception as exc:
        print(f"Penerapan preset Idol gagal: {exc}", file=sys.stderr)
        return config.EXIT_ANALYSIS_FAILED

    out_path = Path(args.out)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as exc:
        print(f"Gagal menulis output JSON ({out_path}): {exc}", file=sys.stderr)
        return config.EXIT_ANALYSIS_FAILED

    return config.EXIT_OK


def _cmd_list_presets(args: argparse.Namespace) -> int:
    presets = list_idol_presets(category=args.category)
    payload = {
        "version": config.SCHEMA_VERSION,
        "categories": [{"id": cid, "label": clabel} for cid, clabel in PRESET_CATEGORIES],
        "presets": [p.to_metadata_dict() for p in presets],
    }
    encoded = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(encoded, encoding="utf-8")
    else:
        print(encoded)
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


def _cmd_version(args: argparse.Namespace) -> int:
    payload = {
        "name": "LookMatch Engine",
        "version": __version__,
        "schema_version": config.SCHEMA_VERSION,
        "platform": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "presets_count": len(list_idol_presets()),
    }
    encoded = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out:
        out_path = Path(args.out)
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(encoded, encoding="utf-8")
        except Exception as exc:
            print(f"Gagal menulis output versi ({out_path}): {exc}", file=sys.stderr)
            return config.EXIT_ANALYSIS_FAILED
    if args.json:
        print(encoded)
    elif not args.out:
        print(f"LookMatch Engine v{__version__} ({payload['platform']} {payload['machine']})")
    return config.EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lookmatch",
        description="LookMatch computer vision engine for Adobe Lightroom Classic",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"LookMatch Engine v{__version__}",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="Estimasi slider Lightroom dari referensi ke target")
    p_analyze.add_argument("--ref", required=True, help="Path foto referensi (JPEG/PNG/WebP)")
    p_analyze.add_argument("--target", required=True, help="Path preview foto target")
    p_analyze.add_argument("--baseline", default=None, help="Opsional: JSON baseline develop settings target")
    p_analyze.add_argument("--options", default=None, help="Opsional: JSON opsi (strength, groups, skin_protect, use_xmp)")
    p_analyze.add_argument("--ref-cache", default=None, help="Opsional: path file cache .npz untuk statistik referensi (optimasi batch)")
    p_analyze.add_argument("--compare-out", default=None, help="Opsional: render strip perbandingan (ref | sebelum | sesudah) dalam 1 panggilan")
    p_analyze.add_argument("--compare-height", type=int, default=220, help="Tinggi panel strip --compare-out (default: 220 px)")
    p_analyze.add_argument("--out", required=True, help="Path file output result.json")
    p_analyze.set_defaults(func=_cmd_analyze)

    p_apply = sub.add_parser("apply-preset", help="Terapkan Preset Idol (Korea x JKT48) dengan Auto-Adaptasi Pencahayaan")
    p_apply.add_argument("--preset", required=True, help="ID preset Idol (mis. homma_porcelain, seoul_stage_clean)")
    p_apply.add_argument("--target", required=True, help="Path preview foto target")
    p_apply.add_argument("--baseline", default=None, help="Opsional: JSON baseline develop settings target")
    p_apply.add_argument("--options", default=None, help="Opsional: JSON opsi (strength, groups, auto_adapt, modifiers, skin_protect)")
    p_apply.add_argument("--compare-out", default=None, help="Opsional: render strip perbandingan (Sebelum | Sesudah)")
    p_apply.add_argument("--compare-height", type=int, default=200, help="Tinggi panel strip --compare-out (default: 200 px)")
    p_apply.add_argument("--out", required=True, help="Path file output result.json")
    p_apply.set_defaults(func=_cmd_apply_preset)

    p_list = sub.add_parser("list-presets", help="Tampilkan daftar katalog Preset Idol dalam format JSON")
    p_list.add_argument("--category", default="all", help="Filter kategori (all, low_light_stage, korean_homma_pastel, daylight_event)")
    p_list.add_argument("--out", default=None, help="Opsional: tulis daftar preset ke file JSON")
    p_list.set_defaults(func=_cmd_list_presets)

    p_refine = sub.add_parser("refine", help="Mode closed-loop (FR-15): koreksi kecil berdasarkan preview hasil render Lightroom")
    p_refine.add_argument("--ref", required=True, help="Path foto referensi (JPEG/PNG/WebP)")
    p_refine.add_argument("--rendered", required=True, help="Path preview foto hasil render Lightroom setelah apply")
    p_refine.add_argument("--current", required=True, help="Path JSON slider aktif saat ini (result.json atau dict slider)")
    p_refine.add_argument("--baseline", default=None, help="Opsional: JSON baseline develop settings awal sebelum LookMatch")
    p_refine.add_argument("--options", default=None, help="Opsional: JSON opsi (strength, groups, skin_protect)")
    p_refine.add_argument("--ref-cache", default=None, help="Opsional: path file cache .npz referensi")
    p_refine.add_argument("--prev-swd", type=float, default=None, help="Opsional: SWD iterasi sebelumnya untuk pengecekan konvergensi")
    p_refine.add_argument("--out", required=True, help="Path file output refine_result.json")
    p_refine.set_defaults(func=_cmd_refine)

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

    p_ver = sub.add_parser("version", help="Tampilkan informasi versi dan kesehatan engine (Plugin Manager)")
    p_ver.add_argument("--json", action="store_true", help="Cetak informasi versi dalam format JSON ke stdout")
    p_ver.add_argument("--out", default=None, help="Opsional: tulis informasi versi JSON ke file")
    p_ver.set_defaults(func=_cmd_version)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
