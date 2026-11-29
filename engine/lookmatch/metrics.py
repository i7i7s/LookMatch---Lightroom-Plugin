"""Per-zone Sliced Wasserstein Distance (SWD) in CIELAB for objective evaluation (PRD §12)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from lookmatch import config
from lookmatch.io import LoadedImage, rgb_to_lab


def _wasserstein_1d(u: np.ndarray, v: np.ndarray) -> float:
    """Exact 1D Wasserstein-1 (Earth Mover's) distance between empirical samples."""
    u_s = np.sort(u)
    v_s = np.sort(v)
    if u_s.shape[0] == v_s.shape[0]:
        return float(np.mean(np.abs(u_s - v_s)))
    all_vals = np.concatenate((u_s, v_s))
    all_vals.sort(kind="mergesort")
    deltas = np.diff(all_vals)
    u_cdf = np.searchsorted(u_s, all_vals[:-1], side="right") / float(u_s.size)
    v_cdf = np.searchsorted(v_s, all_vals[:-1], side="right") / float(v_s.size)
    return float(np.sum(np.abs(u_cdf - v_cdf) * deltas))


@dataclass(frozen=True)
class ZoneSWDResult:
    """Per-zone and aggregate Sliced Wasserstein Distance in CIELAB."""

    shadows: float | None
    midtones: float | None
    highlights: float | None
    overall: float
    global_lab: float

    def to_dict(self) -> dict[str, float | None]:
        return {
            "shadows": None if self.shadows is None else round(self.shadows, 4),
            "midtones": None if self.midtones is None else round(self.midtones, 4),
            "highlights": None if self.highlights is None else round(self.highlights, 4),
            "overall": round(self.overall, 4),
            "global_lab": round(self.global_lab, 4),
        }


def _unit_directions_3d(num_projections: int, seed: int) -> np.ndarray:
    """Generate deterministic unit vectors on the 3D sphere `(K, 3)`."""
    rng = np.random.default_rng(seed)
    vecs = rng.normal(size=(num_projections, 3))
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms = np.where(norms < 1e-8, 1.0, norms)
    return (vecs / norms).astype(np.float64)


def _subsample_points(pts: np.ndarray, max_samples: int, seed: int) -> np.ndarray:
    """Deterministically subsample `(N, 3)` points to at most `max_samples`."""
    if pts.shape[0] <= max_samples:
        return pts.astype(np.float64, copy=False)
    rng = np.random.default_rng(seed)
    idx = rng.choice(pts.shape[0], size=max_samples, replace=False)
    return pts[idx].astype(np.float64, copy=False)


def sliced_wasserstein_3d(
    pts_a: np.ndarray,
    pts_b: np.ndarray,
    num_projections: int = config.SWD_NUM_PROJECTIONS,
    max_samples: int = config.SWD_MAX_SAMPLES_PER_ZONE,
    seed: int = config.SWD_SEED,
) -> float | None:
    """Compute 3D Sliced Wasserstein-1 distance between two `(N, 3)` Lab point clouds."""
    if pts_a.shape[0] < 8 or pts_b.shape[0] < 8:
        return None

    a = _subsample_points(pts_a, max_samples, seed)
    b = _subsample_points(pts_b, max_samples, seed + 1)
    dirs = _unit_directions_3d(num_projections, seed + 2)

    proj_a = np.ascontiguousarray(dirs @ a.T)  # (K, Na)
    proj_b = np.ascontiguousarray(dirs @ b.T)  # (K, Nb)

    if proj_a.shape[1] == proj_b.shape[1]:
        u_s = np.sort(proj_a, axis=1)
        v_s = np.sort(proj_b, axis=1)
        return float(np.mean(np.abs(u_s - v_s)))

    total = 0.0
    for k in range(num_projections):
        total += _wasserstein_1d(proj_a[k], proj_b[k])
    return total / float(num_projections)


def _to_lab(img: LoadedImage | np.ndarray) -> np.ndarray:
    if isinstance(img, LoadedImage):
        return img.lab
    arr = np.asarray(img)
    if arr.dtype == np.uint8:
        arr = arr.astype(np.float32) / 255.0
    return rgb_to_lab(arr)


def compute_zone_swd(
    ref: LoadedImage | np.ndarray,
    candidate: LoadedImage | np.ndarray,
    num_projections: int = config.SWD_NUM_PROJECTIONS,
    seed: int = config.SWD_SEED,
) -> ZoneSWDResult:
    """Compute Sliced Wasserstein Distance per luminance zone (Shadows/Midtones/Highlights)."""
    ref_lab = _to_lab(ref)
    cand_lab = _to_lab(candidate)

    ref_l = ref_lab[..., 0]
    cand_l = cand_lab[..., 0]

    zones = [
        ("shadows", (ref_l < config.SHADOW_L_MAX), (cand_l < config.SHADOW_L_MAX)),
        (
            "midtones",
            (ref_l >= config.MIDTONE_L_MIN) & (ref_l <= config.MIDTONE_L_MAX),
            (cand_l >= config.MIDTONE_L_MIN) & (cand_l <= config.MIDTONE_L_MAX),
        ),
        ("highlights", (ref_l > config.HIGHLIGHT_L_MIN), (cand_l > config.HIGHLIGHT_L_MIN)),
    ]

    scores: dict[str, float | None] = {}
    weighted_sum = 0.0
    weight_total = 0.0

    for idx, (name, r_mask, c_mask) in enumerate(zones):
        r_pts = ref_lab[r_mask]
        c_pts = cand_lab[c_mask]
        d = sliced_wasserstein_3d(r_pts, c_pts, num_projections=num_projections, seed=seed + idx * 17)
        scores[name] = d
        if d is not None:
            w = float(r_pts.shape[0])
            weighted_sum += d * w
            weight_total += w

    global_d = sliced_wasserstein_3d(
        ref_lab.reshape(-1, 3),
        cand_lab.reshape(-1, 3),
        num_projections=num_projections,
        seed=seed + 99,
    )
    global_val = 0.0 if global_d is None else float(global_d)
    overall = (weighted_sum / weight_total) if weight_total > 0 else global_val

    return ZoneSWDResult(
        shadows=scores["shadows"],
        midtones=scores["midtones"],
        highlights=scores["highlights"],
        overall=overall,
        global_lab=global_val,
    )


def reduction_percent(baseline_dist: float, result_dist: float) -> float:
    """Percentage reduction from baseline distance to result distance (positive = improvement)."""
    if baseline_dist <= 1e-9:
        return 0.0
    return ((baseline_dist - result_dist) / baseline_dist) * 100.0
