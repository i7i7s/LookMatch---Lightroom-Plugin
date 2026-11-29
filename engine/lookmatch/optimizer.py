"""Differentiable SWD optimizer (PRD §9.3) and closed-loop refiner (FR-15) in pure NumPy.

Initializes from the v1 heuristic estimate and minimizes per-zone CIELAB Sliced Wasserstein
Distance (Shadows / Midtones / Highlights) + weighted global Lab SWD + L2 slider regularization
(λ · ||slider||²) + tone-curve smoothness penalty via Adam with exact analytical gradients from
`diff_sim.py` and strict projection onto all verified LookMatch safe clamp ranges.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.diff_sim import (
    CURVE_ANCHORS_01,
    CURVE_ANCHORS_255,
    CURVE_HK,
    IDX_BLACKS,
    IDX_CG_HI_A,
    IDX_CG_HI_B,
    IDX_CG_HI_LUM,
    IDX_CG_MID_A,
    IDX_CG_MID_B,
    IDX_CG_MID_LUM,
    IDX_CG_SH_A,
    IDX_CG_SH_B,
    IDX_CG_SH_LUM,
    IDX_CONTRAST,
    IDX_EXPOSURE,
    IDX_HIGHLIGHTS,
    IDX_SATURATION,
    IDX_SHADOWS,
    IDX_VIBRANCE,
    IDX_WB_DA,
    IDX_WB_DB,
    IDX_WHITES,
    PARAM_COUNT,
    SLICE_CURVE,
    SLICE_HSL_HUE,
    SLICE_HSL_LUM,
    SLICE_HSL_SAT,
    diff_simulate_backward,
    diff_simulate_forward,
    neutral_theta,
    param_scales,
    settings_to_theta,
    theta_to_settings,
)
from lookmatch.io import LoadedImage, hsv_hue_to_lab_unit_ab, lab_ab_to_hsv_hue_deg
from lookmatch.metrics import compute_zone_swd, reduction_percent
from lookmatch.params import finalize_settings, sanitize_curve
from lookmatch.simulate import _pchip_eval, simulate_settings


@dataclass(frozen=True)
class OptimizationResult:
    """Result returned by `optimize_from_v1`."""

    settings: dict[str, Any]
    initial_loss: float
    final_loss: float
    iterations: int
    elapsed_s: float
    improved: bool


@dataclass(frozen=True)
class RefineResult:
    """Result returned by `refine_rendered_settings` for closed-loop iteration (FR-15)."""

    settings: dict[str, Any]
    should_apply: bool
    converged: bool
    reason: str
    current_swd: float
    current_global_swd: float
    predicted_swd: float
    predicted_global_swd: float
    predicted_improvement_pct: float
    elapsed_s: float
    iterations: int


def _unit_directions_3d(num_projections: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    vecs = rng.normal(size=(num_projections, 3))
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms = np.where(norms < 1e-8, 1.0, norms)
    return (vecs / norms).astype(np.float64)


def _stratified_sample_indices(
    lab: np.ndarray,
    mask: np.ndarray,
    n_samples: int,
    seed: int,
) -> np.ndarray:
    """Deterministically sample up to `n_samples` flat pixel indices stratified by L* zone."""
    valid_idx = np.flatnonzero(mask.ravel())
    if valid_idx.size <= n_samples:
        return valid_idx

    l_flat = lab[..., 0].ravel()[valid_idx]
    z_masks = [
        l_flat < config.SHADOW_L_MAX,
        (l_flat >= config.MIDTONE_L_MIN) & (l_flat <= config.MIDTONE_L_MAX),
        l_flat > config.HIGHLIGHT_L_MIN,
    ]
    counts = [int(m.sum()) for m in z_masks]
    total = sum(counts)
    if total == 0:
        rng = np.random.default_rng(seed)
        return np.sort(rng.choice(valid_idx, size=n_samples, replace=False))

    # Proportional allocation with minimum floor of 96 for any populated zone
    alloc = [0, 0, 0]
    for z in range(3):
        if counts[z] > 0:
            prop = int(round(n_samples * (counts[z] / float(total))))
            alloc[z] = min(counts[z], max(96, prop))

    # Rebalance to hit n_samples cleanly
    while sum(alloc) > n_samples:
        largest = int(np.argmax(alloc))
        if alloc[largest] > 1:
            alloc[largest] -= 1
        else:
            break
    while sum(alloc) < n_samples:
        added = False
        for z in np.argsort(counts)[::-1]:
            if alloc[z] < counts[z]:
                alloc[z] += 1
                added = True
                if sum(alloc) >= n_samples:
                    break
        if not added:
            break

    rng = np.random.default_rng(seed)
    chosen: list[np.ndarray] = []
    for z in range(3):
        if alloc[z] <= 0:
            continue
        z_idx = valid_idx[z_masks[z]]
        if z_idx.size <= alloc[z]:
            chosen.append(z_idx)
        else:
            chosen.append(rng.choice(z_idx, size=alloc[z], replace=False))
    return np.sort(np.concatenate(chosen))


def _prepare_clouds(
    ref_img: LoadedImage,
    tgt_img: LoadedImage,
    ref_skin_mask: np.ndarray | None,
    tgt_skin_mask: np.ndarray | None,
    n_samples: int,
    seed: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return `(tgt_rgb_pts, ref_lab_pts, ref_zone_weights)` for optimization."""
    ref_mask = ref_img.valid_mask
    tgt_mask = tgt_img.valid_mask
    if ref_skin_mask is not None:
        non_skin = ref_mask & (~ref_skin_mask)
        if int(non_skin.sum()) >= 256:
            ref_mask = non_skin
    if tgt_skin_mask is not None:
        non_skin = tgt_mask & (~tgt_skin_mask)
        if int(non_skin.sum()) >= 256:
            tgt_mask = non_skin

    if int(ref_mask.sum()) < 32:
        ref_mask = np.ones(ref_img.shape, dtype=bool)
    if int(tgt_mask.sum()) < 32:
        tgt_mask = np.ones(tgt_img.shape, dtype=bool)

    # True zone weights from the full reference valid mask (matches compute_zone_swd)
    ref_l_all = ref_img.lab[..., 0][ref_mask]
    z_counts = np.array(
        [
            float(np.sum(ref_l_all < config.SHADOW_L_MAX)),
            float(np.sum((ref_l_all >= config.MIDTONE_L_MIN) & (ref_l_all <= config.MIDTONE_L_MAX))),
            float(np.sum(ref_l_all > config.HIGHLIGHT_L_MIN)),
        ],
        dtype=np.float64,
    )
    z_sum = float(z_counts.sum())
    ref_zone_weights = z_counts / z_sum if z_sum > 0 else np.array([1.0 / 3.0] * 3, dtype=np.float64)

    tgt_idx = _stratified_sample_indices(tgt_img.lab, tgt_mask, n_samples, seed=seed)
    ref_idx = _stratified_sample_indices(ref_img.lab, ref_mask, n_samples, seed=seed + 13)

    tgt_rgb_pts = tgt_img.rgb.reshape(-1, 3)[tgt_idx].astype(np.float64)
    ref_lab_pts = ref_img.lab.reshape(-1, 3)[ref_idx].astype(np.float64)
    return tgt_rgb_pts, ref_lab_pts, ref_zone_weights


