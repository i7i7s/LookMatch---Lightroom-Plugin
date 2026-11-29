"""Tests for FR-10 slider group filtering (pixel + XMP) and FR-14 safe XMP preset export."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from lookmatch import config
from lookmatch.cli import main as cli_main
from lookmatch.io import LoadedImage, from_rgb_array
from lookmatch.params import get_ui_group_keys
from lookmatch.pipeline import analyze_images
from lookmatch.preset import CRS_NS, RDF_NS, render_xmp_preset, sanitize_preset_filename, write_xmp_preset
from lookmatch.simulate import simulate_settings
from lookmatch.xmp import parse_xmp_crs_settings


@pytest.mark.parametrize("disabled_group", ["tone", "wb", "color_grading", "hsl", "effects"])
def test_disabling_each_group_omits_all_group_keys_from_pixel_output(
    neutral_img: LoadedImage,
    disabled_group: str,
) -> None:
    """FR-10: turning off any group must emit ZERO keys belonging to that group."""
    baseline = {"Temperature": 5500, "Tint": 0}
    full_grade = {
        "Exposure2012": 0.4,
        "Contrast2012": 20,
        "Temperature": 6300,
        "Tint": 10,
        "SplitToningShadowHue": 195,
        "SplitToningShadowSaturation": 25,
        "Saturation": -15,
        "HueAdjustmentBlue": -20,
        "EnableEffects": True,
        "PostCropVignetteAmount": -28,
        "GrainAmount": 25,
    }
    ref_img = from_rgb_array(simulate_settings(neutral_img.rgb, full_grade, baseline=baseline))

    groups = {
        "tone": True,
        "wb": True,
        "color_grading": True,
        "hsl": True,
        "effects": True,
    }
    groups[disabled_group] = False

    opts = config.AnalysisOptions.from_dict({"groups": groups, "skin_protect": False})
    res = analyze_images(ref_img, neutral_img, baseline=baseline, options=opts)

    group_keys = res["meta"]["group_keys"]
    assert group_keys == get_ui_group_keys()

    forbidden = set(group_keys[disabled_group])
    emitted = set(res["settings"].keys())
    leaked = emitted.intersection(forbidden)
    assert not leaked, f"Group '{disabled_group}' was disabled but leaked keys: {sorted(leaked)}"
    # Other enabled groups should still produce keys
    assert len(emitted) > 0


@pytest.mark.parametrize("disabled_group", ["tone", "wb", "color_grading", "hsl", "effects"])
def test_disabling_each_group_also_filters_xmp_shortcut_output(
    neutral_img: LoadedImage,
    disabled_group: str,
) -> None:
    """FR-10 must hold equally when settings come from embedded XMP metadata."""
    xmp_raw = {
        "Exposure2012": 0.6,
        "Contrast2012": 15,
        "Temperature": 6200,
        "Tint": 8,
        "SplitToningShadowHue": 200,
        "SplitToningShadowSaturation": 20,
        "Saturation": -10,
        "HueAdjustmentBlue": -18,
        "PostCropVignetteAmount": -20,
        "GrainAmount": 15,
        "AlreadyApplied": False,
    }
    groups = {
        "tone": True,
        "wb": True,
        "color_grading": True,
        "hsl": True,
        "effects": True,
    }
    groups[disabled_group] = False

    opts = config.AnalysisOptions.from_dict({"groups": groups, "use_xmp": True})
    res = analyze_images(neutral_img, neutral_img, options=opts, xmp_settings=xmp_raw)

    assert res["source"] == "xmp"
    forbidden = set(get_ui_group_keys()[disabled_group])
    leaked = set(res["settings"].keys()).intersection(forbidden)
    assert not leaked, f"XMP path leaked disabled group '{disabled_group}' keys: {sorted(leaked)}"


def test_render_and_roundtrip_xmp_preset_contains_only_lookmatch_keys(tmp_path: Path) -> None:
    """FR-14: XMP preset is valid XML, lives in group LookMatch, has zero crop/profile/lens,
    and roundtrips every slider accurately."""
    settings = {
        "Exposure2012": 0.45,
        "Contrast2012": -12,
        "ToneCurvePV2012": [0, 14, 64, 60, 128, 130, 192, 198, 255, 244],
        "Temperature": 6150,
        "Tint": 6,
        "SplitToningShadowHue": 205,
        "SplitToningShadowSaturation": 22,
        "ColorGradeMidtoneHue": 42,
        "ColorGradeMidtoneSat": 8,
        "ColorGradeBlending": 55,
        "SplitToningBalance": -10,
        "Vibrance": 14,
        "Saturation": -10,
        "HueAdjustmentBlue": -24,
        "SaturationAdjustmentOrange": -8,
        "PostCropVignetteAmount": -18,
        "GrainAmount": 12,
        # Non-LookMatch keys must be dropped cleanly
        "CropTop": 0.15,
        "CameraProfile": "Adobe Vivid",
        "LensProfileEnable": 1,
        "Sharpness": 55,
        "AlreadyApplied": False,
        "EnableToneCurve": True,
    }

    xml_str, dropped = render_xmp_preset(settings, name="Kodak Portra Warm", group="LookMatch")
    assert set(dropped) == {"CropTop", "CameraProfile", "LensProfileEnable", "Sharpness"}

    root = ET.fromstring(xml_str)
    desc = root.find(f".//{{{RDF_NS}}}Description")
    assert desc is not None

    # Metadata & group checks
    assert desc.attrib[f"{{{CRS_NS}}}PresetType"] == "Normal"
    assert desc.attrib[f"{{{CRS_NS}}}Cluster"] == "LookMatch"
    assert desc.attrib[f"{{{CRS_NS}}}ProcessVersion"] == "15.4"
    assert desc.attrib[f"{{{CRS_NS}}}WhiteBalance"] == "Custom"
    assert desc.attrib[f"{{{CRS_NS}}}ToneCurveName2012"] == "Custom"

    name_li = desc.find(f"{{{CRS_NS}}}Name/{{{RDF_NS}}}Alt/{{{RDF_NS}}}li")
    group_li = desc.find(f"{{{CRS_NS}}}Group/{{{RDF_NS}}}Alt/{{{RDF_NS}}}li")
    assert name_li is not None and name_li.text == "Kodak Portra Warm"
    assert group_li is not None and group_li.text == "LookMatch"

    # Forbidden keys must NEVER appear in preset XML
    for forbidden in ("CropTop", "CameraProfile", "Profile", "LensProfileEnable", "Sharpness", "Look"):
        assert f"{{{CRS_NS}}}{forbidden}" not in desc.attrib

    # Roundtrip check via our own XMP parser
    parsed, warnings = parse_xmp_crs_settings(xml_str)
    assert warnings == []
    assert parsed["Exposure2012"] == pytest.approx(0.45)
    assert parsed["Contrast2012"] == -12
    assert parsed["Temperature"] == 6150
    assert parsed["Tint"] == 6
    assert parsed["SplitToningShadowHue"] == 205
    assert parsed["SplitToningShadowSaturation"] == 22
    assert parsed["ColorGradeMidtoneHue"] == 42
    assert parsed["ColorGradeMidtoneSat"] == 8
    assert parsed["HueAdjustmentBlue"] == -24
    assert parsed["PostCropVignetteAmount"] == -18
    assert parsed["GrainAmount"] == 12
    assert parsed["ToneCurvePV2012"] == [0, 14, 64, 60, 128, 130, 192, 198, 255, 244]

    # Write & CLI export-preset test
    settings_json = tmp_path / "result.json"
    settings_json.write_text(json.dumps({"version": 1, "settings": settings}), encoding="utf-8")
    out_xmp = tmp_path / "LookMatch" / "Kodak Portra Warm.xmp"

    rc = cli_main(
        [
            "export-preset",
            "--settings",
            str(settings_json),
            "--name",
            "Kodak Portra Warm",
            "--group",
            "LookMatch",
            "--out",
            str(out_xmp),
        ]
    )
    assert rc == 0
    assert out_xmp.is_file()

    # Second write without --force must fail cleanly (no silent overwrite)
    rc_dup = cli_main(
        [
            "export-preset",
            "--settings",
            str(settings_json),
            "--name",
            "Kodak Portra Warm",
            "--out",
            str(out_xmp),
        ]
    )
    assert rc_dup == config.EXIT_BAD_INPUT


def test_preset_writer_refuses_sidecar_and_bad_extension(tmp_path: Path) -> None:
    sample = {"Exposure2012": 0.25, "Contrast2012": 10}

    # Non-.xmp extension rejected
    with pytest.raises(ValueError, match="\\.xmp"):
        write_xmp_preset(sample, name="Test", out_path=tmp_path / "test.lrtemplate")

    # Sidecar guard: refuse writing DSC0001.xmp next to DSC0001.ARW even with force=True
    (tmp_path / "DSC0001.ARW").write_bytes(b"fake-raw")
    with pytest.raises(ValueError, match="sidecar"):
        write_xmp_preset(sample, name="Test", out_path=tmp_path / "DSC0001.xmp", force=True)

    # Filename sanitizer strips illegal Windows characters
    assert sanitize_preset_filename('Film: Warm / "01"*') == "Film_ Warm _ _01__"
