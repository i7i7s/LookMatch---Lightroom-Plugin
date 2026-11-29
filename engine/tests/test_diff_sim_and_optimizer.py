"""Unit tests for Phase 4 differentiable simulator, SWD optimizer, and closed-loop refine (PRD §9.3, FR-15)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.cli import main as cli_main
from lookmatch.diff_sim import (
    CURVE_ANCHORS_01,
    PARAM_COUNT,
    SLICE_CURVE,
    diff_simulate_backward,
    diff_simulate_forward,
    neutral_theta,
    settings_to_theta,
)
from lookmatch.io import LoadedImage, from_rgb_array, rgb_to_lab, save_rgb_image
from lookmatch.metrics import compute_zone_swd, reduction_percent
from lookmatch.optimizer import refine_rendered_settings
from lookmatch.params import PARAM_SPECS, sanitize_curve
from lookmatch.pipeline import analyze_images
from lookmatch.simulate import simulate_settings


def _adobe_mismatch_renderer(
    rgb: np.ndarray,
    settings: dict[str, Any],
    baseline: dict[str, Any] | None = None,
) -> np.ndarray:
    """Proxy renderer with realistic ~25-35% response mismatch vs simulate.py (mimics Adobe Camera Raw gap)."""
    perturbed = dict(settings)
    if "Exposure2012" in perturbed:
        perturbed["Exposure2012"] = float(perturbed["Exposure2012"]) * 0.72
    if "Contrast2012" in perturbed:
        perturbed["Contrast2012"] = int(round(float(perturbed["Contrast2012"]) * 0.70))
    if "Shadows2012" in perturbed:
        perturbed["Shadows2012"] = int(round(float(perturbed["Shadows2012"]) * 0.75))
    if "Highlights2012" in perturbed:
        perturbed["Highlights2012"] = int(round(float(perturbed["Highlights2012"]) * 0.75))
    if "Temperature" in perturbed:
        base_t = float((baseline or {}).get("Temperature", 5500))
        perturbed["Temperature"] = int(round(base_t + 0.68 * (float(perturbed["Temperature"]) - base_t)))
    if "Tint" in perturbed:
        base_ti = float((baseline or {}).get("Tint", 0))
        perturbed["Tint"] = int(round(base_ti + 0.70 * (float(perturbed["Tint"]) - base_ti)))
    for k in ("SplitToningShadowSaturation", "SplitToningHighlightSaturation", "ColorGradeMidtoneSat"):
        if k in perturbed:
            perturbed[k] = int(round(float(perturbed[k]) * 0.70))
    if "Saturation" in perturbed:
        perturbed["Saturation"] = int(round(float(perturbed["Saturation"]) * 0.72))
    if "ToneCurvePV2012" in perturbed:
        clean = sanitize_curve(perturbed["ToneCurvePV2012"])
        damped: list[int] = []
        for i in range(0, len(clean), 2):
            x, y = clean[i], clean[i + 1]
            damped.extend([x, int(round(x + 0.72 * (y - x)))])
        perturbed["ToneCurvePV2012"] = sanitize_curve(damped)
    return simulate_settings(rgb, perturbed, baseline=baseline)


def test_diff_simulator_analytical_gradients_match_finite_differences() -> None:
    """Central finite-difference gradcheck across ALL 50 slider parameters and RGB inputs."""
    rng = np.random.default_rng(123)
    rgb = rng.uniform(0.08, 0.92, size=(192, 3))

    theta = neutral_theta()
    theta[0] = 0.25
    theta[1] = 16.0
    theta[2] = -14.0
    theta[3] = 20.0
    theta[4] = 8.0
    theta[5] = -7.0
    theta[SLICE_CURVE] = np.clip(
        CURVE_ANCHORS_01 + np.array([0.04, 0.025, 0.015, -0.01, 0.015, -0.01, -0.03]),
        0.0,
        1.0,
    )
    theta[13] = 2.4
    theta[14] = -3.1
    theta[15:21] = [3.2, -4.1, -1.8, 2.2, 2.5, 3.6]
    theta[21:24] = [7.0, -5.0, 6.0]
    theta[24] = 14.0
    theta[25] = -11.0
    theta[26:34] = [10, -8, 12, -15, 9, -11, 7, -6]
    theta[34:42] = [15, -10, 20, -18, 12, 14, -9, 11]
    theta[42:50] = [-10, 12, -8, 14, -12, 9, -7, 10]

    lab_out, cache = diff_simulate_forward(rgb, theta)
    weights = rng.normal(size=lab_out.shape)
    g_theta, g_rgb = diff_simulate_backward(weights, cache)

    eps = 1e-6
    for idx in range(PARAM_COUNT):
        tp = theta.copy()
        tp[idx] += eps
        tm = theta.copy()
        tm[idx] -= eps
        lp, _ = diff_simulate_forward(rgb, tp)
        lm, _ = diff_simulate_forward(rgb, tm)
        num = float(np.sum((lp - lm) * weights) / (2.0 * eps))
        ana = float(g_theta[idx])
        rel = abs(num - ana) / max(1e-5, abs(num) + abs(ana))
        assert rel < 1e-4, f"Gradcheck failed at param idx={idx}: num={num}, ana={ana}, rel={rel:.2e}"

    for p in range(8):
        for c in range(3):
            rp = rgb.copy()
            rp[p, c] += eps
            rm = rgb.copy()
            rm[p, c] -= eps
            lp, _ = diff_simulate_forward(rp, theta)
            lm, _ = diff_simulate_forward(rm, theta)
            num = float(np.sum((lp - lm) * weights) / (2.0 * eps))
            ana = float(g_rgb[p, c])
            rel = abs(num - ana) / max(1e-5, abs(num) + abs(ana))
            assert rel < 1e-4, f"RGB gradcheck failed at ({p},{c}): num={num}, ana={ana}, rel={rel:.2e}"


def test_diff_simulator_forward_matches_simulate_settings(neutral_img: LoadedImage) -> None:
    """Differentiable forward pass must closely match `simulate_settings`."""
    baseline = {"Temperature": 5500, "Tint": 0}
    grade = {
        "Exposure2012": 0.35,
        "Contrast2012": 18,
        "Shadows2012": 15,
        "Highlights2012": -12,
        "ToneCurvePV2012": [0, 14, 32, 42, 64, 70, 128, 134, 192, 194, 224, 220, 255, 245],
        "Temperature": 6200,
        "Tint": 6,
        "SplitToningShadowHue": 195,
        "SplitToningShadowSaturation": 22,
        "SplitToningHighlightHue": 40,
        "SplitToningHighlightSaturation": 16,
        "Vibrance": 15,
        "Saturation": -12,
        "HueAdjustmentBlue": -18,
        "SaturationAdjustmentGreen": 15,
    }
    sim_rgb = simulate_settings(neutral_img.rgb, grade, baseline=baseline)
    sim_lab = rgb_to_lab(sim_rgb).reshape(-1, 3)

    theta = settings_to_theta(grade, baseline=baseline, is_raw=True)
    diff_lab, _ = diff_simulate_forward(neutral_img.rgb.reshape(-1, 3), theta)

    mean_err = float(np.mean(np.abs(diff_lab - sim_lab)))
    assert mean_err < 0.6, f"diff_sim vs simulate.py mean Lab discrepancy too high: {mean_err:.3f}"


def test_optimizer_beats_v1_within_time_budget_and_keeps_clamps(neutral_img: LoadedImage) -> None:
    """PRD §9.3: optimizer initialized from v1 lowers SWD, runs <= 3s, and maintains all safe clamps."""
    baseline = {"Temperature": 5500, "Tint": 0}
    grade = {
        "Exposure2012": -0.35,
        "Contrast2012": 26,
        "ToneCurvePV2012": [0, 22, 32, 44, 64, 68, 128, 122, 192, 184, 224, 212, 255, 232],
        "Temperature": 6500,
        "Tint": 10,
        "SplitToningShadowHue": 200,
        "SplitToningShadowSaturation": 26,
        "SplitToningHighlightHue": 38,
        "SplitToningHighlightSaturation": 20,
        "Saturation": -16,
        "HueAdjustmentBlue": -22,
    }
    ref_img = from_rgb_array(simulate_settings(neutral_img.rgb, grade, baseline=baseline))

    opts_v1 = config.AnalysisOptions.from_dict({"optimize": False, "skin_protect": False})
    opts_opt = config.AnalysisOptions.from_dict({"optimize": True, "skin_protect": False})

    res_v1 = analyze_images(ref_img, neutral_img, baseline=baseline, options=opts_v1)
    t0 = time.perf_counter()
    res_opt = analyze_images(ref_img, neutral_img, baseline=baseline, options=opts_opt)
    elapsed = time.perf_counter() - t0

    assert elapsed < 3.0, f"Optimized analysis took {elapsed:.2f}s (> 3.0s budget)"
    assert res_opt["meta"]["optimizer"]["enabled"] is True

    base_swd = compute_zone_swd(ref_img, neutral_img)
    v1_swd = compute_zone_swd(ref_img, simulate_settings(neutral_img.rgb, res_v1["settings"], baseline=baseline))
    opt_swd = compute_zone_swd(ref_img, simulate_settings(neutral_img.rgb, res_opt["settings"], baseline=baseline))

    drop_opt = reduction_percent(base_swd.overall, opt_swd.overall)
    assert drop_opt >= 60.0, f"Expected >=60% SWD drop with optimizer, got {drop_opt:.1f}%"
    assert opt_swd.overall <= v1_swd.overall + 0.15

    # Every key must be verified in PARAM_SPECS and tone curve must remain monotonic
    for k in res_opt["settings"]:
        assert k in PARAM_SPECS
    if "ToneCurvePV2012" in res_opt["settings"]:
        ys = res_opt["settings"]["ToneCurvePV2012"][1::2]
        assert ys == sorted(ys)


def test_closed_loop_refine_closes_renderer_mismatch_gap(neutral_img: LoadedImage) -> None:
    """FR-15: closed-loop `refine` closes simulator-vs-Adobe mismatch in 1-2 iterations and stops when converged."""
    baseline = {"Temperature": 5500, "Tint": 0}
    grade = {
        "Exposure2012": 0.45,
        "Contrast2012": 22,
        "Temperature": 6400,
        "Tint": 10,
        "SplitToningShadowHue": 195,
        "SplitToningShadowSaturation": 26,
        "SplitToningHighlightHue": 42,
        "SplitToningHighlightSaturation": 20,
        "Saturation": -20,
    }
    ref_img = from_rgb_array(simulate_settings(neutral_img.rgb, grade, baseline=baseline))
    opts = config.AnalysisOptions.from_dict({"optimize": True, "skin_protect": False, "strength": 1.0})

    # Initial estimate using our simulator
    init_res = analyze_images(ref_img, neutral_img, baseline=baseline, options=opts)
    curr_settings = dict(init_res["settings"])

    # Render through mismatched Adobe-proxy renderer
    rend0 = from_rgb_array(_adobe_mismatch_renderer(neutral_img.rgb, curr_settings, baseline=baseline))
    m0 = compute_zone_swd(ref_img, rend0)
    swd0 = m0.overall
    glob0 = m0.global_lab

    # Iteration 1 of closed-loop refine
    ref1 = refine_rendered_settings(
        ref_img=ref_img,
        rendered_img=rend0,
        current_settings=curr_settings,
        baseline=baseline,
        options=opts,
    )
    assert ref1.should_apply is True
    rend1 = from_rgb_array(_adobe_mismatch_renderer(neutral_img.rgb, ref1.settings, baseline=baseline))
    m1 = compute_zone_swd(ref_img, rend1)
    swd1 = m1.overall
    glob1 = m1.global_lab
    assert swd1 < swd0, f"Closed-loop iter 1 must reduce mismatch zone SWD: {swd0:.3f} -> {swd1:.3f}"
    assert glob1 < glob0, f"Closed-loop iter 1 must reduce mismatch global SWD: {glob0:.3f} -> {glob1:.3f}"

    # Iteration 2 of closed-loop refine
    ref2 = refine_rendered_settings(
        ref_img=ref_img,
        rendered_img=rend1,
        current_settings=ref1.settings,
        baseline=baseline,
        options=opts,
        prev_swd=swd0,
    )
    final_swd = swd1
    final_glob = glob1
    if ref2.should_apply:
        rend2 = from_rgb_array(_adobe_mismatch_renderer(neutral_img.rgb, ref2.settings, baseline=baseline))
        m2 = compute_zone_swd(ref_img, rend2)
        final_swd = m2.overall
        final_glob = m2.global_lab
        assert final_swd <= swd1 + 0.1

    base_swd = compute_zone_swd(ref_img, neutral_img).overall
    assert reduction_percent(swd0, final_swd) >= 10.0, (
        f"Closed-loop should reduce mismatch zone SWD (swd0={swd0:.3f}, final={final_swd:.3f})"
    )
    assert reduction_percent(glob0, final_glob) >= 30.0, (
        f"Closed-loop should strongly reduce mismatch global SWD (glob0={glob0:.3f}, final={final_glob:.3f})"
    )
    assert reduction_percent(base_swd, final_swd) >= 65.0

    # Convergence guard: passing identical ref as rendered must stop immediately
    ref_done = refine_rendered_settings(
        ref_img=ref_img,
        rendered_img=ref_img,
        current_settings=ref1.settings,
        baseline=baseline,
        options=opts,
    )
    assert ref_done.should_apply is False
    assert ref_done.converged is True


def test_cli_analyze_compare_out_and_refine_subcommand(
    neutral_img: LoadedImage,
    tmp_path: Path,
) -> None:
    """E2E CLI test for `analyze --compare-out` (US-09) and `refine` (FR-15)."""
    baseline = {"Temperature": 5500, "Tint": 0}
    grade = {
        "Exposure2012": 0.4,
        "Temperature": 6300,
        "SplitToningShadowHue": 195,
        "SplitToningShadowSaturation": 24,
    }
    ref_rgb = simulate_settings(neutral_img.rgb, grade, baseline=baseline)
    ref_path = save_rgb_image(ref_rgb, tmp_path / "ref.jpg")
    tgt_path = save_rgb_image(neutral_img.rgb, tmp_path / "target.jpg")
    base_json = tmp_path / "baseline.json"
    base_json.write_text(json.dumps(baseline), encoding="utf-8")

    out_json = tmp_path / "result.json"
    cmp_jpg = tmp_path / "preview_0.jpg"
    rc = cli_main(
        [
            "analyze",
            "--ref", str(ref_path),
            "--target", str(tgt_path),
            "--baseline", str(base_json),
            "--compare-out", str(cmp_jpg),
            "--out", str(out_json),
        ]
    )
    assert rc == 0
    assert cmp_jpg.is_file() and cmp_jpg.stat().st_size > 1000
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert "metrics" in data["meta"]
    assert data["meta"]["metrics"]["zone_reduction_pct"] > 50.0

    # Render via mismatched renderer and invoke `lookmatch refine`
    rend_rgb = _adobe_mismatch_renderer(neutral_img.rgb, data["settings"], baseline=baseline)
    rend_path = save_rgb_image(rend_rgb, tmp_path / "rendered.jpg")
    refine_json = tmp_path / "refined.json"
    rc_ref = cli_main(
        [
            "refine",
            "--ref", str(ref_path),
            "--rendered", str(rend_path),
            "--current", str(out_json),
            "--baseline", str(base_json),
            "--out", str(refine_json),
        ]
    )
    assert rc_ref == 0
    ref_data = json.loads(refine_json.read_text(encoding="utf-8"))
    assert ref_data["source"] == "refine"
    assert isinstance(ref_data["refine"]["should_apply"], bool)
    assert isinstance(ref_data["settings"], dict)