def _swd_cloud_loss_and_grad(
    cand_proj: np.ndarray,
    ref_proj_sorted: np.ndarray,
    dirs: np.ndarray,
    eps: float = config.OPT_CHARBONNIER_EPS,
) -> tuple[float, np.ndarray]:
    """Vectorized smooth Charbonnier 3D Sliced Wasserstein-1 loss and exact gradient w.r.t. cand_lab."""
    m, k_proj = cand_proj.shape
    r = ref_proj_sorted.shape[0]
    if m < 8 or r < 8:
        return 0.0, np.zeros((m, 3), dtype=np.float64)

    order = np.argsort(cand_proj, axis=0)
    u = np.take_along_axis(cand_proj, order, axis=0)

    if m == r:
        v = ref_proj_sorted
    else:
        pos = ((np.arange(m, dtype=np.float64) + 0.5) / float(m)) * float(r - 1)
        lo = np.floor(pos).astype(np.int32)
        hi = np.minimum(lo + 1, r - 1)
        frac = (pos - lo)[:, None]
        v = ref_proj_sorted[lo] * (1.0 - frac) + ref_proj_sorted[hi] * frac

    diff = u - v
    denom = np.sqrt(diff * diff + eps * eps)
    loss = float(np.mean(denom - eps))

    g_sorted = (diff / denom) / float(m * k_proj)
    g_proj = np.empty_like(cand_proj)
    np.put_along_axis(g_proj, order, g_sorted, axis=0)
    g_lab = g_proj @ dirs
    return loss, g_lab


class _ZoneSWDObjective:
    """Precomputed reference projections for fast per-zone + global Lab SWD evaluation."""

    def __init__(
        self,
        ref_lab_pts: np.ndarray,
        ref_zone_weights: np.ndarray,
        num_projections: int = config.OPT_SWD_PROJECTIONS,
        global_weight: float = config.OPT_GLOBAL_SWD_WEIGHT,
        seed: int = config.OPT_SEED,
    ) -> None:
        self.dirs = _unit_directions_3d(num_projections, seed=seed + 29)
        self.ref_zone_weights = ref_zone_weights
        self.global_weight = float(global_weight)

        ref_proj_all = ref_lab_pts @ self.dirs.T
        self.ref_global_sorted = np.sort(ref_proj_all, axis=0)

        ref_l = ref_lab_pts[:, 0]
        zone_masks = (
            ref_l < config.SHADOW_L_MAX,
            (ref_l >= config.MIDTONE_L_MIN) & (ref_l <= config.MIDTONE_L_MAX),
            ref_l > config.HIGHLIGHT_L_MIN,
        )
        self.ref_zone_sorted: list[np.ndarray | None] = []
        for zm in zone_masks:
            if int(zm.sum()) >= 8:
                self.ref_zone_sorted.append(np.sort(ref_proj_all[zm], axis=0))
            else:
                self.ref_zone_sorted.append(None)

    def evaluate(self, cand_lab: np.ndarray) -> tuple[float, np.ndarray, float, float]:
        """Return `(combined_swd, g_lab, zone_swd, global_swd)`."""
        cand_proj_all = cand_lab @ self.dirs.T
        cand_l = cand_lab[:, 0]
        g_lab = np.zeros_like(cand_lab, dtype=np.float64)

        cand_zones = (
            cand_l < config.SHADOW_L_MAX,
            (cand_l >= config.MIDTONE_L_MIN) & (cand_l <= config.MIDTONE_L_MAX),
            cand_l > config.HIGHLIGHT_L_MIN,
        )

        active_entries: list[tuple[float, float, np.ndarray, np.ndarray]] = []
        active_w_sum = 0.0
        for z in range(3):
            ref_zs = self.ref_zone_sorted[z]
            if ref_zs is None:
                continue
            cm = cand_zones[z]
            if int(cm.sum()) < 8:
                continue
            wz = float(self.ref_zone_weights[z])
            if wz <= 0.0:
                continue
            zl, zg = _swd_cloud_loss_and_grad(cand_proj_all[cm], ref_zs, self.dirs)
            active_entries.append((wz, zl, cm, zg))
            active_w_sum += wz

        gl, gg = _swd_cloud_loss_and_grad(cand_proj_all, self.ref_global_sorted, self.dirs)

        if active_w_sum > 0.0:
            inv_w = 1.0 / active_w_sum
            zone_loss = 0.0
            for wz, zl, cm, zg in active_entries:
                nw = wz * inv_w
                zone_loss += nw * zl
                g_lab[cm] += nw * zg
        else:
            zone_loss = gl
            g_lab += gg

        combined = zone_loss + self.global_weight * gl
        g_lab += self.global_weight * gg
        return combined, g_lab, zone_loss, gl


