"""Tests for XMP Camera Raw (crs:) detection, parsing, and crop/geometry stripping."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from lookmatch.pipeline import analyze_paths
from lookmatch.xmp import parse_xmp_crs_settings, read_xmp_from_file

SAMPLE_XMP = """<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about=""
    xmlns:crs="http://ns.adobe.com/camera-raw-settings/1.0/"
    crs:Version="15.4"
    crs:ProcessVersion="15.4"
    crs:Exposure2012="+0.75"
    crs:Contrast2012="-15"
    crs:Saturation="-18"
    crs:ColorGradeShadowHue="200"
    crs:ColorGradeShadowSat="22"
    crs:HueAdjustmentBlue="-24"
    crs:CropTop="0.1"
    crs:CropAngle="2.5"
    crs:PerspectiveVertical="12"
    crs:UprightVersion="151388160"
    crs:Sharpness="65"
    crs:AlreadyApplied="True">
   <crs:ToneCurvePV2012>
    <rdf:Seq>
     <rdf:li>0, 18</rdf:li>
     <rdf:li>128, 132</rdf:li>
     <rdf:li>255, 240</rdf:li>
    </rdf:Seq>
   </crs:ToneCurvePV2012>
  </rdf:Description>
 </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""


def _write_jpeg_with_xmp(path: Path, xmp_xml: str | None) -> None:
    im = Image.new("RGB", (64, 64), color=(120, 120, 120))
    im.save(path, format="JPEG")
    if xmp_xml:
        raw = path.read_bytes()
        # Insert APP1 XMP segment right after JPEG SOI marker (0xFFD8)
        payload = b"http://ns.adobe.com/xap/1.0/\x00" + xmp_xml.encode("utf-8")
        app1 = b"\xff\xe1" + (len(payload) + 2).to_bytes(2, "big") + payload
        path.write_bytes(raw[:2] + app1 + raw[2:])


def test_parse_xmp_strips_geometry_normalizes_keys_and_sets_already_applied_false() -> None:
    settings, warnings = parse_xmp_crs_settings(SAMPLE_XMP)
    assert warnings == []
    assert settings["AlreadyApplied"] is False
    assert settings["Exposure2012"] == 0.75
    assert settings["Contrast2012"] == -15
    assert settings["Saturation"] == -18
    assert settings["HueAdjustmentBlue"] == -24
    # Alias normalized to verified LrC 15.5 SplitToning keys
    assert settings["SplitToningShadowHue"] == 200
    assert settings["SplitToningShadowSaturation"] == 22
    assert settings["ToneCurvePV2012"] == [0, 18, 128, 132, 255, 240]

    # Crop / geometry / detail stripped
    for forbidden in ("CropTop", "CropAngle", "PerspectiveVertical", "UprightVersion", "Sharpness"):
        assert forbidden not in settings


def test_analyze_paths_uses_xmp_shortcut_when_present(tmp_path: Path) -> None:
    ref_xmp = tmp_path / "ref_with_xmp.jpg"
    ref_plain = tmp_path / "ref_plain.jpg"
    tgt = tmp_path / "target.jpg"

    _write_jpeg_with_xmp(ref_xmp, SAMPLE_XMP)
    _write_jpeg_with_xmp(ref_plain, None)
    _write_jpeg_with_xmp(tgt, None)

    extracted, _ = read_xmp_from_file(ref_xmp)
    assert extracted["AlreadyApplied"] is False

    res_xmp = analyze_paths(ref_xmp, tgt)
    assert res_xmp["source"] == "xmp"
    assert res_xmp["confidence"] == 1.0
    assert res_xmp["settings"]["AlreadyApplied"] is False
    assert res_xmp["settings"]["Exposure2012"] == 0.75
    assert "CropTop" not in res_xmp["settings"]

    res_px = analyze_paths(ref_plain, tgt)
    assert res_px["source"] == "pixel"
    assert "AlreadyApplied" not in res_px["settings"]
