"""Tests for Phase 5B: v2+ parameters, Idol Skin Guard, 10 Idol presets,
scene-aware auto-adaptation, 4 quick modifiers, XMP export, and apply-preset CLI.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

from lookmatch import config
from lookmatch.cli import main as cli_main
from lookmatch.estimators.presence_rgb import estimate_clarity, estimate_rgb_curves_residual
from lookmatch.idol_presets import (
    IDOL_PRESETS,
    PRESET_CATEGORIES,
    list_idol_presets,
    validate_all_idol_presets,
)
from lookmatch.io import LoadedImage, from_rgb_array, save_rgb_image
from lookmatch.params import PARAM_SPECS, finalize_settings, get_ui_group_keys
from lookmatch.pipeline import analyze_images
from lookmatch.preset import CRS_NS, RDF_NS, render_xmp_preset
from lookmatch.scene_adapt import apply_idol_preset_to_image, detect_target_scene
from lookmatch.simulate import apply_calibration_stage, apply_presence_stage, simulate_settings
from lookmatch.xmp import parse_xmp_crs_settings


def _make_solid_scene(rgb_triplet: tuple[float, float, float], h: int = 160, w: int = 160) -> LoadedImage:
    arr = np.full((h, w, 3), rgb_triplet, dtype=np.float32)
    return from_rgb_array(arr)


def test_all_10_idol_presets_catalog_valid_and_grouped() -> None:
    """5B-2: Catalog contains 10 curated presets across 3 categories, all valid against PARAM_SPECS."""
    assert len(PRESET_CATEGORIES) == 3
    presets = list_idol_presets()
    assert len(presets) == 10
    assert len(IDOL_PRESETS) == 10

    errors = validate_all_idol_presets()
    assert errors == [], f"Invalid Idol presets: {errors}"

    cat_counts = {cid: len(list_idol_presets(cid)) for cid, _ in PRESET_CATEGORIES}
    assert cat_counts["low_light_stage"] == 3
    assert cat_counts["korean_homma_pastel"] == 3
    assert cat_counts["daylight_event"] == 4

    for preset in presets:
        assert preset.id
        assert preset.name
        assert preset.description
        assert preset.lighting_tag
        for key in preset.settings:
            assert key in PARAM_SPECS

    # Anti-monotony spread checks across the 10 curated Idol presets (Phase 5B Rev 2)
    contrasts = [int(p.settings.get("Contrast2012", 0)) for p in presets]
    clarities = [int(p.settings.get("Clarity2012", 0)) for p in presets]
    wb_offsets = [int(p.adapt.wb_temp_offset) for p in presets]
    assert (max(contrasts) - min(contrasts)) >= 40
    assert (max(clarities) - min(clarities)) >= 35
    assert (max(wb_offsets) - min(wb_offsets)) >= 800


@pytest.mark.parametrize("preset_id", list(IDOL_PRESETS.keys()))
def test_every_idol_preset_exports_valid_xmp_with_v2_params(
    portrait_rgb: np.ndarray,
    preset_id: str,
) -> None:
    """Every Idol preset produces valid settings and exports clean Camera Raw PV 15.4 XMP."""
    tgt = from_rgb_array(portrait_rgb)
    baseline = {"Temperature": 4800, "Tint": 10, "fileFormat": "RAW"}
    opts = config.AnalysisOptions.from_dict(
        {
            "strength": 1.0,
            "skin_protect": "auto",
            "idol_skin_guard": True,
            "auto_adapt": True,
            "groups": {
                "tone": True,
                "wb": True,
                "color_grading": True,
                "hsl": True,
                "effects": True,
            },
        }
    )

    res = apply_idol_preset_to_image(preset_id, tgt, baseline=baseline, options=opts)
    assert res["version"] == 1
    assert res["source"] == "preset"
    assert res["meta"]["preset_id"] == preset_id

    settings = res["settings"]
    assert len(settings) > 0
    for key in settings:
        assert key in PARAM_SPECS

    xml_str, dropped = render_xmp_preset(settings, name=f"Idol {preset_id}", group="LookMatch")
    assert dropped == []

    root = ET.fromstring(xml_str)
    desc = root.find(f".//{{{RDF_NS}}}Description")
    assert desc is not None
    assert desc.attrib[f"{{{CRS_NS}}}ProcessVersion"] == "15.4"
    assert desc.attrib[f"{{{CRS_NS}}}Cluster"] == "LookMatch"

    # Never emit non-goal or runtime-only Enable* keys
    for forbidden in ("CropTop", "CameraProfile", "Sharpness", "EnableCalibration", "EnableToneCurve"):
        assert f"{{{CRS_NS}}}{forbidden}" not in desc.attrib

    # Roundtrip check via our XMP parser preserves v2+ params (Clarity/Calibration/RGB curves)
    parsed, warnings = parse_xmp_crs_settings(xml_str)
    assert warnings == []
    if "Clarity2012" in settings:
        assert parsed["Clarity2012"] == settings["Clarity2012"]
    if "RedSaturation" in settings:
        assert parsed["RedSaturation"] == settings["RedSaturation"]
    if "BlueHue" in settings:
        assert parsed["BlueHue"] == settings["BlueHue"]
    if "ToneCurvePV2012Blue" in settings:
        assert parsed["ToneCurvePV2012Blue"] == settings["ToneCurvePV2012Blue"]


def test_asymmetric_idol_skin_guard_bounds() -> None:
    """5B-1 #2: Idol Skin Guard keeps Hue/Red ±15 strict, allows Orange Lum +30 & Orange Sat -20."""
    raw = {
        "HueAdjustmentOrange": 40,
        "HueAdjustmentRed": -35,
        "SaturationAdjustmentOrange": -35,
        "LuminanceAdjustmentOrange": 45,
        "SaturationAdjustmentRed": 40,
        "LuminanceAdjustmentRed": 40,
    }
    opts_idol = config.AnalysisOptions(skin_protect=True, idol_skin_guard=True)
    final_idol, _ = finalize_settings(raw, options=opts_idol, source="pixel")

    assert final_idol["HueAdjustmentOrange"] == 15
    assert final_idol["HueAdjustmentRed"] == -15
    assert final_idol["SaturationAdjustmentOrange"] == -20
    assert final_idol["LuminanceAdjustmentOrange"] == 30
    assert final_idol["SaturationAdjustmentRed"] == 15
    assert final_idol["LuminanceAdjustmentRed"] == 15

    # Positive Orange saturation still clamped to +15 under Idol Skin Guard
    final_pos, _ = finalize_settings(
        {"SaturationAdjustmentOrange": 40, "LuminanceAdjustmentOrange": -40},
        options=opts_idol,
        source="pixel",
    )
    assert final_pos["SaturationAdjustmentOrange"] == 15
    assert final_pos["LuminanceAdjustmentOrange"] == -15