# ---------------------------------------------------------------------------
# Constraint projection & regularization
# ---------------------------------------------------------------------------
def _project_monotonic_curve(
    ys: np.ndarray,
    max_black_lift_01: float,
    max_dev_01: float,
    allow_black_lift: bool = True,
) -> np.ndarray:
    """Project 7 tone-curve knots onto a smooth, strictly monotonic, slope-bounded feasible set."""
    out = np.clip(ys.astype(np.float64, copy=True), 0.0, 1.0)
    # Keep deviation from identity bounded
    out = np.clip(out, CURVE_ANCHORS_01 - max_dev_01, CURVE_ANCHORS_01 + max_dev_01)
    out = np.clip(out, 0.0, 1.0)

    if allow_black_lift:
        out[0] = float(np.clip(out[0], 0.0, max_black_lift_01))
    else:
        out[0] = 0.0

    # Forward slope-bounded monotonicity pass
    for i in range(1, out.size):
        dx = float(CURVE_HK[i - 1])
        lo = out[i - 1] + (0.0 if i == out.size - 1 else config.TONE_CURVE_MIN_SLOPE * dx)
        hi = out[i - 1] + config.TONE_CURVE_MAX_SLOPE * dx
        out[i] = float(np.clip(out[i], lo, min(1.0, hi)))

    # Backward pass guarantees non-decreasing even if ceiling 1.0 was reached
    for i in range(out.size - 2, -1, -1):
        out[i] = min(out[i], out[i + 1])
    return out


def _wb_safe_lab_bounds(
    baseline: dict[str, Any],
    is_raw: bool,
) -> tuple[float, float, float, float]:
    """Return `(da_min, da_max, db_min, db_max)` matching PARAM_SPECS safe WB limits."""
    if is_raw:
        base_temp = max(2000.0, min(50000.0, float(baseline.get("Temperature", config.WB_DEFAULT_BASELINE_TEMP))))
        lo_temp = max(2000.0, base_temp - 1500.0)
        hi_temp = min(50000.0, base_temp + 1500.0)
        base_mired = 1_000_000.0 / base_temp
        # Higher temp -> lower mired -> positive db
        db_max = -(1_000_000.0 / hi_temp - base_mired) / config.WB_MIRED_PER_LAB_B
        db_min = -(1_000_000.0 / lo_temp - base_mired) / config.WB_MIRED_PER_LAB_B

        base_tint = float(baseline.get("Tint", config.WB_DEFAULT_BASELINE_TINT))
        lo_tint = max(-150.0, base_tint - 30.0)
        hi_tint = min(150.0, base_tint + 30.0)
        da_min = (lo_tint - base_tint) / config.WB_TINT_PER_LAB_A
        da_max = (hi_tint - base_tint) / config.WB_TINT_PER_LAB_A
        return da_min, da_max, db_min, db_max

    base_it = float(baseline.get("IncrementalTemperature", 0.0))
    base_itint = float(baseline.get("IncrementalTint", 0.0))
    db_min = (max(-40.0, -100.0) - base_it) / config.WB_INC_TEMP_PER_LAB_B
    db_max = (min(40.0, 100.0) - base_it) / config.WB_INC_TEMP_PER_LAB_B
    da_min = (max(-30.0, -100.0) - base_itint) / config.WB_INC_TINT_PER_LAB_A
    da_max = (min(30.0, 100.0) - base_itint) / config.WB_INC_TINT_PER_LAB_A
    return da_min, da_max, db_min, db_max


def _build_active_mask(
    options: config.AnalysisOptions,
    active_hsl_bands: set[str] | None,
) -> np.ndarray:
    """Boolean mask of length 50 indicating which parameters are unlocked for optimization."""
    mask = np.zeros(PARAM_COUNT, dtype=bool)
    if options.group_enabled("tone"):
        mask[IDX_EXPOSURE : SLICE_CURVE.stop] = True
    if options.group_enabled("wb"):
        mask[IDX_WB_DA] = True
        mask[IDX_WB_DB] = True
    if options.group_enabled("color_grading"):
        mask[IDX_CG_SH_A : IDX_CG_HI_LUM + 1] = True
    if options.group_enabled("saturation"):
        mask[IDX_VIBRANCE] = True
        mask[IDX_SATURATION] = True
    if options.group_enabled("hsl"):
        for i, band in enumerate(config.HSL_BAND_NAMES):
            if active_hsl_bands is None or band in active_hsl_bands:
                mask[SLICE_HSL_HUE.start + i] = True
                mask[SLICE_HSL_SAT.start + i] = True
                mask[SLICE_HSL_LUM.start + i] = True
    return mask


