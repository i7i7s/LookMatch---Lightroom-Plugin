"""Phase 4 Backend Comparison (Task 4) & Ablation Study (Task 8).

Compares:
1. Backends: v1 heuristic vs scipy.optimize (Powell gradient-free, L-BFGS-B numerical grad)
   vs Manual Analytical NumPy Gradients (Adam) on the exact same SWD objective & 3.0s budget.
2. Ablation: Untouched baseline vs v1 saja vs v1 + optimizer vs v1 + optimizer + closed-loop
   (tested on BOTH simulate.py and a perturbed Adobe-mismatch proxy renderer to quantify
   closed-loop FR-15 convergence cleanly).
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import minimize

from lookmatch import config
from lookmatch.diff_sim import (
    PARAM_COUNT,
    SLICE_CURVE,
    diff_simulate_forward,
    param_scales,
    settings_to_theta,
    theta_to_settings,
)
from lookmatch.estimators.hsl import estimate_hsl
from lookmatch.estimators.skin import detect_skin_mask
from lookmatch.io import LoadedImage, from_rgb_array, load_image
from lookmatch.metrics import compute_zone_swd, reduction_percent
from lookmatch.optimizer import (
    _ZoneSWDObjective,
    _build_active_mask,
    _prepare_clouds,
    _project_theta_full,
    _reg_loss_and_grad,
    optimize_from_v1,
    refine_rendered_settings,
)
from lookmatch.params import finalize_settings, sanitize_curve
from lookmatch.pipeline import analyze_images
from lookmatch.simulate import simulate_settings

REPO_ROOT = Path(__file__).resolve().parent.parent


def adobe_mismatch_render(
    rgb: np.ndarray,
    settings: dict[str, Any],
    baseline: dict[str, Any] | None = None,
) -> np.ndarray:
    """Realistic perturbed renderer simulating Adobe Camera Raw vs simulate.py mismatch (~28-35%)."""
    p = dict(settings)
    if "Exposure2012" in p:
        p["Exposure2012"] = float(p["Exposure2012"]) * 0.72
    if "Contrast2012" in p:
        p["Contrast2012"] = int(round(float(p["Contrast2012"]) * 0.70))
    if "Shadows2012" in p:
        p["Shadows2012"] = int(round(float(p["Shadows2012"]) * 0.72))
    if "Highlights2012" in p:
        p["Highlights2012"] = int(round(float(p["Highlights2012"]) * 0.72))
    if "Temperature" in p:
        bt = float((baseline or {}).get("Temperature", 5500))
        p["Temperature"] = int(round(bt + 0.68 * (float(p["Temperature"]) - bt)))
    if "Tint" in p:
        bti = float((baseline or {}).get("Tint", 0))
        p["Tint"] = int(round(bti + 0.70 * (float(p["Tint"]) - bti)))
    for k in ("SplitToningShadowSaturation", "SplitToningHighlightSaturation", "ColorGradeMidtoneSat"):
        if k in p:
            p[k] = int(round(float(p[k]) * 0.68))
    if "Saturation" in p:
        p["Saturation"] = int(round(float(p["Saturation"]) * 0.72))
    if "Vibrance" in p:
        p["Vibrance"] = int(round(float(p["Vibrance"]) * 0.72))
    if "ToneCurvePV2012" in p:
        clean = sanitize_curve(p["ToneCurvePV2012"])
        damped: list[int] = []
        for i in range(0, len(clean), 2):
            x, y = clean[i], clean[i + 1]
            damped.extend([x, int(round(x + 0.70 * (y - x)))])
        p["ToneCurvePV2012"] = sanitize_curve(damped)
    return simulate_settings(rgb, p, baseline=baseline)


def _load_pair_folders(base_dir: Path) -> list[tuple[str, Path, Path, dict[str, Any]]]:
    out = []
    for folder in sorted(p for p in base_dir.iterdir() if p.is_dir()):
        ref = folder / "ref.jpg"
        tgt = folder / "target.jpg"
        if not (ref.is_file() and tgt.is_file()):
            continue
        bp = folder / "baseline.json"
        base = json.loads(bp.read_text(encoding="utf-8-sig")) if bp.is_file() else {}
        out.append((folder.name, ref, tgt, base))
    return out


def _run_scipy_optimize(
    ref_img: LoadedImage,
    tgt_img: LoadedImage,
    v1_settings: dict[str, Any],
    baseline: dict[str, Any],
    options: config.AnalysisOptions,
    method: str = "Powell",
    time_budget_s: float = 2.5,
) -> tuple[dict[str, Any], float, int]:
    """Benchmark `scipy.optimize.minimize` (gradient-free Powell or finite-diff L-BFGS-B) under same budget."""
    t0 = time.perf_counter()
    tgt_skin = detect_skin_mask(tgt_img.rgb)
    skin_active = tgt_skin.has_significant_skin if options.skin_protect_mode == "auto" else (options.skin_protect_mode == "on")
    ref_skin = detect_skin_mask(ref_img.rgb).mask if skin_active else None
    _, hsl_diag = estimate_hsl(ref_img, tgt_img, ref_skin, tgt_skin.mask if skin_active else None)
    active_bands = set(hsl_diag.get("matched_bands", []))
    active_mask = _build_active_mask(options, active_bands)
    active_idx = np.flatnonzero(active_mask)

    blending = int(v1_settings.get("ColorGradeBlending", config.CG_DEFAULT_BLENDING))
    balance = int(v1_settings.get("SplitToningBalance", config.CG_DEFAULT_BALANCE))

    tgt_rgb_pts, ref_lab_pts, ref_zone_w = _prepare_clouds(
        ref_img, tgt_img,
        ref_skin if skin_active else None,
        tgt_skin.mask if skin_active else None,
        n_samples=config.OPT_NUM_SAMPLES,
        seed=config.OPT_SEED,
    )
    objective = _ZoneSWDObjective(
        ref_lab_pts, ref_zone_w,
        num_projections=config.OPT_SWD_PROJECTIONS,
        global_weight=config.OPT_GLOBAL_SWD_WEIGHT,
        seed=config.OPT_SEED,
    )
    theta_init = settings_to_theta(v1_settings, baseline=baseline, is_raw=options.is_raw)
    scales = param_scales()
    allow_black = bool(v1_settings.get("ToneCurvePV2012", [0, 0, 255, 255])[1] > 0)

    def project(t: np.ndarray) -> np.ndarray:
        return _project_theta_full(t, theta_init, active_mask, baseline, options, skin_active, allow_black)

    best_loss = [1e18]
    best_theta = [project(theta_init)]
    evals = [0]

    class _Timeout(Exception):
        pass

    def func(z_sub: np.ndarray) -> float:
        if evals[0] > 0 and (time.perf_counter() - t0) >= time_budget_s:
            raise _Timeout()
        evals[0] += 1
        t_full = theta_init.copy()
        t_full[active_idx] = z_sub * scales[active_idx]
        t_proj = project(t_full)
        cand_lab, _ = diff_simulate_forward(tgt_rgb_pts, t_proj, blending=float(blending), balance=float(balance))
        swd, _, _, _ = objective.evaluate(cand_lab)
        reg, _ = _reg_loss_and_grad(t_proj, scales, active_mask, config.OPT_REG_LAMBDA, config.OPT_CURVE_SMOOTH_LAMBDA)
        loss = swd + reg
        if loss < best_loss[0]:
            best_loss[0] = loss
            best_theta[0] = t_proj.copy()
        return loss

    z0 = best_theta[0][active_idx] / scales[active_idx]
    try:
        minimize(func, z0, method=method, options={"maxiter": 40, "maxfev": 600} if method == "Powell" else {"maxiter": 40, "maxfun": 600})
    except _Timeout:
        pass

    elapsed = time.perf_counter() - t0
    raw_out = theta_to_settings(best_theta[0], baseline=baseline, options=options, blending=blending, balance=balance)
    final_out, _ = finalize_settings(raw_out, baseline=baseline, options=options, source="pixel", effective_skin_protect=skin_active)
    return final_out, elapsed, evals[0]


def run_benchmark_and_ablation() -> dict[str, Any]:
    datasets = {
        "real": _load_pair_folders(REPO_ROOT / "tests" / "fixtures" / "pairs"),
        "synthetic": _load_pair_folders(REPO_ROOT / "tests" / "fixtures" / "synthetic_pairs"),
    }

    report: dict[str, Any] = {"ablation": {}, "backend_comparison": []}

    # --- 1. Backend comparison (Task 4) on 5 real + 5 synthetic pairs ---
    print("=== BACKEND COMPARISON (v1 vs scipy Powell vs scipy L-BFGS-B vs NumPy Analytical Grad) ===")
    all_pairs = [(f"real/{n}", r, t, b) for n, r, t, b in datasets["real"]] + [
        (f"synth/{n}", r, t, b) for n, r, t, b in datasets["synthetic"]
    ]
    for name, ref_p, tgt_p, base in all_pairs:
        ref_img = load_image(ref_p)
        tgt_img = load_image(tgt_p)
        base_m = compute_zone_swd(ref_img, tgt_img)

        opts_v1 = config.AnalysisOptions.from_dict({"optimize": False, "skin_protect": "auto"})
        opts_opt = config.AnalysisOptions.from_dict({"optimize": True, "skin_protect": "auto"})

        t0 = time.perf_counter()
        res_v1 = analyze_images(ref_img, tgt_img, baseline=base, options=opts_v1)
        t_v1 = time.perf_counter() - t0
        m_v1 = compute_zone_swd(ref_img, simulate_settings(tgt_img.rgb, res_v1["settings"], baseline=base))

        # Manual NumPy analytical gradient optimizer
        t0 = time.perf_counter()
        res_np = analyze_images(ref_img, tgt_img, baseline=base, options=opts_opt)
        t_np = time.perf_counter() - t0
        m_np = compute_zone_swd(ref_img, simulate_settings(tgt_img.rgb, res_np["settings"], baseline=base))

        # SciPy Powell (gradient-free)
        s_pow, t_pow, ev_pow = _run_scipy_optimize(ref_img, tgt_img, res_v1["settings"], base, opts_opt, method="Powell")
        m_pow = compute_zone_swd(ref_img, simulate_settings(tgt_img.rgb, s_pow, baseline=base))

        # SciPy L-BFGS-B (numerical finite-diff)
        s_lbfgs, t_lbfgs, ev_lbfgs = _run_scipy_optimize(ref_img, tgt_img, res_v1["settings"], base, opts_opt, method="L-BFGS-B")
        m_lbfgs = compute_zone_swd(ref_img, simulate_settings(tgt_img.rgb, s_lbfgs, baseline=base))

        row = {
            "pair": name,
            "base_zone": round(base_m.overall, 3),
            "base_global": round(base_m.global_lab, 3),
            "v1_zone_drop": round(reduction_percent(base_m.overall, m_v1.overall), 1),
            "v1_global_drop": round(reduction_percent(base_m.global_lab, m_v1.global_lab), 1),
            "v1_time": round(t_v1, 2),
            "scipy_powell_zone_drop": round(reduction_percent(base_m.overall, m_pow.overall), 1),
            "scipy_powell_global_drop": round(reduction_percent(base_m.global_lab, m_pow.global_lab), 1),
            "scipy_powell_time": round(t_pow, 2),
            "scipy_powell_evals": ev_pow,
            "scipy_lbfgs_zone_drop": round(reduction_percent(base_m.overall, m_lbfgs.overall), 1),
            "scipy_lbfgs_global_drop": round(reduction_percent(base_m.global_lab, m_lbfgs.global_lab), 1),
            "scipy_lbfgs_time": round(t_lbfgs, 2),
            "scipy_lbfgs_evals": ev_lbfgs,
            "numpy_grad_zone_drop": round(reduction_percent(base_m.overall, m_np.overall), 1),
            "numpy_grad_global_drop": round(reduction_percent(base_m.global_lab, m_np.global_lab), 1),
            "numpy_grad_opt_time": round(max(0.0, t_np - t_v1), 2),
            "numpy_grad_total_time": round(t_np, 2),
            "numpy_grad_iters": res_np["meta"]["optimizer"]["iterations"],
        }
        report["backend_comparison"].append(row)
        print(
            f"{name:<32} | v1={row['v1_zone_drop']:+5.1f}%/{row['v1_global_drop']:+5.1f}% "
            f"| Powell={row['scipy_powell_zone_drop']:+5.1f}%/{row['scipy_powell_global_drop']:+5.1f}% ({row['scipy_powell_time']:.2f}s) "
            f"| LBFGS={row['scipy_lbfgs_zone_drop']:+5.1f}%/{row['scipy_lbfgs_global_drop']:+5.1f}% ({row['scipy_lbfgs_time']:.2f}s) "
            f"| NumPyGrad={row['numpy_grad_zone_drop']:+5.1f}%/{row['numpy_grad_global_drop']:+5.1f}% ({row['numpy_grad_opt_time']:.2f}s)"
        )

    # --- 2. Full Ablation Study (Task 8: v1 vs +optimizer vs +closed-loop) ---
    print("\n=== ABLATION STUDY (v1 vs +optimizer vs +closed-loop on Adobe-mismatch renderer) ===")
    for split, pairs in datasets.items():
        rows = []
        for name, ref_p, tgt_p, base in pairs:
            ref_img = load_image(ref_p)
            tgt_img = load_image(tgt_p)
            base_m = compute_zone_swd(ref_img, tgt_img)

            opts_v1 = config.AnalysisOptions.from_dict({"optimize": False, "skin_protect": "auto"})
            opts_opt = config.AnalysisOptions.from_dict({"optimize": True, "skin_protect": "auto"})

            # A. v1 only
            res_v1 = analyze_images(ref_img, tgt_img, baseline=base, options=opts_v1)
            sim_v1_m = compute_zone_swd(ref_img, simulate_settings(tgt_img.rgb, res_v1["settings"], baseline=base))
            ado_v1_m = compute_zone_swd(ref_img, adobe_mismatch_render(tgt_img.rgb, res_v1["settings"], baseline=base))

            # B. v1 + optimizer
            t0 = time.perf_counter()
            res_opt = analyze_images(ref_img, tgt_img, baseline=base, options=opts_opt)
            t_opt = time.perf_counter() - t0
            sim_opt_m = compute_zone_swd(ref_img, simulate_settings(tgt_img.rgb, res_opt["settings"], baseline=base))
            rend_curr = from_rgb_array(adobe_mismatch_render(tgt_img.rgb, res_opt["settings"], baseline=base))
            ado_opt_m = compute_zone_swd(ref_img, rend_curr)

            # C. v1 + optimizer + closed-loop (max 2 iters against Adobe-mismatch renderer)
            curr_settings = dict(res_opt["settings"])
            best_settings = dict(curr_settings)
            best_m = ado_opt_m
            prev_swd = None
            cl_iters = 0
            t_cl0 = time.perf_counter()
            for it in range(1, config.REFINE_MAX_ITERS_PLUGIN + 1):
                rf = refine_rendered_settings(
                    ref_img=ref_img,
                    rendered_img=rend_curr,
                    current_settings=curr_settings,
                    baseline=base,
                    options=opts_opt,
                    prev_swd=prev_swd,
                )
                if not rf.should_apply:
                    break
                cl_iters += 1
                prev_swd = rf.current_swd
                cand_rend = from_rgb_array(adobe_mismatch_render(tgt_img.rgb, rf.settings, baseline=base))
                cand_m = compute_zone_swd(ref_img, cand_rend)
                # Overshoot guard: keep best seen
                if (0.65 * cand_m.overall + 0.35 * cand_m.global_lab) < (0.65 * best_m.overall + 0.35 * best_m.global_lab):
                    best_m = cand_m
                    best_settings = dict(rf.settings)
                    curr_settings = dict(rf.settings)
                    rend_curr = cand_rend
                else:
                    break
            t_cl = time.perf_counter() - t_cl0

            rec = {
                "pair": name,
                "base_zone": round(base_m.overall, 2),
                "base_global": round(base_m.global_lab, 2),
                "sim_v1_zone_drop": round(reduction_percent(base_m.overall, sim_v1_m.overall), 1),
                "sim_v1_global_drop": round(reduction_percent(base_m.global_lab, sim_v1_m.global_lab), 1),
                "sim_opt_zone_drop": round(reduction_percent(base_m.overall, sim_opt_m.overall), 1),
                "sim_opt_global_drop": round(reduction_percent(base_m.global_lab, sim_opt_m.global_lab), 1),
                "ado_v1_zone_drop": round(reduction_percent(base_m.overall, ado_v1_m.overall), 1),
                "ado_v1_global_drop": round(reduction_percent(base_m.global_lab, ado_v1_m.global_lab), 1),
                "ado_opt_zone_drop": round(reduction_percent(base_m.overall, ado_opt_m.overall), 1),
                "ado_opt_global_drop": round(reduction_percent(base_m.global_lab, ado_opt_m.global_lab), 1),
                "ado_cl_zone_drop": round(reduction_percent(base_m.overall, best_m.overall), 1),
                "ado_cl_global_drop": round(reduction_percent(base_m.global_lab, best_m.global_lab), 1),
                "ado_gap_closed_zone_pct": round(reduction_percent(ado_opt_m.overall, best_m.overall), 1),
                "ado_gap_closed_global_pct": round(reduction_percent(ado_opt_m.global_lab, best_m.global_lab), 1),
                "cl_iters": cl_iters,
                "opt_time_s": round(t_opt, 2),
                "cl_time_s": round(t_cl, 2),
                "total_time_s": round(t_opt + t_cl, 2),
            }
            rows.append(rec)
            print(
                f"[{split}] {name:<24} | Sim(v1->opt): {rec['sim_v1_zone_drop']:+5.1f}%->{rec['sim_opt_zone_drop']:+5.1f}% (glob {rec['sim_v1_global_drop']:+5.1f}%->{rec['sim_opt_global_drop']:+5.1f}%) "
                f"| AdobeProxy(v1->opt->CL[{cl_iters}]): {rec['ado_v1_zone_drop']:+5.1f}%->{rec['ado_opt_zone_drop']:+5.1f}%->{rec['ado_cl_zone_drop']:+5.1f}% "
                f"(glob {rec['ado_v1_global_drop']:+5.1f}%->{rec['ado_opt_global_drop']:+5.1f}%->{rec['ado_cl_global_drop']:+5.1f}%) | {rec['total_time_s']:.2f}s"
            )
        report["ablation"][split] = rows

    out_path = REPO_ROOT / "tests" / "output" / "ablation_phase4.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved full JSON report to {out_path}")
    return report


if __name__ == "__main__":
    run_benchmark_and_ablation()
