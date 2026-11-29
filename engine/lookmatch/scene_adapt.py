"""Scene-aware target lighting detector and adaptive Idol preset engine (Phase 5B-3).

Analyzes target photo exposure, highlight headroom, shadow density, LED / mixed-light
color cast, and skin area so built-in Idol presets adapt intelligently to each frame
(theater, LED concert, backlit van/mall, direct flash, outdoor festival) instead of
blindly pasting static sliders.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from lookmatch import config
from lookmatch.estimators.hsl import compute_hsl_band_weights
from lookmatch.estimators.skin import detect_skin_mask
from lookmatch.idol_presets import (
    IdolPreset,
    apply_quick_modifiers,
    get_idol_preset,
)
from lookmatch.io import (
    ImageLoadError,
    LoadedImage,
    load_image,
    rgb_to_hsv_deg,
    robust_trimmed_mean,
)
from lookmatch.params import PARAM_SPECS, finalize_settings, get_ui_group_keys


@dataclass(frozen=True)
class SceneProfile:
    """Detected lighting and color-cast characteristics of a target image."""

    median_l: float
    p05_l: float
    p98_l: float
    shadow_ratio: float
    highlight_ratio: float
    is_low_light: bool
    has_highlight_clip: bool
    led_cast_type: str       # "blue_purple_led" | "magenta_red_led" | "green_fluorescent" | "warm_tungsten" | "neutral"
    cast_strength: float     # 0.0..1.0
    skin_fraction: float
    has_significant_skin: bool
    mean_cast_a: float
    mean_cast_b: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "median_l": round(self.median_l, 2),
            "p05_l": round(self.p05_l, 2),
            "p98_l": round(self.p98_l, 2),
            "shadow_ratio": round(self.shadow_ratio, 4),
            "highlight_ratio": round(self.highlight_ratio, 4),
            "is_low_light": self.is_low_light,
            "has_highlight_clip": self.has_highlight_clip,
            "led_cast_type": self.led_cast_type,
            "cast_strength": round(self.cast_strength, 3),
            "skin_fraction": round(self.skin_fraction, 4),
            "mean_cast_a": round(self.mean_cast_a, 2),
            "mean_cast_b": round(self.mean_cast_b, 2),
        }


def detect_target_scene(target_img: LoadedImage) -> SceneProfile:
    """Detect low-light, highlight clipping, LED/mixed-light color cast, and skin ratio."""
    l_chan = target_img.lab[..., 0]
    a_chan = target_img.lab[..., 1]
    b_chan = target_img.lab[..., 2]
    chroma = target_img.chroma

    l_flat = l_chan.ravel()
    if l_flat.size == 0:
        return SceneProfile(
            median_l=50.0,
            p05_l=5.0,
            p98_l=90.0,
            shadow_ratio=0.25,
            highlight_ratio=0.02,
            is_low_light=False,
            has_highlight_clip=False,
            led_cast_type="neutral",
            cast_strength=0.0,
            skin_fraction=0.0,
            has_significant_skin=False,
            mean_cast_a=0.0,
            mean_cast_b=0.0,
        )

    p05_l, median_l, p98_l = (float(v) for v in np.percentile(l_flat, (5.0, 50.0, 98.0)))
    shadow_ratio = float(np.mean(l_flat < config.SHADOW_L_MAX))
    highlight_ratio = float(np.mean(l_flat > 90.0))

    is_low_light = (median_l < config.SCENE_LOW_LIGHT_MEDIAN_L) or (shadow_ratio > config.SCENE_LOW_LIGHT_SHADOW_RATIO)
    has_highlight_clip = p98_l > config.SCENE_HIGHLIGHT_CLIP_P98_L

    skin_res = detect_skin_mask(target_img.rgb)
    non_skin = (~skin_res.mask) if int((~skin_res.mask).sum()) >= 64 else np.ones(target_img.shape, dtype=bool)

    # Measure ambient cast on mid-to-shadow non-skin pixels (excluding pure white/black clipping)
    mid_env = non_skin & (l_chan >= 10.0) & (l_chan <= 84.0)
    cast_mask = mid_env & (chroma <= 42.0)
    if int(cast_mask.sum()) < 48:
        cast_mask = mid_env
    if int(cast_mask.sum()) < 16:
        cast_mask = np.ones(target_img.shape, dtype=bool)

    mean_a = robust_trimmed_mean(a_chan[cast_mask])
    mean_b = robust_trimmed_mean(b_chan[cast_mask])

    # Measure chromatic LED dominance across the 8 Lightroom hue bands on non-skin pixels
    h_deg, _, _ = rgb_to_hsv_deg(target_img.rgb)
    band_weights = compute_hsl_band_weights(h_deg)  # (H, W, 8)
    vivid_mask = non_skin & (chroma >= 20.0) & (l_chan >= 12.0)
    total_non_skin = max(1.0, float(np.sum(non_skin)))

    band_fracs: dict[str, float] = {}
    if int(vivid_mask.sum()) >= 16:
        vw = band_weights[vivid_mask]
        for idx, bname in enumerate(config.HSL_BAND_NAMES):
            band_fracs[bname] = float(np.sum(vw[:, idx])) / total_non_skin
    else:
        for bname in config.HSL_BAND_NAMES:
            band_fracs[bname] = 0.0

    bp_frac = band_fracs["Blue"] + band_fracs["Purple"]
    mr_frac = band_fracs["Magenta"] + band_fracs["Red"]
    gr_frac = band_fracs["Green"] + 0.5 * band_fracs["Aqua"]
    yw_frac = band_fracs["Yellow"] + band_fracs["Orange"]

    # Score the 4 LED / mixed-lighting cast categories cleanly
    scores: dict[str, float] = {
        "blue_purple_led": 0.0,
        "magenta_red_led": 0.0,
        "green_fluorescent": 0.0,
        "warm_tungsten": 0.0,
    }

    if mean_b < -6.5 or (bp_frac > 0.20 and mean_b < -2.5):
        scores["blue_purple_led"] = max(0.0, (-mean_b - 5.0) / 14.0) + max(0.0, bp_frac - 0.18) * 1.8

    if (mean_a > 8.5 and mean_b < 5.0) or (mr_frac > 0.22 and mean_a > 4.5):
        scores["magenta_red_led"] = max(0.0, (mean_a - 6.5) / 14.0) + max(0.0, mr_frac - 0.18) * 1.8

    if mean_a < -5.5 or (mean_a < -3.2 and gr_frac > 0.14 and median_l < 68.0):
        scores["green_fluorescent"] = max(0.0, (-mean_a - 4.0) / 11.0) + max(0.0, gr_frac - 0.12) * 1.5

    if (mean_b > 11.5 and mean_a > 1.0) or (mean_b > 13.5 and median_l < 58.0) or (yw_frac > 0.28 and mean_b > 8.5 and is_low_light):
        scores["warm_tungsten"] = max(0.0, (mean_b - 9.5) / 14.0) + max(0.0, yw_frac - 0.22) * 1.2

    best_cast = max(scores, key=lambda k: scores[k])
    best_score = scores[best_cast]
    if best_score >= 0.22:
        led_cast_type = best_cast
        cast_strength = float(np.clip(best_score, 0.25, 1.0))
    else:
        led_cast_type = "neutral"
        cast_strength = 0.0

    return SceneProfile(
        median_l=median_l,
        p05_l=p05_l,
        p98_l=p98_l,
        shadow_ratio=shadow_ratio,
        highlight_ratio=highlight_ratio,
        is_low_light=is_low_light,
        has_highlight_clip=has_highlight_clip,
        led_cast_type=led_cast_type,
        cast_strength=cast_strength,
        skin_fraction=skin_res.fraction,
        has_significant_skin=skin_res.has_significant_skin,
        mean_cast_a=mean_a,
        mean_cast_b=mean_b,
    )


def _add_slider(settings: dict[str, Any], key: str, delta: float) -> None:
    spec = PARAM_SPECS[key]
    cur = float(settings.get(key, spec.default))
    nxt = cur + delta
    if spec.kind == "int":
        settings[key] = int(round(nxt))
    else:
        settings[key] = round(nxt, spec.precision)


def _apply_wb_offset(
    settings: dict[str, Any],
    baseline: dict[str, Any],
    is_raw: bool,
    temp_delta_k: float,
    tint_delta: float,
) -> None:
    """Apply baseline-relative WB delta for RAW (Kelvin/Tint) or non-RAW (Incremental*)."""
    if abs(temp_delta_k) < 15.0 and abs(tint_delta) < 0.5:
        return

    if is_raw:
        base_temp = float(baseline.get("Temperature", config.WB_DEFAULT_BASELINE_TEMP))
        base_tint = float(baseline.get("Tint", config.WB_DEFAULT_BASELINE_TINT))
        cur_temp = float(settings.get("Temperature", base_temp))
        cur_tint = float(settings.get("Tint", base_tint))
        settings["Temperature"] = int(round(max(2000.0, min(50000.0, cur_temp + temp_delta_k))))
        settings["Tint"] = int(round(max(-150.0, min(150.0, cur_tint + tint_delta))))
        settings["WhiteBalance"] = "Custom"
    else:
        base_it = float(baseline.get("IncrementalTemperature", 0.0))
        base_itint = float(baseline.get("IncrementalTint", 0.0))
        cur_it = float(settings.get("IncrementalTemperature", base_it))
        cur_itint = float(settings.get("IncrementalTint", base_itint))
        # ~35 K ≈ 1 IncrementalTemperature unit on non-RAW
        settings["IncrementalTemperature"] = int(round(cur_it + (temp_delta_k / 35.0)))
        settings["IncrementalTint"] = int(round(cur_itint + tint_delta))


def adapt_preset_to_scene(
    preset: IdolPreset,
    scene: SceneProfile,
    baseline: dict[str, Any] | None = None,
    is_raw: bool = True,
    auto_adapt: bool = True,
) -> tuple[dict[str, Any], list[str]]:
    """Compute scene-adapted raw settings for an Idol preset plus human-readable notes."""
    base = baseline or {}
    adapted: dict[str, Any] = {}
    for k, v in preset.settings.items():
        adapted[k] = list(v) if isinstance(v, list) else v

    # Apply preset's baseline-relative WB character first
    _apply_wb_offset(
        adapted,
        baseline=base,
        is_raw=is_raw,
        temp_delta_k=float(preset.adapt.wb_temp_offset),
        tint_delta=float(preset.adapt.wb_tint_offset),
    )

    notes: list[str] = []
    if not auto_adapt:
        notes.append("Auto-adaptasi nonaktif: menerapkan nilai preset dasar apa adanya.")
        return adapted, notes

    # 1. Exposure & tonal rescue ONLY on extreme dark/bright targets so each preset keeps its own mood
    ev = float(adapted.get("Exposure2012", 0.0))
    l_gap = preset.adapt.target_median_l - scene.median_l
    ev_adapt = float(np.clip((l_gap / 20.0) * 0.45, -0.45, 0.45))

    if scene.is_low_light:
        # Low-light guard: gently lift exposure without blowing high-ISO shadow noise
        max_ev = preset.adapt.max_low_light_ev
        if scene.has_highlight_clip:
            max_ev = min(max_ev, 0.45)
        new_ev = float(np.clip(ev + max(0.0, ev_adapt * 0.65), -0.30, max_ev))
        adapted["Exposure2012"] = round(new_ev, 2)

        # Keep Shadows recovery bounded so dark backgrounds don't turn noisy gray
        cur_sh = int(round(float(adapted.get("Shadows2012", 0))))
        adapted["Shadows2012"] = min(cur_sh, preset.adapt.shadow_lift_cap)
        cur_bl = int(round(float(adapted.get("Blacks2012", 0))))
        if cur_bl > 10:
            adapted["Blacks2012"] = 10

        if int(round(float(adapted.get("GrainAmount", 0)))) < 8:
            adapted["GrainAmount"] = 8
            adapted.setdefault("GrainSize", 25)
            adapted.setdefault("GrainFrequency", 50)

        notes.append(
            f"Low-light terdeteksi (median L*={scene.median_l:.1f}, shadow {scene.shadow_ratio * 100:.0f}%): "
            f"batasi Exposure ke {new_ev:+.2f} EV & jaga shadow agar noise ISO tinggi tidak meledak."
        )
    elif scene.median_l > 68.0:
        # Very bright daylight / high-key target: pull back positive preset EV so highlights stay clean
        new_ev = float(np.clip(ev + min(0.0, ev_adapt), -0.55, 0.15))
        if abs(new_ev - ev) >= 0.05:
            adapted["Exposure2012"] = round(new_ev, 2)
            notes.append(
                f"Foto target sangat terang (median L*={scene.median_l:.1f}): "
                f"redam Exposure preset {ev:+.2f} -> {new_ev:+.2f} EV."
            )

    # 2. Highlight clipping / spotlight / backlit protection (only when actually near/at clipping)
    if scene.has_highlight_clip or scene.p98_l > max(91.0, preset.adapt.highlight_headroom + 2.0):
        excess = max(0.0, scene.p98_l - preset.adapt.highlight_headroom)
        hl_drop = -int(round(min(20.0, 6.0 + excess * 2.0)))
        wh_drop = -int(round(min(12.0, 3.0 + excess * 1.2)))
        _add_slider(adapted, "Highlights2012", hl_drop)
        _add_slider(adapted, "Whites2012", wh_drop)
        adapted["Highlights2012"] = max(-60, int(adapted["Highlights2012"]))
        adapted["Whites2012"] = max(-40, int(adapted["Whites2012"]))

        if scene.p98_l > 95.5 and float(adapted.get("Exposure2012", 0.0)) > 0.35:
            adapted["Exposure2012"] = 0.35

        notes.append(
            f"Highlight tinggi/spotlight terdeteksi (p98 L*={scene.p98_l:.1f}): "
            f"perkuat Highlights ({adapted['Highlights2012']:+d}) & Whites ({adapted['Whites2012']:+d})."
        )

    # 3. Automatic LED / Mixed-Lighting Cast Neutralization
    sens = preset.adapt.led_cast_sensitivity * scene.cast_strength
    if scene.led_cast_type != "neutral" and sens >= 0.12:
        if scene.led_cast_type == "blue_purple_led":
            temp_fix = round(380.0 * sens)
            _apply_wb_offset(adapted, base, is_raw, temp_delta_k=temp_fix, tint_delta=0.0)
            _add_slider(adapted, "SaturationAdjustmentBlue", -round(22.0 * sens))
            _add_slider(adapted, "SaturationAdjustmentPurple", -round(28.0 * sens))
            _add_slider(adapted, "LuminanceAdjustmentOrange", round(6.0 * sens))
            notes.append(
                f"Cast LED biru/ungu terdeteksi (kekuatan {scene.cast_strength:.2f}): "
                f"hangatkan WB (+{int(temp_fix)} K) & redam spill Blue/Purple."
            )
        elif scene.led_cast_type == "magenta_red_led":
            tint_fix = -round(10.0 * sens)
            _apply_wb_offset(adapted, base, is_raw, temp_delta_k=0.0, tint_delta=tint_fix)
            _add_slider(adapted, "SaturationAdjustmentMagenta", -round(26.0 * sens))
            _add_slider(adapted, "SaturationAdjustmentRed", -round(12.0 * sens))
            _add_slider(adapted, "RedSaturation", -round(10.0 * sens))
            notes.append(
                f"Cast LED magenta/merah terdeteksi (kekuatan {scene.cast_strength:.2f}): "
                f"geser Tint ({int(tint_fix):+d}) & redam spill Magenta/Red."
            )
        elif scene.led_cast_type == "green_fluorescent":
            tint_fix = round(12.0 * sens)
            _apply_wb_offset(adapted, base, is_raw, temp_delta_k=round(120.0 * sens), tint_delta=tint_fix)
            _add_slider(adapted, "SaturationAdjustmentGreen", -round(22.0 * sens))
            _add_slider(adapted, "SaturationAdjustmentYellow", -round(14.0 * sens))
            _add_slider(adapted, "ShadowTint", round(5.0 * sens))
            notes.append(
                f"Lampu neon/fluoresen kehijauan terdeteksi (kekuatan {scene.cast_strength:.2f}): "
                f"koreksi Tint (+{int(tint_fix)}) & redam spill Green/Yellow."
            )
        elif scene.led_cast_type == "warm_tungsten":
            temp_fix = -round(420.0 * sens)
            _apply_wb_offset(adapted, base, is_raw, temp_delta_k=temp_fix, tint_delta=0.0)
            _add_slider(adapted, "SaturationAdjustmentYellow", -round(18.0 * sens))
            _add_slider(adapted, "SaturationAdjustmentOrange", -round(6.0 * sens))
            notes.append(
                f"Lampu tungsten kuning terdeteksi (kekuatan {scene.cast_strength:.2f}): "
                f"dinginkan WB ({int(temp_fix):+d} K) & redam Yellow kusam."
            )

    if not notes:
        notes.append(
            f"Pencahayaan target seimbang (median L*={scene.median_l:.1f}, cast netral): preset diterapkan optimal."
        )

    return adapted, notes


def apply_idol_preset_to_image(
    preset_id: str,
    target_img: LoadedImage,
    baseline: dict[str, Any] | None = None,
    options: config.AnalysisOptions | None = None,
) -> dict[str, Any]:
    """Apply a curated Idol preset with scene-aware adaptation and quick modifiers."""
    opts = options or config.AnalysisOptions(idol_skin_guard=True)
    base = baseline or {}
    preset = get_idol_preset(preset_id)

    scene = detect_target_scene(target_img)
    scene_dict = scene.to_dict()

    skin_mode = opts.skin_protect_mode
    if skin_mode == "on":
        skin_protect_active = True
    elif skin_mode == "auto":
        skin_protect_active = scene.has_significant_skin
    else:
        skin_protect_active = False

    adapted_raw, adapt_notes = adapt_preset_to_scene(
        preset=preset,
        scene=scene,
        baseline=base,
        is_raw=opts.is_raw,
        auto_adapt=opts.auto_adapt,
    )

    # Compose Quick Effect Modifiers before finalize_settings() (Phase 5B-4)
    modified_raw, mod_summary = apply_quick_modifiers(
        raw_settings=adapted_raw,
        options=opts,
        scene_info=scene_dict,
    )

    # Ensure Idol Skin Guard is respected for Idol Presets
    effective_opts = opts
    if not opts.idol_skin_guard:
        from dataclasses import replace

        effective_opts = replace(opts, idol_skin_guard=True)

    warnings: list[str] = []
    if scene.is_low_light and scene.median_l < 18.0:
        warnings.append(
            "Foto sangat gelap (low-light ekstrem); pertimbangkan AI Denoise Lightroom Classic untuk hasil paling bersih."
        )

    final_settings, warnings = finalize_settings(
        raw_settings=modified_raw,
        baseline=base,
        options=effective_opts,
        warnings=warnings,
        source="preset",
        effective_skin_protect=skin_protect_active,
    )

    scene_meta = dict(scene_dict)
    scene_meta["auto_adapt_applied"] = bool(opts.auto_adapt)
    scene_meta["adaptations"] = adapt_notes

    return {
        "version": config.SCHEMA_VERSION,
        "source": "preset",
        "confidence": 0.95 if not scene.is_low_light else 0.90,
        "settings": final_settings,
        "warnings": warnings,
        "meta": {
            "preset_id": preset.id,
            "preset_name": preset.name,
            "preset_category": preset.category,
            "preset_category_label": preset.category_label,
            "lighting_tag": preset.lighting_tag,
            "skin_fraction": round(scene.skin_fraction, 4),
            "skin_protect_applied": skin_protect_active,
            "idol_skin_guard": True,
            "scene": scene_meta,
            "modifiers": mod_summary,
            "group_keys": get_ui_group_keys(),
        },
    }


def apply_idol_preset_paths(
    preset_id: str,
    target_path: str | Path,
    baseline: dict[str, Any] | None = None,
    options: config.AnalysisOptions | None = None,
) -> dict[str, Any]:
    """Load target image from disk and run scene-aware Idol preset application."""
    tgt_p = Path(target_path)
    if not tgt_p.is_file():
        raise ImageLoadError(f"File target tidak ditemukan: {tgt_p}")
    target_img = load_image(tgt_p, long_edge=config.ANALYSIS_LONG_EDGE)
    return apply_idol_preset_to_image(
        preset_id=preset_id,
        target_img=target_img,
        baseline=baseline,
        options=options,
    )