def _project_theta_full(
    theta: np.ndarray,
    theta_frozen: np.ndarray,
    active_mask: np.ndarray,
    baseline: dict[str, Any],
    options: config.AnalysisOptions,
    skin_protect_active: bool,
    allow_black_lift: bool,
) -> np.ndarray:
    """Project parameter vector onto all verified safe clamp ranges (PARAM_SPECS + FR-11)."""
    t = theta.copy()
    t[~active_mask] = theta_frozen[~active_mask]

    if options.group_enabled("tone"):
        t[IDX_EXPOSURE] = float(np.clip(t[IDX_EXPOSURE], -2.0, 2.0))
        t[IDX_CONTRAST] = float(np.clip(t[IDX_CONTRAST], -60.0, 60.0))
        t[IDX_HIGHLIGHTS] = float(np.clip(t[IDX_HIGHLIGHTS], -60.0, 60.0))
        t[IDX_SHADOWS] = float(np.clip(t[IDX_SHADOWS], -60.0, 60.0))
        t[IDX_WHITES] = float(np.clip(t[IDX_WHITES], -60.0, 60.0))
        t[IDX_BLACKS] = float(np.clip(t[IDX_BLACKS], -60.0, 60.0))
        t[SLICE_CURVE] = _project_monotonic_curve(
            t[SLICE_CURVE],
            max_black_lift_01=config.TONE_CURVE_MAX_BLACK_LIFT / 255.0,
            max_dev_01=config.TONE_CURVE_MAX_DEVIATION / 255.0,
            allow_black_lift=allow_black_lift,
        )

    if options.group_enabled("wb"):
        da_min, da_max, db_min, db_max = _wb_safe_lab_bounds(baseline, is_raw=options.is_raw)
        t[IDX_WB_DA] = float(np.clip(t[IDX_WB_DA], da_min, da_max))
        t[IDX_WB_DB] = float(np.clip(t[IDX_WB_DB], db_min, db_max))

    if options.group_enabled("color_grading"):
        max_cg_mag = 0.40 * config.CG_LAB_CHROMA_AT_FULL_SAT
        max_mid_mag = (0.18 if options.group_enabled("wb") else 0.40) * config.CG_LAB_CHROMA_AT_FULL_SAT
        for idx_a, idx_b, cap in (
            (IDX_CG_SH_A, IDX_CG_SH_B, max_cg_mag),
            (IDX_CG_MID_A, IDX_CG_MID_B, max_mid_mag),
            (IDX_CG_HI_A, IDX_CG_HI_B, max_cg_mag),
        ):
            mag = math.hypot(float(t[idx_a]), float(t[idx_b]))
            if mag > cap and mag > 1e-12:
                scale = cap / mag
                t[idx_a] *= scale
                t[idx_b] *= scale
        t[IDX_CG_SH_LUM] = float(np.clip(t[IDX_CG_SH_LUM], -30.0, 30.0))
        t[IDX_CG_MID_LUM] = float(np.clip(t[IDX_CG_MID_LUM], -30.0, 30.0))
        t[IDX_CG_HI_LUM] = float(np.clip(t[IDX_CG_HI_LUM], -30.0, 30.0))

    if options.group_enabled("saturation"):
        t[IDX_VIBRANCE] = float(np.clip(t[IDX_VIBRANCE], -50.0, 50.0))
        t[IDX_SATURATION] = float(np.clip(t[IDX_SATURATION], -50.0, 50.0))

    if options.group_enabled("hsl"):
        for i, band in enumerate(config.HSL_BAND_NAMES):
            lim = 15.0 if (skin_protect_active and band in ("Red", "Orange")) else 60.0
            for sl in (SLICE_HSL_HUE, SLICE_HSL_SAT, SLICE_HSL_LUM):
                idx = sl.start + i
                if active_mask[idx]:
                    t[idx] = float(np.clip(t[idx], -lim, lim))
                else:
                    t[idx] = 0.0

    t[~active_mask] = theta_frozen[~active_mask]
    return t


def _project_delta_theta(
    delta: np.ndarray,
    active_mask: np.ndarray,
    skin_protect_active: bool,
) -> np.ndarray:
    """Project a single closed-loop residual correction onto small bounded step limits."""
    t = delta.copy()
    t_zero = neutral_theta()
    t[~active_mask] = t_zero[~active_mask]

    t[IDX_EXPOSURE] = float(np.clip(t[IDX_EXPOSURE], -config.REFINE_MAX_EXPOSURE_STEP, config.REFINE_MAX_EXPOSURE_STEP))
    for idx in (IDX_CONTRAST, IDX_HIGHLIGHTS, IDX_SHADOWS, IDX_WHITES, IDX_BLACKS):
        t[idx] = float(np.clip(t[idx], -config.REFINE_MAX_TONAL_STEP, config.REFINE_MAX_TONAL_STEP))

    t[SLICE_CURVE] = _project_monotonic_curve(
        t[SLICE_CURVE],
        max_black_lift_01=config.REFINE_MAX_CURVE_STEP / 255.0,
        max_dev_01=config.REFINE_MAX_CURVE_STEP / 255.0,
        allow_black_lift=True,
    )

    t[IDX_WB_DA] = float(np.clip(t[IDX_WB_DA], -config.REFINE_MAX_WB_A_STEP, config.REFINE_MAX_WB_A_STEP))
    t[IDX_WB_DB] = float(np.clip(t[IDX_WB_DB], -config.REFINE_MAX_WB_B_STEP, config.REFINE_MAX_WB_B_STEP))

    max_cg_step = (config.REFINE_MAX_CG_SAT_STEP / 100.0) * config.CG_LAB_CHROMA_AT_FULL_SAT
    for idx_a, idx_b in ((IDX_CG_SH_A, IDX_CG_SH_B), (IDX_CG_MID_A, IDX_CG_MID_B), (IDX_CG_HI_A, IDX_CG_HI_B)):
        mag = math.hypot(float(t[idx_a]), float(t[idx_b]))
        if mag > max_cg_step and mag > 1e-12:
            s = max_cg_step / mag
            t[idx_a] *= s
            t[idx_b] *= s

    for idx in (IDX_CG_SH_LUM, IDX_CG_MID_LUM, IDX_CG_HI_LUM):
        t[idx] = float(np.clip(t[idx], -config.REFINE_MAX_CG_LUM_STEP, config.REFINE_MAX_CG_LUM_STEP))

    t[IDX_VIBRANCE] = float(np.clip(t[IDX_VIBRANCE], -config.REFINE_MAX_SAT_STEP, config.REFINE_MAX_SAT_STEP))
    t[IDX_SATURATION] = float(np.clip(t[IDX_SATURATION], -config.REFINE_MAX_SAT_STEP, config.REFINE_MAX_SAT_STEP))

    for i, band in enumerate(config.HSL_BAND_NAMES):
        lim = min(config.REFINE_MAX_HSL_STEP, 8.0 if (skin_protect_active and band in ("Red", "Orange")) else config.REFINE_MAX_HSL_STEP)
        for sl in (SLICE_HSL_HUE, SLICE_HSL_SAT, SLICE_HSL_LUM):
            idx = sl.start + i
            if active_mask[idx]:
                t[idx] = float(np.clip(t[idx], -lim, lim))
            else:
                t[idx] = 0.0

    t[~active_mask] = t_zero[~active_mask]
    return t


def _reg_loss_and_grad(
    theta: np.ndarray,
    scales: np.ndarray,
    active_mask: np.ndarray,
    reg_lambda: float,
    curve_smooth_lambda: float,
) -> tuple[float, np.ndarray]:
    """L2 regularization toward neutral zero + smooth 2nd-difference penalty on tone curve."""
    t_zero = neutral_theta()
    diff = (theta - t_zero) / scales
    diff_active = np.where(active_mask, diff, 0.0)
    loss = reg_lambda * float(np.sum(diff_active * diff_active))
    grad = np.where(active_mask, 2.0 * reg_lambda * diff / scales, 0.0)

    if curve_smooth_lambda > 0.0 and np.any(active_mask[SLICE_CURVE]):
        ys = theta[SLICE_CURVE]
        slopes = np.diff(ys) / CURVE_HK  # length 6
        d2 = np.diff(slopes)             # length 5
        loss += curve_smooth_lambda * float(np.sum(d2 * d2))
        g_slopes = np.zeros_like(slopes)
        g_slopes[1:] += 2.0 * curve_smooth_lambda * d2
        g_slopes[:-1] -= 2.0 * curve_smooth_lambda * d2
        g_ys = np.zeros_like(ys)
        g_ys[1:] += g_slopes / CURVE_HK
        g_ys[:-1] -= g_slopes / CURVE_HK
        grad[SLICE_CURVE] += g_ys

    return loss, grad


