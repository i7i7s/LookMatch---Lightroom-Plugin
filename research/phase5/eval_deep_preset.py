"""Fase 5A: evaluasi Deep Preset pretrained vs LookMatch v1.0 pada 10 pasangan uji.

Jalankan dari root repo:
    research/phase5/.venv/Scripts/python.exe -I research/phase5/eval_deep_preset.py

Yang diukur per pasangan (simulator LookMatch, metrik sama dengan Fase 4):
  base      : target tanpa edit
  v1        : estimator heuristik v1
  v1+opt    : v1 + optimizer SWD (pipeline v1.0, tanpa closed-loop)
  dp        : preset Deep Preset (woPPL) yang dipetakan ke parameter LookMatch
  dp+opt    : preset Deep Preset sebagai inisialisasi optimizer Fase 4 (rencana 5B langkah 7)
  dp_img    : gambar hasil stylize Deep Preset (wPPL) langsung, tanpa slider (batas atas jaringan)

Catatan lisensi: Deep Preset hanya untuk non-komersial/riset. Bobotnya tidak boleh
masuk ke build LookMatch (MIT). Skrip ini hanya untuk evaluasi riset.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
DP_DIR = HERE / "third_party" / "deep_preset"
sys.path.insert(0, str(REPO / "engine"))
sys.path.insert(1, str(DP_DIR))

from lookmatch import config  # noqa: E402
from lookmatch.estimators.hsl import estimate_hsl  # noqa: E402
from lookmatch.estimators.skin import detect_skin_mask  # noqa: E402
from lookmatch.io import from_rgb_array, load_image  # noqa: E402
from lookmatch.metrics import compute_zone_swd, reduction_percent  # noqa: E402
from lookmatch.optimizer import optimize_from_v1  # noqa: E402
from lookmatch.params import PARAM_SPECS, finalize_settings  # noqa: E402
from lookmatch.pipeline import analyze_images  # noqa: E402
from lookmatch.simulate import simulate_settings  # noqa: E402

from networks.network import PRESET_PREDICTION_IMG_SIZE, get_model  # noqa: E402

# Parameter Deep Preset yang dilarang disentuh LookMatch (develop-params.md §3: Detail & NR).
FORBIDDEN = {
    "Sharpness", "SharpenDetail", "SharpenEdgeMasking", "SharpenRadius",
    "LuminanceSmoothing", "LuminanceNoiseReductionDetail", "LuminanceNoiseReductionContrast",
    "ColorNoiseReduction", "ColorNoiseReductionDetail", "ColorNoiseReductionSmoothness",
}
# Parameter yang ada di daftar terverifikasi tapi tidak dimodelkan simulator v1.0.
NOT_SIMULATED = {
    "Clarity2012", "Dehaze", "Texture",
    "ParametricShadows", "ParametricDarks", "ParametricLights", "ParametricHighlights",
    "ParametricShadowSplit", "ParametricMidtoneSplit", "ParametricHighlightSplit",
    "RedHue", "RedSaturation", "GreenHue", "GreenSaturation", "BlueHue", "BlueSaturation",
    "ShadowTint", "GrainFrequency",
}


class DeepPresetCPU:
    """Pemuat Deep Preset di CPU dengan torch.load aman (weights_only)."""

    def __init__(self, ckpt_path: Path) -> None:
        import argparse as _ap

        torch.serialization.add_safe_globals([_ap.Namespace])
        ckpt = torch.load(str(ckpt_path), map_location="cpu", weights_only=True)
        self.opts = ckpt["opts"]
        self.net = get_model(self.opts.g_net)(self.opts)
        self.net.load_state_dict(ckpt["G"])
        self.net.eval()
        base = json.loads((DP_DIR / "data" / "base_presets.json").read_text())
        self.keys: list[str] = base["keys"]
        self.p_default: dict[str, Any] = base["p_default"]
        self.vmin = np.array([base["min"][k] for k in self.keys], dtype=np.float64)
        self.vmax = np.array([base["max"][k] for k in self.keys], dtype=np.float64)

    @staticmethod
    def _to_tensor(pil: Image.Image) -> torch.Tensor:
        arr = np.asarray(pil.convert("RGB"), dtype=np.float32) / 255.0
        arr = (arr - 0.5) / 0.5
        return torch.from_numpy(arr.transpose(2, 0, 1)).unsqueeze(0)

    def predict(self, content: Path, style: Path, preset_only: bool = True):
        size = PRESET_PREDICTION_IMG_SIZE
        c = self._to_tensor(Image.open(content).resize(size, Image.BICUBIC))
        s = self._to_tensor(Image.open(style).resize(size, Image.BICUBIC))
        with torch.no_grad():
            t0 = time.perf_counter()
            img_out, p_vec, _ = self.net.stylize(c, s, True, preset_only=preset_only)
            dt = time.perf_counter() - t0
        p = p_vec[0].numpy().astype(np.float64)
        vals = (p + 1.0) / 2.0 * (self.vmax - self.vmin) + self.vmin
        preset = {k: float(v) for k, v in zip(self.keys, vals)}
        img = None
        if img_out is not None:
            img = ((img_out[0].clamp(-1, 1).numpy().transpose(1, 2, 0) + 1.0) / 2.0).astype(np.float32)
        return preset, img, dt


def map_dp_to_lookmatch(dp: dict[str, float], baseline: dict[str, Any]) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """Petakan 69 output Deep Preset ke nama di develop-params.md.

    Mengembalikan (settings, laporan) dengan laporan berisi key per kategori.
    """
    report: dict[str, list[str]] = {"cocok": [], "dikonversi": [], "dibuang_nontujuan": [], "tidak_disimulasikan": [], "tidak_dikenal": []}
    out: dict[str, Any] = {}
    is_raw = "Temperature" in baseline or str(baseline.get("fileFormat", "")).upper() in {"RAW", "DNG"}
    for k, v in dp.items():
        if k in FORBIDDEN:
            report["dibuang_nontujuan"].append(k)
            continue
        if k in ("IncrementalTemperature", "IncrementalTint"):
            continue
        if k not in PARAM_SPECS:
            report["tidak_dikenal"].append(k)
            continue
        if k in NOT_SIMULATED:
            report["tidak_disimulasikan"].append(k)
        else:
            report["cocok"].append(k)
        if k == "Exposure2012":
            out[k] = round(v, 2)
        elif k in ("SplitToningShadowHue", "SplitToningHighlightHue"):
            out[k] = int(round(v)) % 360
        else:
            out[k] = int(round(v))

    inc_t, inc_tint = dp["IncrementalTemperature"], dp["IncrementalTint"]
    if is_raw:
        # Incremental (non-RAW) -> Kelvin/Tint absolut lewat ruang Lab yang sama dengan simulator.
        base_t = float(baseline.get("Temperature", config.WB_DEFAULT_BASELINE_TEMP))
        base_tint = float(baseline.get("Tint", config.WB_DEFAULT_BASELINE_TINT))
        delta_b = inc_t / config.WB_INC_TEMP_PER_LAB_B
        delta_a = inc_tint / config.WB_INC_TINT_PER_LAB_A
        mired = 1_000_000.0 / base_t - delta_b * config.WB_MIRED_PER_LAB_B
        out["Temperature"] = int(round(min(50000.0, max(2000.0, 1_000_000.0 / max(mired, 20.0)))))
        out["Tint"] = int(round(base_tint + delta_a * config.WB_TINT_PER_LAB_A))
        report["dikonversi"] += ["IncrementalTemperature->Temperature", "IncrementalTint->Tint"]
    else:
        out["IncrementalTemperature"] = int(round(inc_t))
        out["IncrementalTint"] = int(round(inc_tint))
        report["cocok"] += ["IncrementalTemperature", "IncrementalTint"]
    return out, report


def _pairs() -> list[tuple[str, Path, Path, dict[str, Any]]]:
    rows = []
    for split, d in (("real", REPO / "tests/fixtures/pairs"), ("synth", REPO / "tests/fixtures/synthetic_pairs")):
        for p in sorted(x for x in d.iterdir() if x.is_dir()):
            ref = next(p.glob("ref.*"))
            tgt = next(p.glob("target.*"))
            bfile = p / "baseline.json"
            base = json.loads(bfile.read_text(encoding="utf-8-sig")) if bfile.exists() else {}
            rows.append((f"{split}/{p.name}", ref, tgt, base))
    return rows


def _drops(base_m, m) -> tuple[float, float]:
    return round(reduction_percent(base_m.overall, m.overall), 1), round(reduction_percent(base_m.global_lab, m.global_lab), 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "output"))
    args = ap.parse_args()
    out_dir = Path(args.out)
    (out_dir / "presets").mkdir(parents=True, exist_ok=True)

    torch.set_num_threads(max(1, torch.get_num_threads()))
    dp_p = DeepPresetCPU(HERE / "models" / "dp_woPPL.pth.tar")
    wppl_path = HERE / "models" / "dp_wPPL.pth.tar"
    dp_s = DeepPresetCPU(wppl_path) if wppl_path.exists() else None

    rows = []
    mapping_report = None
    for name, ref_p, tgt_p, base in _pairs():
        ref = load_image(ref_p)
        tgt = load_image(tgt_p)
        base_m = compute_zone_swd(ref, tgt)
        opts = config.AnalysisOptions.from_dict({"optimize": False, "skin_protect": "auto"})
        opts_opt = config.AnalysisOptions.from_dict({"optimize": True, "skin_protect": "auto"})

        t0 = time.perf_counter()
        v1 = analyze_images(ref, tgt, baseline=base, options=opts)
        t_v1 = time.perf_counter() - t0
        t0 = time.perf_counter()
        v1o = analyze_images(ref, tgt, baseline=base, options=opts_opt)
        t_v1o = time.perf_counter() - t0
        m_v1 = compute_zone_swd(ref, simulate_settings(tgt.rgb, v1["settings"], baseline=base))
        m_v1o = compute_zone_swd(ref, simulate_settings(tgt.rgb, v1o["settings"], baseline=base))

        # Deep Preset (woPPL): preset saja
        dp_raw, _, t_dp = dp_p.predict(tgt_p, ref_p, preset_only=True)
        dp_settings, rep = map_dp_to_lookmatch(dp_raw, base)
        mapping_report = mapping_report or rep
        dp_final, _ = finalize_settings(dp_settings, baseline=base, options=opts, source="pixel")
        m_dp = compute_zone_swd(ref, simulate_settings(tgt.rgb, dp_final, baseline=base))

        # Deep Preset sebagai inisialisasi optimizer Fase 4
        skin = detect_skin_mask(tgt.rgb)
        skin_on = skin.has_significant_skin
        _, hsl_diag = estimate_hsl(ref, tgt)
        t0 = time.perf_counter()
        opt = optimize_from_v1(
            ref_img=ref, target_img=tgt, v1_raw_settings=dp_settings, baseline=base, options=opts_opt,
            ref_skin_mask=detect_skin_mask(ref.rgb).mask if skin_on else None,
            target_skin_mask=skin.mask if skin_on else None,
            skin_protect_active=skin_on, active_hsl_bands=set(hsl_diag.get("matched_bands", [])),
        )
        t_dpo = time.perf_counter() - t0
        dpo_final, _ = finalize_settings(opt.settings, baseline=base, options=opts_opt, source="pixel", effective_skin_protect=skin_on)
        m_dpo = compute_zone_swd(ref, simulate_settings(tgt.rgb, dpo_final, baseline=base))

        rec = {
            "pair": name,
            "base_zone": round(base_m.overall, 2),
            "base_global": round(base_m.global_lab, 2),
            "v1": _drops(base_m, m_v1),
            "v1_opt": _drops(base_m, m_v1o),
            "dp": _drops(base_m, m_dp),
            "dp_opt": _drops(base_m, m_dpo),
            "t_v1_s": round(t_v1, 2),
            "t_v1_opt_s": round(t_v1o, 2),
            "t_dp_infer_s": round(t_dp, 3),
            "t_dp_opt_s": round(t_dpo, 2),
        }

        # Deep Preset wPPL: gambar stylize langsung (bukan slider) sebagai pembanding batas atas
        if dp_s is not None:
            _, img, t_img = dp_s.predict(tgt_p, ref_p, preset_only=False)
            m_img = compute_zone_swd(ref, from_rgb_array(img))
            rec["dp_img"] = _drops(base_m, m_img)
            rec["t_dp_img_s"] = round(t_img, 3)
            Image.fromarray((img * 255).astype(np.uint8)).save(out_dir / "presets" / f"{name.replace('/', '__')}_dp_wppl.png")

        (out_dir / "presets" / f"{name.replace('/', '__')}.json").write_text(json.dumps({
            "deep_preset_raw": {k: round(v, 3) for k, v in dp_raw.items()},
            "deep_preset_mapped_final": dp_final,
            "deep_preset_plus_opt_final": dpo_final,
            "v1_opt_final": v1o["settings"],
        }, indent=2))
        rows.append(rec)
        print(f"{name:<32} v1 {rec['v1']} | v1+opt {rec['v1_opt']} | DP {rec['dp']} | DP+opt {rec['dp_opt']}"
              + (f" | DPimg {rec['dp_img']}" if 'dp_img' in rec else "") + f" | infer {t_dp:.2f}s")

    def avg(key, idx, subset):
        vals = [r[key][idx] for r in rows if r["pair"].startswith(subset) and key in r]
        return round(float(np.mean(vals)), 1) if vals else None

    summary = {}
    for subset in ("real", "synth", ""):
        label = subset or "all"
        summary[label] = {k: (avg(k, 0, subset), avg(k, 1, subset)) for k in ("v1", "v1_opt", "dp", "dp_opt", "dp_img")}
    summary["t_dp_infer_mean_s"] = round(float(np.mean([r["t_dp_infer_s"] for r in rows])), 3)
    summary["ckpt_mb"] = {p.name: round(p.stat().st_size / 1e6, 1) for p in (HERE / "models").glob("*.pth.tar")}
    summary["n_params"] = int(sum(t.numel() for t in dp_p.net.parameters()))
    summary["opts"] = {k: (v if isinstance(v, (int, float, str, bool, list)) else str(v)) for k, v in vars(dp_p.opts).items()}

    result = {"rows": rows, "summary": summary, "mapping": mapping_report}
    (out_dir / "dp_eval.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(summary, indent=2))
    print(json.dumps(mapping_report, indent=2))


if __name__ == "__main__":
    main()