def test_v2_simulator_presence_and_calibration_gray_invariance(portrait_rgb: np.ndarray) -> None:
    """v2+ simulator stages change images meaningfully while preserving neutral gray in Calibration."""
    # Calibration must keep neutral gray strictly neutral (R == G == B)
    gray = np.full((32, 32, 3), 0.5, dtype=np.float32)
    cal_gray = apply_calibration_stage(
        gray,
        {
            "EnableCalibration": True,
            "RedHue": 10,
            "RedSaturation": -25,
            "BlueHue": -15,
            "BlueSaturation": 25,
        },
    )
    assert np.allclose(cal_gray[..., 0], cal_gray[..., 1], atol=1e-4)
    assert np.allclose(cal_gray[..., 1], cal_gray[..., 2], atol=1e-4)

    # Dreamy Clarity2012 negative reduces local mid-frequency contrast
    soft = apply_presence_stage(portrait_rgb, {"Clarity2012": -30, "Texture": -10})
    crisp = apply_presence_stage(portrait_rgb, {"Clarity2012": 30, "Texture": 10})
    assert not np.allclose(soft, portrait_rgb)
    assert not np.allclose(crisp, portrait_rgb)

    # Optional Reference v2+ clarity estimator detects dreamy negative clarity
    est_neg = estimate_clarity(from_rgb_array(soft), from_rgb_array(portrait_rgb))
    est_pos = estimate_clarity(from_rgb_array(crisp), from_rgb_array(portrait_rgb))
    assert est_neg < 0
    assert est_pos > 0

    # RGB curve residual estimator produces monotonic curves on channel-shifted ref
    blue_shifted = simulate_settings(
        portrait_rgb,
        {"ToneCurvePV2012Blue": [0, 20, 128, 148, 255, 255]},
    )
    rgb_curves = estimate_rgb_curves_residual(from_rgb_array(blue_shifted), from_rgb_array(portrait_rgb))
    assert "ToneCurvePV2012Blue" in rgb_curves
    ys = rgb_curves["ToneCurvePV2012Blue"][1::2]
    assert ys == sorted(ys)