def _run_adam_optimization(
    tgt_rgb_pts: np.ndarray,
    objective: _ZoneSWDObjective,
    theta_init: np.ndarray,
    active_mask: np.ndarray,
    project_fn: Any,
    blending: float,
    balance: float,
    reg_lambda: float,
    curve_smooth_lambda: float,
    max_iters: int,
    time_budget_s: float,
    lr: float,
    patience: int,
) -> tuple[np.ndarray, float, float, int, float]:
    """Run deterministic projected Adam optimization in normalized slider space."""
    t0 = time.perf_counter()
    scales = param_scales()
    theta = project_fn(theta_init)

    # Evaluate initial state (iteration 0 = v1 baseline)
    cand_lab0, _ = diff_simulate_forward(tgt_rgb_pts, theta, blending=blending, balance=balance)
    swd0, _, _, _ = objective.evaluate(cand_lab0)
    reg0, _ = _reg_loss_and_grad(theta, scales, active_mask, reg_lambda, curve_smooth_lambda)
    init_loss = swd0 + reg0

    best_loss = init_loss
    best_theta = theta.copy()

    # Adam moments in normalized coordinates z = theta / scales
    m = np.zeros(PARAM_COUNT, dtype=np.float64)
    v = np.zeros(PARAM_COUNT, dtype=np.float64)
    beta1 = 0.9
    beta2 = 0.999
    eps_adam = 1e-8
    no_improve = 0
    iters_done = 0

    for step in range(1, max_iters + 1):
        if step > 1 and (time.perf_counter() - t0) >= time_budget_s:
            break

        cand_lab, cache = diff_simulate_forward(tgt_rgb_pts, theta, blending=blending, balance=balance)
        swd_loss, g_lab, _, _ = objective.evaluate(cand_lab)
        reg_loss, g_reg = _reg_loss_and_grad(theta, scales, active_mask, reg_lambda, curve_smooth_lambda)
        total_loss = swd_loss + reg_loss

        if total_loss < best_loss - 1e-5:
            best_loss = total_loss
            best_theta = theta.copy()
            no_improve = 0
        else:
            no_improve += 1

        if no_improve >= patience:
            iters_done = step
            break

        g_sim, _ = diff_simulate_backward(g_lab, cache)
        g_total = g_sim + g_reg
        g_total[~active_mask] = 0.0

        # Scale gradient into normalized coordinates z = theta / scales: dL/dz = dL/dtheta * scales
        g_z = g_total * scales
        # Clip extreme gradient spikes for smooth convergence
        g_norm = float(np.linalg.norm(g_z))
        if g_norm > 25.0:
            g_z *= 25.0 / g_norm

        m = beta1 * m + (1.0 - beta1) * g_z
        v = beta2 * v + (1.0 - beta2) * (g_z * g_z)
        m_hat = m / (1.0 - beta1 ** step)
        v_hat = v / (1.0 - beta2 ** step)

        # Cosine LR decay over max_iters
        lr_t = lr * (0.25 + 0.75 * 0.5 * (1.0 + math.cos(math.pi * (step - 1) / max(1, max_iters))))
        dz = lr_t * m_hat / (np.sqrt(v_hat) + eps_adam)
        theta = project_fn(theta - dz * scales)
        iters_done = step

    # Check final iterate too
    cand_lab_end, _ = diff_simulate_forward(tgt_rgb_pts, theta, blending=blending, balance=balance)
    swd_end, _, _, _ = objective.evaluate(cand_lab_end)
    reg_end, _ = _reg_loss_and_grad(theta, scales, active_mask, reg_lambda, curve_smooth_lambda)
    if swd_end + reg_end < best_loss:
        best_loss = swd_end + reg_end
        best_theta = theta.copy()

    elapsed_s = time.perf_counter() - t0
    return best_theta, init_loss, best_loss, iters_done, elapsed_s


