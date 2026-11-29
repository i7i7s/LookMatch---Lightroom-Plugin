"""End-to-end LookMatch v1 analysis pipeline orchestrator (PRD §9.2)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.cache import load_ref_cache, save_ref_cache
from lookmatch.estimators.color_grading import estimate_color_grading
from lookmatch.estimators.effects import estimate_effects
from lookmatch.estimators.hsl import estimate_hsl
from lookmatch.estimators.presence_rgb import estimate_clarity, estimate_rgb_curves_residual
from lookmatch.estimators.saturation import estimate_saturation
from lookmatch.estimators.skin import detect_skin_mask
from lookmatch.estimators.tone import estimate_tone
from lookmatch.estimators.white_balance import estimate_white_balance
from lookmatch.idol_presets import apply_quick_modifiers
from lookmatch.io import ImageLoadError, LoadedImage, from_rgb_array, load_image
from lookmatch.metrics import compute_zone_swd, reduction_percent
from lookmatch.optimizer import optimize_from_v1, refine_rendered_settings
from lookmatch.params import finalize_settings, get_ui_group_keys
from lookmatch.scene_adapt import detect_target_scene
from lookmatch.simulate import (
    apply_color_grading_stage,
    apply_saturation_stage,
    apply_tone_stage,
    apply_wb_stage,
    simulate_settings,
)
from lookmatch.xmp import read_xmp_from_file


def analyze_images(
    ref_img: LoadedImage,
    target_img: LoadedImage,
    baseline: dict[str, Any] | None = None,
    options: config.AnalysisOptions | None = None,
    xmp_settings: dict[str, Any] | None = None,
    extra_warnings: list[str] | None = None,
    precomputed_ref_skin_mask: np.ndarray | None = None,
) -> dict[str, Any]:
    """Run LookMatch v1 analysis on in-memory LoadedImages and return result contract dict."""
    opts = options or config.AnalysisOptions()
    base = baseline or {}
    warnings: list[str] = list(extra_warnings or [])

    # Shortcut: embedded XMP Camera Raw settings (FR-04 / FR-05)
    if opts.use_xmp and xmp_settings:
        final_settings, warnings = finalize_settings(
            raw_settings=xmp_settings,
            baseline=base,
            options=opts,
            warnings=warnings,
            source="xmp",
            effective_skin_protect=(opts.skin_protect_mode == "on"),
        )
        return {
            "version": config.SCHEMA_VERSION,
            "source": "xmp",
            "confidence": 1.0,
            "settings": final_settings,
            "warnings": warnings,
            "meta": {
                "skin_fraction": 0.0,
                "skin_protect_applied": opts.skin_protect_mode == "on",
                "group_keys": get_ui_group_keys(),
            },
        }

    confidence = config.CONFIDENCE_BASE

    # Resolution & clipping checks
    if ref_img.min_orig_dim < config.LOW_RES_WARNING_PX:
        warnings.append(
            f"Resolusi referensi kecil ({ref_img.orig_width}x{ref_img.orig_height} px); estimasi mungkin kurang akurat"
        )
        confidence -= config.CONFIDENCE_LOW_RES_PENALTY

    ref_valid_frac = float(ref_img.valid_mask.mean()) if ref_img.valid_mask.size > 0 else 0.0
    tgt_valid_frac = float(target_img.valid_mask.mean()) if target_img.valid_mask.size > 0 else 0.0
    if min(ref_valid_frac, tgt_valid_frac) < config.CONFIDENCE_FEW_VALID_THRESHOLD:
        warnings.append("Banyak piksel clipping pada referensi atau target; estimasi kurang stabil")
        confidence -= config.CONFIDENCE_FEW_VALID_PENALTY

    # Step 2: Skin masking (FR-11, PRD §9.2 #2)
    # In "auto" mode, skin protection turns ON automatically when target skin fraction > 3%.
    skin_mode = opts.skin_protect_mode
    tgt_skin_res = detect_skin_mask(target_img.rgb)
    tgt_skin_fraction = round(tgt_skin_res.fraction, 4)

    if skin_mode == "on":
        skin_protect_active = True
    elif skin_mode == "auto":
        skin_protect_active = tgt_skin_res.has_significant_skin
    else:
        skin_protect_active = False

    if skin_protect_active:
        ref_skin_mask = (
            precomputed_ref_skin_mask
            if precomputed_ref_skin_mask is not None
            else detect_skin_mask(ref_img.rgb).mask
        )
        tgt_skin_mask = tgt_skin_res.mask
    else:
        ref_skin_mask = None
        tgt_skin_mask = None

    raw_settings: dict[str, Any] = {}
    work_rgb = target_img.rgb.copy()
    work_img = target_img

    # Step 3: Tone / Luminance (PRD §9.2 #3)
    if opts.group_enabled("tone"):
        tone_settings = estimate_tone(ref_img, work_img)
        raw_settings.update(tone_settings)
        work_rgb = apply_tone_stage(work_rgb, tone_settings)
        work_img = from_rgb_array(work_rgb, orig_size=(target_img.orig_width, target_img.orig_height))
        if skin_protect_active:
            tgt_skin_mask = detect_skin_mask(work_rgb).mask

    # Step 4: Global White Balance (PRD §9.2 #4)
    if opts.group_enabled("wb"):
        wb_settings, wb_diag = estimate_white_balance(
            ref_img,
            work_img,
            baseline=base,
            ref_skin_mask=ref_skin_mask,
            target_skin_mask=tgt_skin_mask,
            is_raw=opts.is_raw,
        )
        raw_settings.update(wb_settings)
        if not wb_diag.get("strict_neutral", True):
            warnings.append("Piksel near-neutral sedikit; estimasi White Balance memakai fallback chroma lebih lebar")
            confidence -= config.CONFIDENCE_FEW_NEUTRAL_PENALTY
        work_rgb = apply_wb_stage(work_rgb, wb_settings, baseline=base)
        work_img = from_rgb_array(work_rgb, orig_size=(target_img.orig_width, target_img.orig_height))
        if skin_protect_active:
            tgt_skin_mask = detect_skin_mask(work_rgb).mask

    # Step 5: Color Grading per zone (PRD §9.2 #5)
    if opts.group_enabled("color_grading"):
        cg_settings = estimate_color_grading(
            ref_img,
            work_img,
            ref_skin_mask=ref_skin_mask,
            target_skin_mask=tgt_skin_mask,
        )
        # When WB already ran on midtone neutrals, cap residual Midtone CG so WB clamp
        # overflow or colored clothing edges do not tint the entire midtone/shirt
        if opts.group_enabled("wb") and cg_settings.get("ColorGradeMidtoneSat", 0) > config.CG_MIDTONE_RESIDUAL_CAP:
            cg_settings["ColorGradeMidtoneSat"] = config.CG_MIDTONE_RESIDUAL_CAP
        raw_settings.update(cg_settings)
        work_rgb = apply_color_grading_stage(work_rgb, cg_settings)
        work_img = from_rgb_array(work_rgb, orig_size=(target_img.orig_width, target_img.orig_height))

    # Step 7 (applied before HSL residual): Global Vibrance & Saturation (PRD §9.2 #7)
    # Note: do NOT exclude skin from global chroma comparison, otherwise portraits
    # wearing gray/neutral clothes look desaturated and drain skin color on the target.
    if opts.group_enabled("saturation"):
        sat_settings = estimate_saturation(
            ref_img,
            work_img,
            ref_skin_mask=None,
            target_skin_mask=None,
        )
        raw_settings.update(sat_settings)
        work_rgb = apply_saturation_stage(work_rgb, sat_settings)
        work_img = from_rgb_array(work_rgb, orig_size=(target_img.orig_width, target_img.orig_height))

    # Step 6: Per-band HSL (PRD §9.2 #6)
    matched_hsl_bands: set[str] = set()
    if opts.group_enabled("hsl"):
        hsl_settings, hsl_diag = estimate_hsl(
            ref_img,
            work_img,
            ref_skin_mask=ref_skin_mask,
            target_skin_mask=tgt_skin_mask,
        )
        raw_settings.update(hsl_settings)
        matched_hsl_bands = set(hsl_diag.get("matched_bands", []))
        if hsl_diag["ref_active_bands"] < config.CONFIDENCE_MONOCHROME_MIN_BANDS:
            warnings.append("Referensi didominasi satu warna; estimasi HSL kurang akurat")
            confidence -= config.CONFIDENCE_MONOCHROME_PENALTY

    # Step 8: Optional Effects — Vignette & Grain (PRD §9.2 #8, P1)
    if opts.group_enabled("effects"):
        effects_settings, _ = estimate_effects(ref_img, target_img)
        raw_settings.update(effects_settings)

    # Step 8a (Phase 5B-1, optional): v2+ Clarity2012 & residual RGB channel curves
    if opts.estimate_v2 and opts.group_enabled("tone"):
        clarity_est = estimate_clarity(ref_img, target_img)
        if clarity_est != 0:
            raw_settings["Clarity2012"] = clarity_est
        rgb_curves = estimate_rgb_curves_residual(
            ref_img,
            work_img,
            ref_skin_mask=ref_skin_mask,
            target_skin_mask=tgt_skin_mask,
        )
        if rgb_curves:
            raw_settings.update(rgb_curves)

    # Step 8b: Differentiable Simulator Optimization initialized from v1 (PRD §9.3)
    opt_meta: dict[str, Any] = {
        "enabled": bool(opts.optimize),
        "improved": False,
        "iterations": 0,
    }
    if opts.optimize:
        opt_res = optimize_from_v1(
            ref_img=ref_img,
            target_img=target_img,
            v1_raw_settings=raw_settings,
            baseline=base,
            options=opts,
            ref_skin_mask=ref_skin_mask,
            target_skin_mask=tgt_skin_res.mask if skin_protect_active else None,
            skin_protect_active=skin_protect_active,
            active_hsl_bands=matched_hsl_bands,
        )
        raw_settings = opt_res.settings
        opt_meta = {
            "enabled": True,
            "improved": opt_res.improved,
            "iterations": opt_res.iterations,
            "initial_loss": opt_res.initial_loss,
            "final_loss": opt_res.final_loss,
        }

    # Step 8c (Phase 5B-4): Composable Quick Effect Modifiers on Reference mode
    scene_meta: dict[str, Any] | None = None
    mod_meta: dict[str, Any] | None = None
    if opts.has_active_modifiers():
        scene_profile = detect_target_scene(target_img)
        scene_meta = scene_profile.to_dict()
        raw_settings, mod_meta = apply_quick_modifiers(
            raw_settings=raw_settings,
            options=opts,
            scene_info=scene_meta,
        )

    # Step 9: Post-processing (strength, clamp, key verification)
    final_settings, warnings = finalize_settings(
        raw_settings=raw_settings,
        baseline=base,
        options=opts,
        warnings=warnings,
        source="pixel",
        effective_skin_protect=skin_protect_active,
    )

    confidence = round(max(config.CONFIDENCE_MIN_VALUE, min(1.0, confidence)), 2)

    meta_out: dict[str, Any] = {
        "skin_fraction": tgt_skin_fraction,
        "skin_protect_applied": skin_protect_active,
        "idol_skin_guard": bool(opts.idol_skin_guard),
        "group_keys": get_ui_group_keys(),
        "optimizer": opt_meta,
    }
    if mod_meta is not None:
        meta_out["modifiers"] = mod_meta
    if scene_meta is not None:
        meta_out["scene"] = scene_meta

    return {
        "version": config.SCHEMA_VERSION,
        "source": "pixel",
        "confidence": confidence,
        "settings": final_settings,
        "warnings": warnings,
        "meta": meta_out,
    }


def analyze_paths(
    ref_path: str | Path,
    target_path: str | Path,
    baseline: dict[str, Any] | None = None,
    options: config.AnalysisOptions | None = None,
    ref_cache_path: str | Path | None = None,
) -> dict[str, Any]:
    """Analyze reference & target image files from disk (checking XMP shortcut & optional ref cache)."""
    opts = options or config.AnalysisOptions()
    ref_p = Path(ref_path)
    tgt_p = Path(target_path)

    if not ref_p.is_file():
        raise ImageLoadError(f"File referensi tidak ditemukan: {ref_p}")
    if not tgt_p.is_file():
        raise ImageLoadError(f"File target tidak ditemukan: {tgt_p}")

    cached = load_ref_cache(ref_cache_path, ref_p) if ref_cache_path else None

    # Step 0 (FR-04/FR-05): check XMP crs: block before pixel analysis
    if cached is not None:
        xmp_settings = dict(cached.xmp_settings)
        xmp_warnings = list(cached.xmp_warnings)
    else:
        xmp_settings, xmp_warnings = read_xmp_from_file(ref_p)

    if opts.use_xmp and xmp_settings:
        if ref_cache_path and cached is None:
            save_ref_cache(
                cache_path=ref_cache_path,
                ref_path=ref_p,
                xmp_settings=xmp_settings,
                xmp_warnings=xmp_warnings,
            )
        final_settings, warnings = finalize_settings(
            raw_settings=xmp_settings,
            baseline=baseline,
            options=opts,
            warnings=xmp_warnings,
            source="xmp",
            effective_skin_protect=(opts.skin_protect_mode == "on"),
        )
        return {
            "version": config.SCHEMA_VERSION,
            "source": "xmp",
            "confidence": 1.0,
            "settings": final_settings,
            "warnings": warnings,
            "meta": {
                "skin_fraction": 0.0,
                "skin_protect_applied": opts.skin_protect_mode == "on",
                "group_keys": get_ui_group_keys(),
            },
        }

    if cached is not None and cached.has_pixels and cached.ref_img is not None:
        ref_img = cached.ref_img
        ref_skin_mask = cached.ref_skin_mask
    else:
        ref_img = load_image(ref_p, long_edge=config.ANALYSIS_LONG_EDGE)
        ref_skin_mask = detect_skin_mask(ref_img.rgb).mask
        if ref_cache_path:
            save_ref_cache(
                cache_path=ref_cache_path,
                ref_path=ref_p,
                xmp_settings=xmp_settings,
                xmp_warnings=xmp_warnings,
                ref_img=ref_img,
                ref_skin_mask=ref_skin_mask,
            )

    target_img = load_image(tgt_p, long_edge=config.ANALYSIS_LONG_EDGE)

    return analyze_images(
        ref_img=ref_img,
        target_img=target_img,
        baseline=baseline,
        options=opts,
        xmp_settings=None,
        extra_warnings=xmp_warnings if opts.use_xmp else [],
        precomputed_ref_skin_mask=ref_skin_mask,
    )


def refine_paths(
    ref_path: str | Path,
    rendered_path: str | Path,
    current_settings: dict[str, Any],
    baseline: dict[str, Any] | None = None,
    options: config.AnalysisOptions | None = None,
    ref_cache_path: str | Path | None = None,
    prev_swd: float | None = None,
) -> dict[str, Any]:
    """Closed-loop refinement mode (FR-15): refine applied sliders from Lightroom's rendered preview."""
    opts = options or config.AnalysisOptions()
    ref_p = Path(ref_path)
    rend_p = Path(rendered_path)

    if not ref_p.is_file():
        raise ImageLoadError(f"File referensi tidak ditemukan: {ref_p}")
    if not rend_p.is_file():
        raise ImageLoadError(f"File preview hasil render tidak ditemukan: {rend_p}")

    cached = load_ref_cache(ref_cache_path, ref_p) if ref_cache_path else None
    if cached is not None and cached.has_pixels and cached.ref_img is not None:
        ref_img = cached.ref_img
        ref_skin_mask = cached.ref_skin_mask
    else:
        ref_img = load_image(ref_p, long_edge=config.ANALYSIS_LONG_EDGE)
        ref_skin_mask = detect_skin_mask(ref_img.rgb).mask
        if ref_cache_path:
            xmp_s, xmp_w = read_xmp_from_file(ref_p)
            save_ref_cache(
                cache_path=ref_cache_path,
                ref_path=ref_p,
                xmp_settings=xmp_s,
                xmp_warnings=xmp_w,
                ref_img=ref_img,
                ref_skin_mask=ref_skin_mask,
            )

    rendered_img = load_image(rend_p, long_edge=config.ANALYSIS_LONG_EDGE)

    rend_skin_res = detect_skin_mask(rendered_img.rgb)
    skin_mode = opts.skin_protect_mode
    if skin_mode == "on":
        skin_protect_active = True
    elif skin_mode == "auto":
        skin_protect_active = rend_skin_res.has_significant_skin
    else:
        skin_protect_active = False

    matched_hsl_bands: set[str] = set()
    if opts.group_enabled("hsl"):
        _, hsl_diag = estimate_hsl(
            ref_img,
            rendered_img,
            ref_skin_mask=ref_skin_mask if skin_protect_active else None,
            target_skin_mask=rend_skin_res.mask if skin_protect_active else None,
        )
        matched_hsl_bands = set(hsl_diag.get("matched_bands", []))

    res = refine_rendered_settings(
        ref_img=ref_img,
        rendered_img=rendered_img,
        current_settings=current_settings,
        baseline=baseline,
        options=opts,
        ref_skin_mask=ref_skin_mask if skin_protect_active else None,
        rendered_skin_mask=rend_skin_res.mask if skin_protect_active else None,
        skin_protect_active=skin_protect_active,
        active_hsl_bands=matched_hsl_bands,
        prev_swd=prev_swd,
    )

    warnings: list[str] = []
    confidence = config.CONFIDENCE_BASE
    if ref_img.min_orig_dim < config.LOW_RES_WARNING_PX:
        warnings.append(
            f"Resolusi referensi kecil ({ref_img.orig_width}x{ref_img.orig_height} px); estimasi mungkin kurang akurat"
        )
        confidence -= config.CONFIDENCE_LOW_RES_PENALTY
    confidence = round(max(config.CONFIDENCE_MIN_VALUE, min(1.0, confidence)), 2)

    return {
        "version": config.SCHEMA_VERSION,
        "source": "refine",
        "confidence": confidence,
        "settings": res.settings,
        "warnings": warnings,
        "refine": {
            "should_apply": res.should_apply,
            "converged": res.converged,
            "reason": res.reason,
            "current_swd": res.current_swd,
            "current_global_swd": res.current_global_swd,
            "predicted_swd": res.predicted_swd,
            "predicted_global_swd": res.predicted_global_swd,
            "predicted_improvement_pct": res.predicted_improvement_pct,
            "iterations": res.iterations,
            "elapsed_s": res.elapsed_s,
        },
        "meta": {
            "skin_fraction": round(rend_skin_res.fraction, 4),
            "skin_protect_applied": skin_protect_active,
            "group_keys": get_ui_group_keys(),
        },
    }