def test_scene_detector_identifies_low_light_clip_and_all_led_casts() -> None:
    """5B-3: Scene detector accurately classifies low-light, spotlight clip, and LED/mixed casts."""
    # 1. Low-light dark stage + small spotlight highlight clip
    stage = np.full((160, 160, 3), [0.10, 0.09, 0.12], dtype=np.float32)
    stage[:20, :40] = [0.99, 0.99, 0.99]  # ~3% clipped spotlight
    sc_stage = detect_target_scene(from_rgb_array(stage))
    assert sc_stage.is_low_light is True
    assert sc_stage.has_highlight_clip is True

    # 2. Blue/Purple LED cast
    sc_bp = detect_target_scene(_make_solid_scene((0.20, 0.22, 0.42)))
    assert sc_bp.led_cast_type == "blue_purple_led"

    # 3. Magenta/Red LED cast
    sc_mr = detect_target_scene(_make_solid_scene((0.46, 0.22, 0.36)))
    assert sc_mr.led_cast_type == "magenta_red_led"

    # 4. Green Fluorescent cast
    sc_gr = detect_target_scene(_make_solid_scene((0.30, 0.44, 0.32)))
    assert sc_gr.led_cast_type == "green_fluorescent"

    # 5. Warm Tungsten cast
    sc_wt = detect_target_scene(_make_solid_scene((0.46, 0.36, 0.18)))
    assert sc_wt.led_cast_type == "warm_tungsten"

    # 6. Neutral balanced scene
    sc_neu = detect_target_scene(_make_solid_scene((0.48, 0.48, 0.48)))
    assert sc_neu.is_low_light is False
    assert sc_neu.has_highlight_clip is False
    assert sc_neu.led_cast_type == "neutral"


def test_scene_aware_auto_adaptation_protects_low_light_and_neutralizes_led() -> None:
    """5B-3: Homma Porcelain adapts safely on dark blue-LED concert photos without blowing out."""
    # Dark blue/purple concert photo with a clipped spotlight and warm skin face
    concert = np.full((200, 200, 3), [0.08, 0.10, 0.26], dtype=np.float32)
    concert[:22, :45] = [0.99, 0.99, 0.99]  # spotlight
    concert[70:130, 75:125] = [185 / 255.0, 140 / 255.0, 118 / 255.0]  # idol face skin
    tgt = from_rgb_array(concert)
    baseline = {"Temperature": 4600, "Tint": 5, "fileFormat": "RAW"}

    opts_adapt = config.AnalysisOptions.from_dict({"auto_adapt": True, "strength": 1.0, "groups": {"effects": True}})
    opts_static = config.AnalysisOptions.from_dict({"auto_adapt": False, "strength": 1.0, "groups": {"effects": True}})

    res_adapt = apply_idol_preset_to_image("homma_porcelain", tgt, baseline=baseline, options=opts_adapt)
    res_static = apply_idol_preset_to_image("homma_porcelain", tgt, baseline=baseline, options=opts_static)

    scene = res_adapt["meta"]["scene"]
    assert scene["is_low_light"] is True
    assert scene["has_highlight_clip"] is True
    assert scene["led_cast_type"] == "blue_purple_led"
    assert len(scene["adaptations"]) >= 2

    # Auto-adapt must cap Exposure safely (not blow out noise/spotlight) and strengthen highlight recovery
    assert res_adapt["settings"]["Exposure2012"] <= 0.45
    assert res_adapt["settings"]["Highlights2012"] < res_static["settings"]["Highlights2012"]
    # Auto-adapt must warm WB relative to static preset to counter blue/purple LED cast
    assert res_adapt["settings"]["Temperature"] > res_static["settings"]["Temperature"]
    # Blue/Purple spill saturation reduced further
    assert res_adapt["settings"]["SaturationAdjustmentBlue"] < res_static["settings"]["SaturationAdjustmentBlue"]