# ---------------------------------------------------------------------------
# Public API 1: Phase 4 optimization initialized from v1 settings
# ---------------------------------------------------------------------------
def optimize_from_v1(
    ref_img: LoadedImage,
    target_img: LoadedImage,
    v1_raw_settings: dict[str, Any],
    baseline: dict[str, Any] | None = None,
    options: config.AnalysisOptions | None = None,
    ref_skin_mask: np.ndarray | None = None,
    target_skin_mask: np.ndarray | None = None,
    skin_protect_active: bool = False,
    active_hsl_bands: set[str] | None = None,
    max_iters: int = config.OPT_MAX_ITERS,
    time_budget_s: float = config.OPT_TIME_BUDGET_S,
) -> OptimizationResult:
    """Optimize slider vector initialized from v1 to minimize per-zone Lab SWD + L2 reg."""
    opts = options or config.AnalysisOptions()
    base = baseline or {}
    active_mask = _build_active_mask(opts, active_hsl_bands)

    if not np.any(active_mask):
        return OptimizationResult(
            settings=dict(v1_raw_settings),
            initial_loss=0.0,
            final_loss=0.0,
            iterations=0,
            elapsed_s=0.0,
            improved=False,
        )

    blending = int(v1_raw_settings.get("ColorGradeBlending", config.CG_DEFAULT_BLENDING))
    balance = int(v1_raw_settings.get("SplitToningBalance", config.CG_DEFAULT_BALANCE))

    tgt_rgb_pts, ref_lab_pts, ref_zone_weights = _prepare_clouds(
        ref_img=ref_img,
        tgt_img=target_img,
        ref_skin_mask=ref_skin_mask if skin_protect_active else None,
        tgt_skin_mask=target_skin_mask if skin_protect_active else None,
        n_samples=config.OPT_NUM_SAMPLES,
        seed=config.OPT_SEED,
    )

    objective = _ZoneSWDObjective(
        ref_lab_pts=ref_lab_pts,
        ref_zone_weights=ref_zone_weights,
        num_projections=config.OPT_SWD_PROJECTIONS,
        global_weight=config.OPT_GLOBAL_SWD_WEIGHT,
        seed=config.OPT_SEED,
    )

    theta_init = settings_to_theta(v1_raw_settings, baseline=base, is_raw=opts.is_raw)

    # Only allow black lift if the reference actually has matte blacks (same safety guard as v1)
    ref_l_valid = ref_img.lab[..., 0][ref_img.valid_mask]
    allow_black_lift = bool(ref_l_valid.size > 0 and float(np.percentile(ref_l_valid, 5.0)) <= 45.0)
    if v1_raw_settings.get("ToneCurvePV2012", [0, 0, 255, 255])[1] > 0:
        allow_black_lift = True

    def project(t: np.ndarray) -> np.ndarray:
        return _project_theta_full(
            theta=t,
            theta_frozen=theta_init,
            active_mask=active_mask,
            baseline=base,
            options=opts,
            skin_protect_active=skin_protect_active,
            allow_black_lift=allow_black_lift,
        )

    best_theta, init_loss, final_loss, iters, elapsed_s = _run_adam_optimization(
        tgt_rgb_pts=tgt_rgb_pts,
        objective=objective,
        theta_init=theta_init,
        active_mask=active_mask,
        project_fn=project,
        blending=float(blending),
        balance=float(balance),
        reg_lambda=config.OPT_REG_LAMBDA,
        curve_smooth_lambda=config.OPT_CURVE_SMOOTH_LAMBDA,
        max_iters=max_iters,
        time_budget_s=time_budget_s,
        lr=config.OPT_LR,
        patience=config.OPT_PATIENCE,
    )

    improved = final_loss < init_loss - 1e-4
    if not improved:
        return OptimizationResult(
            settings=dict(v1_raw_settings),
            initial_loss=round(init_loss, 4),
            final_loss=round(final_loss, 4),
            iterations=iters,
            elapsed_s=round(elapsed_s, 4),
            improved=False,
        )

    opt_settings = theta_to_settings(
        best_theta,
        baseline=base,
        options=opts,
        blending=blending,
        balance=balance,
    )
    # Preserve non-differentiable groups (e.g. Effects: Vignette/Grain) from v1 untouched
    merged = dict(v1_raw_settings)
    merged.update(opt_settings)
    return OptimizationResult(
        settings=merged,
        initial_loss=round(init_loss, 4),
        final_loss=round(final_loss, 4),
        iterations=iters,
        elapsed_s=round(elapsed_s, 4),
        improved=True,
    )


# ---------------------------------------------------------------------------
# Public API 2: Closed-Loop Refinement (FR-15)
# ---------------------------------------------------------------------------
def _compose_curves(curr_curve: Any, delta_ys_01: np.ndarray, strength_scale: float) -> list[int]:
    """Compose monotonic curves `C_new(x) = C_delta(C_curr(x))` smoothly."""
    clean_curr = sanitize_curve(curr_curve)
    xs_c = np.array(clean_curr[0::2], dtype=np.float64) / 255.0
    ys_c = np.array(clean_curr[1::2], dtype=np.float64) / 255.0
    curr_at_anchors = np.clip(_pchip_eval(xs_c, ys_c, CURVE_ANCHORS_01), 0.0, 1.0)

    # Blend delta curve toward identity by strength_scale
    d_ys = CURVE_ANCHORS_01 + strength_scale * (delta_ys_01 - CURVE_ANCHORS_01)
    composed_01 = np.clip(_pchip_eval(CURVE_ANCHORS_01, d_ys, curr_at_anchors), 0.0, 1.0)

    ys_255 = np.clip(np.round(composed_01 * 255.0), 0.0, 255.0)
    if float(np.max(np.abs(ys_255 - CURVE_ANCHORS_255))) < config.TONE_CURVE_RESIDUAL_EPS:
        return list(config.TONE_DEFAULT_CURVE)

    flat: list[int] = []
    for x, y in zip(config.TONE_CURVE_ANCHORS, ys_255):
        flat.extend([int(x), int(y)])
    return sanitize_curve(flat)


