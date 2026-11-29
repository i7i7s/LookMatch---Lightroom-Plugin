"""Detect and parse Adobe Camera Raw (`crs:`) XMP blocks in reference images (FR-04/FR-05)."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from lookmatch.params import PARAM_SPECS, XMP_KEY_ALIASES, sanitize_curve

CRS_NS = "http://ns.adobe.com/camera-raw-settings/1.0/"
RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"

# Non-transferable / geometry / local / profile keys that MUST be stripped (PRD §3, Task 3)
STRIPPED_PREFIXES: tuple[str, ...] = (
    "Crop",
    "Perspective",
    "Upright",
    "Lens",
    "Sharp",
    "LuminanceSmoothing",
    "LuminanceNoiseReduction",
    "ColorNoiseReduction",
    "Defringe",
    "ToneMap",
    "Mask",
    "CircularGradient",
    "GradientBased",
    "PaintBased",
    "Retouch",
    "RedEye",
    "PointColor",
    "HDR",
    "SDR",
    "Look",
    "CameraProfile",
    "RawFileName",
    "AutoLateralCA",
    "VignetteAmount",  # lens vignette (PostCropVignetteAmount is allowed)
    "VignetteMidpoint",
)

IGNORED_META_KEYS: set[str] = {
    "Version",
    "ProcessVersion",
    "HasSettings",
    "HasCrop",
    "AlreadyApplied",
    "Orientation",
    "ConvertToGrayscale",
    "Profile",
}

_XMP_BLOCK_RE = re.compile(rb"<x:xmpmeta\b.*?</x:xmpmeta>", re.DOTALL)
_RDF_BLOCK_RE = re.compile(rb"<rdf:RDF\b.*?</rdf:RDF>", re.DOTALL)


def _is_stripped_key(local_name: str) -> bool:
    if local_name in IGNORED_META_KEYS:
        return True
    return any(local_name.startswith(prefix) for prefix in STRIPPED_PREFIXES)


def _parse_scalar(raw_val: str, kind: str) -> Any | None:
    text = raw_val.strip()
    if not text:
        return None
    if kind == "bool":
        lowered = text.lower()
        if lowered in ("true", "1", "yes"):
            return True
        if lowered in ("false", "0", "no"):
            return False
        return None
    if kind == "str":
        return text
    if kind in ("int", "hue"):
        try:
            return int(round(float(text)))
        except ValueError:
            return None
    if kind == "float":
        try:
            return float(text)
        except ValueError:
            return None
    return None


def _parse_curve_element(elem: ET.Element) -> list[int] | None:
    """Parse `<rdf:Seq><rdf:li>x, y</rdf:li>...</rdf:Seq>` into flat `[x1, y1, ...]`."""
    li_tag = f"{{{RDF_NS}}}li"
    flat: list[int] = []
    for li in elem.iter(li_tag):
        if not li.text:
            continue
        parts = [p.strip() for p in li.text.split(",")]
        if len(parts) != 2:
            continue
        try:
            flat.extend([int(round(float(parts[0]))), int(round(float(parts[1])))])
        except ValueError:
            continue
    if len(flat) < 4:
        return None
    return sanitize_curve(flat)


def extract_xmp_xml(image_bytes: bytes) -> str | None:
    """Find embedded `<x:xmpmeta>` or `<rdf:RDF>` XML packet inside raw image bytes."""
    match = _XMP_BLOCK_RE.search(image_bytes)
    if match is None:
        match = _RDF_BLOCK_RE.search(image_bytes)
    if match is None:
        return None
    return match.group(0).decode("utf-8", errors="ignore")


def parse_xmp_crs_settings(xmp_xml: str) -> tuple[dict[str, Any], list[str]]:
    """Parse `crs:` Camera Raw settings from an XMP XML string.

    Returns `(settings_dict, warnings)`.
    - Drops crop, geometry, lens, detail, and local adjustment keys.
    - Maps legacy XMP ColorGradeShadow/Highlight keys to verified LrC 15.5 `SplitToning*` keys.
    - Sets `AlreadyApplied = False` if any transferable settings exist.
    """
    warnings: list[str] = []
    try:
        root = ET.fromstring(xmp_xml)
    except ET.ParseError as exc:
        return {}, [f"Blok XMP ditemukan tetapi gagal diparsing: {exc}"]

    crs_prefix = f"{{{CRS_NS}}}"
    raw_extracted: dict[str, Any] = {}

    for elem in root.iter():
        # 1. Attributes on rdf:Description (standard Adobe XMP serialization)
        for attr_key, attr_val in elem.attrib.items():
            if not attr_key.startswith(crs_prefix):
                continue
            local = attr_key[len(crs_prefix):]
            if _is_stripped_key(local):
                continue
            canonical = XMP_KEY_ALIASES.get(local, local)
            spec = PARAM_SPECS.get(canonical)
            if spec is None:
                continue
            if spec.kind == "curve":
                continue
            parsed = _parse_scalar(attr_val, spec.kind)
            if parsed is not None:
                raw_extracted[canonical] = parsed

        # 2. Child elements (e.g., crs:ToneCurvePV2012 or element-encoded scalars)
        if elem.tag.startswith(crs_prefix):
            local = elem.tag[len(crs_prefix):]
            if _is_stripped_key(local):
                continue
            canonical = XMP_KEY_ALIASES.get(local, local)
            spec = PARAM_SPECS.get(canonical)
            if spec is None:
                continue
            if spec.kind == "curve":
                curve = _parse_curve_element(elem)
                if curve is not None:
                    raw_extracted[canonical] = curve
            elif elem.text and elem.text.strip():
                parsed = _parse_scalar(elem.text, spec.kind)
                if parsed is not None:
                    raw_extracted[canonical] = parsed

    # Determine whether any substantive develop slider is actually present
    substantive = {
        k: v
        for k, v in raw_extracted.items()
        if not k.startswith("Enable") and k not in ("WhiteBalance", "ToneCurveName2012")
    }
    if not substantive:
        return {}, warnings

    raw_extracted["AlreadyApplied"] = False
    return raw_extracted, warnings


def read_xmp_from_file(path: str | Path) -> tuple[dict[str, Any], list[str]]:
    """Inspect an image file for embedded `crs:` XMP develop settings."""
    p = Path(path)
    if not p.is_file():
        return {}, []
    data = p.read_bytes()
    xmp_xml = extract_xmp_xml(data)
    if not xmp_xml:
        return {}, []
    return parse_xmp_crs_settings(xmp_xml)