def test_quick_modifiers_compose_with_preset_and_reference_and_respect_strength_and_groups(
    portrait_rgb: np.ndarray,
) -> None:
    """5B-4: All 4 modifiers compose cleanly before finalize_settings, honoring strength & groups."""
    tgt = from_rgb_array(portrait_rgb)
    baseline = {"Temperature": 5200, "Tint": 0, "fileFormat": "RAW"}

    # A. On Idol Preset with strong modifiers at 100% vs 50% strength
    opts_100 = config.AnalysisOptions.from_dict(
        {
            "strength": 1.0,
            "skin_protect": True,
            "idol_skin_guard": True,
            "groups": {"tone": True, "wb": True, "color_grading": True, "hsl": True, "effects": True},
            "modifiers": {
                "dreamy_glow": "strong",
                "porcelain_skin": "homma",
                "led_rescue": "force",
                "matte_fade": "strong",
            },
        }
    )
    res_100 = apply_idol_preset_to_image("airport_clean", tgt, baseline=baseline, options=opts_100)
    s100 = res_100["settings"]
    assert s100["Clarity2012"] <= -20
    assert s100["Texture"] <= -10
    assert s100["LuminanceAdjustmentOrange"] == 30  # Capped at Idol Skin Guard max +30
    assert s100["ToneCurvePV2012"][1] >= 22         # Strong matte fade black lift >= 22
    assert s100["GrainAmount"] >= 10
    assert res_100["meta"]["modifiers"]["led_rescue_triggered"] is True

    # At 50% strength, Clarity & black lift scale proportionally toward baseline
    opts_50 = config.AnalysisOptions.from_dict(
        {
            "strength": 0.5,
            "skin_protect": True,
            "idol_skin_guard": True,
            "groups": {"tone": True, "wb": True, "color_grading": True, "hsl": True, "effects": True},
            "modifiers": {
                "dreamy_glow": "strong",
                "porcelain_skin": "homma",
                "led_rescue": "force",
                "matte_fade": "strong",
            },
        }
    )
    res_50 = apply_idol_preset_to_image("airport_clean", tgt, baseline=baseline, options=opts_50)
    assert abs(res_50["settings"]["Clarity2012"]) < abs(s100["Clarity2012"])
    assert res_50["settings"]["ToneCurvePV2012"][1] < s100["ToneCurvePV2012"][1]

    # When effects group is disabled, GrainAmount & Vignette must be omitted (FR-10)
    opts_no_fx = config.AnalysisOptions.from_dict(
        {
            "strength": 1.0,
            "groups": {"tone": True, "wb": True, "color_grading": True, "hsl": True, "effects": False},
            "modifiers": {"led_rescue": "force"},
        }
    )
    res_no_fx = apply_idol_preset_to_image("seoul_stage_clean", tgt, baseline=baseline, options=opts_no_fx)
    fx_keys = set(get_ui_group_keys()["effects"])
    assert not fx_keys.intersection(res_no_fx["settings"].keys())

    # B. On Reference Photo mode (`analyze_images`), modifiers also compose cleanly
    opts_ref_mod = config.AnalysisOptions.from_dict(
        {
            "strength": 1.0,
            "skin_protect": "auto",
            "optimize": False,
            "modifiers": {
                "dreamy_glow": "soft",
                "porcelain_skin": "natural",
                "matte_fade": "soft",
            },
        }
    )
    res_ref = analyze_images(tgt, tgt, baseline=baseline, options=opts_ref_mod)
    assert res_ref["settings"]["Clarity2012"] == -12
    assert res_ref["settings"]["RedSaturation"] == -12
    assert res_ref["settings"]["ToneCurvePV2012"][1] >= 12
    assert res_ref["meta"]["modifiers"]["dreamy_glow"] == "soft"


def test_cli_apply_preset_and_list_presets(portrait_rgb: np.ndarray, tmp_path: Path) -> None:
    """CLI `list-presets` and `apply-preset --compare-out` adhere to engine contract."""
    list_json = tmp_path / "presets.json"
    rc_list = cli_main(["list-presets", "--out", str(list_json)])
    assert rc_list == config.EXIT_OK
    listed = json.loads(list_json.read_text(encoding="utf-8"))
    assert len(listed["presets"]) == 10

    tgt_path = save_rgb_image(portrait_rgb, tmp_path / "target.jpg")
    base_json = tmp_path / "baseline.json"
    base_json.write_text(json.dumps({"Temperature": 4400, "Tint": 30, "fileFormat": "RAW"}), encoding="utf-8")
    opts_json = tmp_path / "options.json"
    opts_json.write_text(
        json.dumps(
            {
                "strength": 85,
                "auto_adapt": True,
                "modifiers": {"dreamy_glow": "soft", "led_rescue": "auto"},
            }
        ),
        encoding="utf-8",
    )
    out_json = tmp_path / "result.json"
    comp_jpg = tmp_path / "compare.jpg"

    rc = cli_main(
        [
            "apply-preset",
            "--preset",
            "homma_porcelain",
            "--target",
            str(tgt_path),
            "--baseline",
            str(base_json),
            "--options",
            str(opts_json),
            "--compare-out",
            str(comp_jpg),
            "--out",
            str(out_json),
        ]
    )
    assert rc == config.EXIT_OK
    assert out_json.is_file()
    assert comp_jpg.is_file() and comp_jpg.stat().st_size > 1000

    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["source"] == "preset"
    assert data["meta"]["preset_id"] == "homma_porcelain"
    assert "scene" in data["meta"]

    # Unknown preset must return EXIT_BAD_INPUT (2)
    rc_bad = cli_main(
        [
            "apply-preset",
            "--preset",
            "does_not_exist",
            "--target",
            str(tgt_path),
            "--out",
            str(tmp_path / "bad.json"),
        ]
    )
    assert rc_bad == config.EXIT_BAD_INPUT