def _compose_settings_with_delta(
    current: dict[str, Any],
    delta_theta: np.ndarray,
    baseline: dict[str, Any],
    options: config.AnalysisOptions,
    skin_protect_active: bool,
    step_scale: float,
) -> dict[str, Any]:
    """Compose `current_settings + step_scale * delta_theta` and clamp relative to `baseline`."""
    composed = dict(current)

    if options.group_enabled("tone"):
        composed["Exposure2012"] = float(current.get("Exposure2012", 0.0)) + step_scale * float(delta_theta[IDX_EXPOSURE])
        composed["Contrast2012"] = float(current.get("Contrast2012", 0.0)) + step_scale * float(delta_theta[IDX_CONTRAST])
        composed["Highlights2012"] = float(current.get("Highlights2012", 0.0)) + step_scale * float(delta_theta[IDX_HIGHLIGHTS])
        composed["Shadows2012"] = float(current.get("Shadows2012", 0.0)) + step_scale * float(delta_theta[IDX_SHADOWS])
        composed["Whites2012"] = float(current.get("Whites2012", 0.0)) + step_scale * float(delta_theta[IDX_WHITES])
        composed["Blacks2012"] = float(current.get("Blacks2012", 0.0)) + step_scale * float(delta_theta[IDX_BLACKS])

        curr_curve = current.get("ToneCurvePV2012", list(config.TONE_DEFAULT_CURVE))
        new_curve = _compose_curves(curr_curve, delta_theta[SLICE_CURVE], step_scale)
        composed["ToneCurvePV2012"] = new_curve
        composed["ToneCurveName2012"] = "Linear" if new_curve == list(config.TONE_DEFAULT_CURVE) else "Custom"
        composed["EnableToneCurve"] = True

    if options.group_enabled("wb"):
        da = step_scale * float(delta_theta[IDX_WB_DA])
        db = step_scale * float(delta_theta[IDX_WB_DB])
        if options.is_raw:
            curr_temp = max(
                2000.0,
                min(50000.0, float(current.get("Temperature", baseline.get("Temperature", config.WB_DEFAULT_BASELINE_TEMP)))),
            )
            curr_tint = float(current.get("Tint", baseline.get("Tint", config.WB_DEFAULT_BASELINE_TINT)))
            curr_mired = 1_000_000.0 / curr_temp
            new_mired = max(
                1_000_000.0 / 50000.0,
                min(1_000_000.0 / 2000.0, curr_mired - db * config.WB_MIRED_PER_LAB_B),
            )
            composed["Temperature"] = 1_000_000.0 / new_mired
            composed["Tint"] = curr_tint + da * config.WB_TINT_PER_LAB_A
            composed["WhiteBalance"] = "Custom"
        else:
            curr_it = float(current.get("IncrementalTemperature", baseline.get("IncrementalTemperature", 0.0)))
            curr_itint = float(current.get("IncrementalTint", baseline.get("IncrementalTint", 0.0)))
            composed["IncrementalTemperature"] = curr_it + db * config.WB_INC_TEMP_PER_LAB_B
            composed["IncrementalTint"] = curr_itint + da * config.WB_INC_TINT_PER_LAB_A

    if options.group_enabled("color_grading"):
        composed["EnableSplitToning"] = True
        for (hue_k, sat_k, lum_k, idx_a, idx_b, idx_l, ref_l) in (
            ("SplitToningShadowHue", "SplitToningShadowSaturation", "ColorGradeShadowLum", IDX_CG_SH_A, IDX_CG_SH_B, IDX_CG_SH_LUM, 35.0),
            ("ColorGradeMidtoneHue", "ColorGradeMidtoneSat", "ColorGradeMidtoneLum", IDX_CG_MID_A, IDX_CG_MID_B, IDX_CG_MID_LUM, 50.0),
            ("SplitToningHighlightHue", "SplitToningHighlightSaturation", "ColorGradeHighlightLum", IDX_CG_HI_A, IDX_CG_HI_B, IDX_CG_HI_LUM, 70.0),
        ):
            cur_sat = float(current.get(sat_k, 0.0))
            cur_hue = float(current.get(hue_k, 0.0))
            if cur_sat > 1e-4:
                ua, ub = hsv_hue_to_lab_unit_ab(cur_hue)
                cur_mag = (cur_sat / 100.0) * config.CG_LAB_CHROMA_AT_FULL_SAT
                ca, cb = cur_mag * ua, cur_mag * ub
            else:
                ca, cb = 0.0, 0.0
            ca += step_scale * float(delta_theta[idx_a])
            cb += step_scale * float(delta_theta[idx_b])
            mag = math.hypot(ca, cb)
            sat = (mag / config.CG_LAB_CHROMA_AT_FULL_SAT) * 100.0
            if sat < config.CG_SAT_NOISE_FLOOR:
                composed[hue_k] = 0
                composed[sat_k] = 0
            else:
                composed[hue_k] = int(round(lab_ab_to_hsv_hue_deg(ca, cb, ref_l=ref_l))) % 360
                composed[sat_k] = int(round(sat))
            new_lum = float(current.get(lum_k, 0.0)) + step_scale * float(delta_theta[idx_l])
            if abs(new_lum) >= 2.0 or lum_k in current:
                composed[lum_k] = new_lum

    if options.group_enabled("saturation"):
        composed["Vibrance"] = float(current.get("Vibrance", 0.0)) + step_scale * float(delta_theta[IDX_VIBRANCE])
        composed["Saturation"] = float(current.get("Saturation", 0.0)) + step_scale * float(delta_theta[IDX_SATURATION])

    if options.group_enabled("hsl"):
        composed["EnableColorAdjustments"] = True
        for i, band in enumerate(config.HSL_BAND_NAMES):
            for prefix, sl in (
                ("HueAdjustment", SLICE_HSL_HUE),
                ("SaturationAdjustment", SLICE_HSL_SAT),
                ("LuminanceAdjustment", SLICE_HSL_LUM),
            ):
                k = f"{prefix}{band}"
                d_val = step_scale * float(delta_theta[sl.start + i])
                if abs(d_val) >= 0.5 or k in current:
                    composed[k] = float(current.get(k, 0.0)) + d_val

    # Clamp against original baseline with strength=1.0 (strength was already applied to delta & current!)
    unit_opts = replace(options, strength=1.0)
    final_settings, _ = finalize_settings(
        raw_settings=composed,
        baseline=baseline,
        options=unit_opts,
        source="pixel",
        effective_skin_protect=skin_protect_active,
    )
    return final_settings


def refine_rendered_settings(
    ref_img: LoadedImage,
    rendered_img: LoadedImage,
    current_settings: dict[str, Any],
    baseline: dict[str, Any] | None = None,
    options: config.AnalysisOptions | None = None,
    ref_skin_mask: np.ndarray | None = None,
    rendered_skin_mask: np.ndarray | None = None,
    skin_protect_active: bool = False,
    active_hsl_bands: set[str] | None = None,
    prev_swd: float | None = None,
) -> RefineResult:
    """Closed-loop refinement pass (FR-15): compute bounded residual correction on rendered preview."""
    t0 = time.perf_counter()
    opts = options or config.AnalysisOptions()
    base = baseline or {}

    curr_metrics = compute_zone_swd(ref_img, rendered_img)
    curr_zone_swd = float(curr_metrics.overall)
    curr_global_swd = float(curr_metrics.global_lab)

    # Stop early if strength == 0 or previous pass already stopped improving
    if opts.strength <= 1e-4:
        return RefineResult(
            settings=dict(current_settings),
            should_apply=False,
            converged=True,
            reason="Kekuatan 0%; tidak ada koreksi yang diterapkan.",
            current_swd=round(curr_zone_swd, 4),
            current_global_swd=round(curr_global_swd, 4),
            predicted_swd=round(curr_zone_swd, 4),
            predicted_global_swd=round(curr_global_swd, 4),
            predicted_improvement_pct=0.0,
            elapsed_s=round(time.perf_counter() - t0, 4),
            iterations=0,
        )

    if prev_swd is not None and prev_swd > 1e-6:
        actual_gain = reduction_percent(prev_swd, curr_zone_swd)
        if actual_gain < config.REFINE_MIN_IMPROVEMENT_PCT:
            return RefineResult(
                settings=dict(current_settings),
                should_apply=False,
                converged=True,
                reason=f"Perbaikan aktual ({actual_gain:+.1f}%) di bawah ambang {config.REFINE_MIN_IMPROVEMENT_PCT:.1f}%; loop berhenti.",
                current_swd=round(curr_zone_swd, 4),
                current_global_swd=round(curr_global_swd, 4),
                predicted_swd=round(curr_zone_swd, 4),
                predicted_global_swd=round(curr_global_swd, 4),
                predicted_improvement_pct=round(actual_gain, 2),
                elapsed_s=round(time.perf_counter() - t0, 4),
                iterations=0,
            )

    active_mask = _build_active_mask(opts, active_hsl_bands)
    if not np.any(active_mask):
        return RefineResult(
            settings=dict(current_settings),
            should_apply=False,
            converged=True,
            reason="Tidak ada grup slider aktif untuk dikoreksi.",
            current_swd=round(curr_zone_swd, 4),
            current_global_swd=round(curr_global_swd, 4),
            predicted_swd=round(curr_zone_swd, 4),
            predicted_global_swd=round(curr_global_swd, 4),
            predicted_improvement_pct=0.0,
            elapsed_s=round(time.perf_counter() - t0, 4),
            iterations=0,
        )

    blending = float(current_settings.get("ColorGradeBlending", config.CG_DEFAULT_BLENDING))
    balance = float(current_settings.get("SplitToningBalance", config.CG_DEFAULT_BALANCE))

    rend_rgb_pts, ref_lab_pts, ref_zone_weights = _prepare_clouds(
        ref_img=ref_img,
        tgt_img=rendered_img,
        ref_skin_mask=ref_skin_mask if skin_protect_active else None,
        tgt_skin_mask=rendered_skin_mask if skin_protect_active else None,
        n_samples=config.OPT_NUM_SAMPLES,
        seed=config.OPT_SEED + 7,
    )

    objective = _ZoneSWDObjective(
        ref_lab_pts=ref_lab_pts,
        ref_zone_weights=ref_zone_weights,
        num_projections=config.OPT_SWD_PROJECTIONS,
        global_weight=config.OPT_GLOBAL_SWD_WEIGHT,
        seed=config.OPT_SEED + 7,
    )

    delta_init = neutral_theta()

    def project_delta(t: np.ndarray) -> np.ndarray:
        return _project_delta_theta(t, active_mask=active_mask, skin_protect_active=skin_protect_active)

    best_delta, _, _, iters, _ = _run_adam_optimization(
        tgt_rgb_pts=rend_rgb_pts,
        objective=objective,
        theta_init=delta_init,
        active_mask=active_mask,
        project_fn=project_delta,
        blending=blending,
        balance=balance,
        reg_lambda=config.REFINE_REG_LAMBDA,
        curve_smooth_lambda=config.OPT_CURVE_SMOOTH_LAMBDA * 1.5,
        max_iters=config.REFINE_OPT_ITERS,
        time_budget_s=config.REFINE_TIME_BUDGET_S,
        lr=config.OPT_LR * 0.75,
        patience=12,
    )

    # Apply damping η and user strength scaling to the residual delta
    step_scale = config.REFINE_STEP_DAMPING * opts.strength
    damped_delta = neutral_theta() + step_scale * (best_delta - neutral_theta())
    damped_delta_settings = theta_to_settings(
        damped_delta,
        baseline={},
        options=replace(opts, is_raw=False),  # residual delta applied directly to rendered preview
        blending=int(round(blending)),
        balance=int(round(balance)),
    )
    pred_rgb = simulate_settings(rendered_img.rgb, damped_delta_settings, baseline={})
    pred_metrics = compute_zone_swd(ref_img, pred_rgb)
    pred_zone_swd = float(pred_metrics.overall)
    pred_global_swd = float(pred_metrics.global_lab)

    # Measure combined improvement (zone + global) so pure luminance shifts aren't discarded unfairly
    pred_zone_gain = reduction_percent(curr_zone_swd, pred_zone_swd)
    pred_global_gain = reduction_percent(curr_global_swd, pred_global_swd)
    effective_gain = 0.65 * pred_zone_gain + 0.35 * pred_global_gain

    refined_settings = _compose_settings_with_delta(
        current=current_settings,
        delta_theta=best_delta,
        baseline=base,
        options=opts,
        skin_protect_active=skin_protect_active,
        step_scale=step_scale,
    )

    changed_any = refined_settings != current_settings
    if not changed_any or effective_gain < config.REFINE_MIN_IMPROVEMENT_PCT:
        return RefineResult(
            settings=dict(current_settings),
            should_apply=False,
            converged=True,
            reason=(
                "Slider sudah konvergen (tidak ada perubahan signifikan)."
                if not changed_any
                else f"Prediksi perbaikan ({effective_gain:+.1f}%) di bawah ambang {config.REFINE_MIN_IMPROVEMENT_PCT:.1f}%."
            ),
            current_swd=round(curr_zone_swd, 4),
            current_global_swd=round(curr_global_swd, 4),
            predicted_swd=round(pred_zone_swd, 4),
            predicted_global_swd=round(pred_global_swd, 4),
            predicted_improvement_pct=round(effective_gain, 2),
            elapsed_s=round(time.perf_counter() - t0, 4),
            iterations=iters,
        )

    return RefineResult(
        settings=refined_settings,
        should_apply=True,
        converged=False,
        reason=f"Koreksi closed-loop siap diterapkan (prediksi perbaikan {effective_gain:+.1f}%).",
        current_swd=round(curr_zone_swd, 4),
        current_global_swd=round(curr_global_swd, 4),
        predicted_swd=round(pred_zone_swd, 4),
        predicted_global_swd=round(pred_global_swd, 4),
        predicted_improvement_pct=round(effective_gain, 2),
        elapsed_s=round(time.perf_counter() - t0, 4),
        iterations=iters,
    )
