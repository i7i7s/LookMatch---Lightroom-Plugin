"""Safe Adobe Lightroom Classic / Camera Raw `.xmp` Develop Preset generator (FR-14).

Follows the validation and safety rules from `.agents/skills/raw-photo-lightroom-preset`:
- Emits ONLY LookMatch-verified develop slider keys (never crop, profile, look, lens, or local masks).
- Validates key names, types, SDK ranges, and monotonic 0..255 point curves (`<rdf:Seq>`).
- Refuses non-`.xmp` extensions, symlinks, existing files (unless `force=True`), and paths
  that collide with RAW/JPEG photo sidecar XMP files even when `force=True`.
- Writes atomically via temporary sibling file + `os.replace`.
"""

from __future__ import annotations

import math
import os
import re
import tempfile
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from lookmatch.params import PARAM_SPECS, XMP_KEY_ALIASES, sanitize_curve

X_NS = "adobe:ns:meta/"
RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
CRS_NS = "http://ns.adobe.com/camera-raw-settings/1.0/"
XML_NS = "http://www.w3.org/XML/1998/namespace"

ET.register_namespace("x", X_NS)
ET.register_namespace("rdf", RDF_NS)
ET.register_namespace("crs", CRS_NS)

IMAGE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".nef", ".nrw", ".dng", ".cr2", ".cr3", ".crw", ".arw", ".sr2", ".srf",
        ".raf", ".rw2", ".rwl", ".orf", ".pef", ".srw", ".raw", ".mrw", ".3fr",
        ".fff", ".iiq", ".mef", ".mos", ".erf", ".kdc", ".dcr", ".x3f", ".gpr",
        ".jpg", ".jpeg", ".jpe", ".tif", ".tiff", ".png", ".heic", ".heif",
        ".webp", ".avif", ".bmp", ".gif", ".psd",
    }
)

# Conservative PV 15.4 Normal Preset base attributes (no CameraProfile, Profile, Look, Crop, or Lens)
PRESET_BASE_ATTRS: dict[str, str] = {
    "PresetType": "Normal",
    "SupportsAmount2": "True",
    "SupportsAmount": "True",
    "SupportsColor": "True",
    "SupportsMonochrome": "True",
    "SupportsHighDynamicRange": "True",
    "SupportsNormalDynamicRange": "True",
    "SupportsSceneReferred": "True",
    "SupportsOutputReferred": "True",
    "RequiresRGBTables": "False",
    "CameraModelRestriction": "",
    "Copyright": "",
    "ContactInfo": "",
    "Version": "15.4",
    "ProcessVersion": "15.4",
    "HasSettings": "True",
}

# SDK-only runtime enable flags & XMP meta flags that should not be written as crs: attributes in presets
_OMITTED_PRESET_KEYS: frozenset[str] = frozenset(
    {
        "AlreadyApplied",
        "EnableToneCurve",
        "EnableColorAdjustments",
        "EnableSplitToning",
        "EnableEffects",
        "EnableCalibration",
    }
)

_ATTR_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")
_INVALID_FILENAME_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def _qname(namespace: str, tag: str) -> str:
    return f"{{{namespace}}}{tag}"


def _attr_name(name: str) -> str:
    if not _ATTR_NAME_RE.fullmatch(name):
        raise ValueError(f"Nama atribut Camera Raw tidak valid: {name!r}")
    return name


def validate_metadata_text(value: str, field: str) -> str:
    """Validate preset display name / group name (non-empty, no control characters)."""
    cleaned = str(value or "").strip()
    if not cleaned:
        raise ValueError(f"{field} tidak boleh kosong")
    for ch in cleaned:
        if ord(ch) < 0x20 or ord(ch) == 0x7F:
            raise ValueError(f"{field} tidak boleh mengandung karakter kontrol: {cleaned!r}")
    return cleaned


def sanitize_preset_filename(name: str) -> str:
    """Convert a user preset name into a safe cross-platform `.xmp` file stem."""
    cleaned = _INVALID_FILENAME_CHARS_RE.sub("_", str(name or "").strip())
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if not cleaned:
        cleaned = "LookMatch Preset"
    return cleaned[:80]


def _format_curve_points(points: Any, key: str) -> list[str]:
    """Validate flat `[x1, y1, ...]` curve and convert to Camera Raw `['x, y', ...]` list."""
    if not isinstance(points, (list, tuple)) or len(points) < 4 or len(points) % 2 != 0:
        raise ValueError(f"{key} harus berupa array pasangan [x, y] minimal 2 titik")

    clean = sanitize_curve(points)
    formatted: list[str] = []
    prev_x = -1
    for i in range(0, len(clean), 2):
        x, y = int(clean[i]), int(clean[i + 1])
        if not (0 <= x <= 255 and 0 <= y <= 255):
            raise ValueError(f"Titik kurva {key} di luar rentang 0..255")
        if x <= prev_x:
            raise ValueError(f"Koordinat x kurva {key} harus naik ketat")
        prev_x = x
        formatted.append(f"{x}, {y}")
    return formatted


def validate_preset_settings(settings: dict[str, Any]) -> tuple[dict[str, str], dict[str, list[str]], list[str]]:
    """Validate LookMatch slider dict for XMP preset export.

    Returns `(attrs, curves, dropped_keys)`:
    - Rejects/skips non-LookMatch keys (crop, lens, profile, look, unknown) cleanly.
    - Enforces SDK ranges from `PARAM_SPECS`.
    """
    if not isinstance(settings, dict):
        raise ValueError("settings harus berupa dictionary")

    attrs: dict[str, str] = {}
    curves: dict[str, list[str]] = {}
    dropped: list[str] = []

    for raw_key, raw_val in settings.items():
        canonical = XMP_KEY_ALIASES.get(str(raw_key), str(raw_key))
        if canonical in _OMITTED_PRESET_KEYS:
            continue

        spec = PARAM_SPECS.get(canonical)
        if spec is None or spec.group == "xmp_meta":
            dropped.append(str(raw_key))
            continue

        _attr_name(canonical)

        if spec.kind == "curve":
            curves[canonical] = _format_curve_points(raw_val, canonical)
            continue

        if spec.kind == "bool":
            if not isinstance(raw_val, bool):
                raise ValueError(f"{canonical} memerlukan boolean")
            attrs[canonical] = "True" if raw_val else "False"
            continue

        if spec.kind == "str":
            val_str = str(raw_val).strip()
            if not val_str:
                raise ValueError(f"{canonical} memerlukan string non-kosong")
            if spec.choices and val_str not in spec.choices:
                raise ValueError(f"{canonical} tidak valid: {val_str!r}")
            attrs[canonical] = val_str
            continue

        if isinstance(raw_val, bool):
            raise ValueError(f"{canonical} memerlukan angka, bukan boolean")
        try:
            num = float(raw_val)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{canonical} memerlukan angka valid, diterima {raw_val!r}") from exc
        if not math.isfinite(num):
            raise ValueError(f"{canonical} bukan angka berhingga")

        if spec.kind == "hue":
            num = float(int(round(num % 360.0)) % 360)
        if spec.sdk_min is not None and num < spec.sdk_min:
            raise ValueError(f"{canonical}={num} di bawah batas SDK {spec.sdk_min}")
        if spec.sdk_max is not None and num > spec.sdk_max:
            raise ValueError(f"{canonical}={num} di atas batas SDK {spec.sdk_max}")

        if spec.kind in ("int", "hue"):
            attrs[canonical] = str(int(round(num)))
        else:
            # Exposure2012 etc.
            attrs[canonical] = f"{num:+.{max(2, spec.precision)}f}" if canonical == "Exposure2012" else format(round(num, spec.precision), ".12g")

    # Keep companion XMP metadata coherent with present sliders
    curve_keys = ("ToneCurvePV2012", "ToneCurvePV2012Red", "ToneCurvePV2012Green", "ToneCurvePV2012Blue")
    if any(ck in curves for ck in curve_keys):
        if any(ck in curves and curves[ck] != ["0, 0", "255, 255"] for ck in curve_keys):
            attrs["ToneCurveName2012"] = "Custom"
        else:
            attrs.setdefault("ToneCurveName2012", "Linear")

    if "Temperature" in attrs or "Tint" in attrs:
        attrs.setdefault("WhiteBalance", "Custom")

    if not attrs and not curves:
        raise ValueError("Tidak ada parameter LookMatch yang valid untuk disimpan sebagai preset.")

    return attrs, curves, dropped


def _render_alt(parent: ET.Element, tag: str, value: str) -> None:
    node = ET.SubElement(parent, _qname(CRS_NS, tag))
    alt = ET.SubElement(node, _qname(RDF_NS, "Alt"))
    item = ET.SubElement(alt, _qname(RDF_NS, "li"))
    item.set(_qname(XML_NS, "lang"), "x-default")
    item.text = value


def _render_curve(parent: ET.Element, key: str, points: list[str]) -> None:
    node = ET.SubElement(parent, _qname(CRS_NS, key))
    seq = ET.SubElement(node, _qname(RDF_NS, "Seq"))
    for pt in points:
        item = ET.SubElement(seq, _qname(RDF_NS, "li"))
        item.text = pt


def render_xmp_preset(
    settings: dict[str, Any],
    name: str,
    group: str = "LookMatch",
    preset_uuid: str | None = None,
) -> tuple[str, list[str]]:
    """Render a validated LookMatch settings dict into an Adobe Camera Raw `.xmp` preset XML string."""
    clean_name = validate_metadata_text(name, "Nama preset")
    clean_group = validate_metadata_text(group, "Grup preset")
    slider_attrs, curves, dropped = validate_preset_settings(settings)

    attrs: dict[str, str] = dict(PRESET_BASE_ATTRS)
    attrs["Cluster"] = clean_group
    attrs["UUID"] = (preset_uuid or str(uuid.uuid4())).upper()
    attrs.update(slider_attrs)

    root = ET.Element(_qname(X_NS, "xmpmeta"), {_qname(X_NS, "xmptk"): "Adobe XMP Core"})
    rdf = ET.SubElement(root, _qname(RDF_NS, "RDF"))
    desc = ET.SubElement(rdf, _qname(RDF_NS, "Description"))
    desc.set(_qname(RDF_NS, "about"), "")

    for key, value in attrs.items():
        desc.set(_qname(CRS_NS, _attr_name(key)), value)

    for key, points in curves.items():
        _render_curve(desc, key, points)

    _render_alt(desc, "Name", clean_name)
    _render_alt(desc, "ShortName", clean_name[:32])
    _render_alt(desc, "SortName", f"{clean_group} {clean_name}")
    _render_alt(desc, "Group", clean_group)

    ET.indent(root, space=" ")
    xml_str = ET.tostring(root, encoding="unicode", short_empty_elements=True) + "\n"
    return xml_str, dropped


def looks_like_photo_sidecar(path: Path) -> Path | None:
    """Return matching sibling image path if `path` looks like a photo sidecar `.xmp`."""
    if not path.parent.exists():
        return None
    target_stem = path.stem.casefold()
    for sibling in path.parent.iterdir():
        if sibling.suffix.casefold() not in IMAGE_EXTENSIONS:
            continue
        if target_stem in {sibling.stem.casefold(), sibling.name.casefold()}:
            return sibling
    return None


def validate_preset_output_path(path: Path, force: bool = False) -> None:
    """Enforce safety guards before writing a `.xmp` preset file."""
    if path.suffix.lower() != ".xmp":
        raise ValueError("File output preset harus berekstensi .xmp")
    if path.is_symlink():
        raise ValueError("Menolak menimpa symlink sebagai preset .xmp")
    if path.exists() and path.is_dir():
        raise ValueError("Path output preset adalah direktori")
    sidecar = looks_like_photo_sidecar(path)
    if sidecar is not None:
        raise ValueError(f"Menolak menulis sidecar foto; ditemukan gambar yang cocok: {sidecar.name}")
    if path.exists() and not force:
        raise ValueError("File preset sudah ada; gunakan nama lain atau aktifkan --force")


def write_xmp_preset(
    settings: dict[str, Any],
    name: str,
    out_path: str | Path,
    group: str = "LookMatch",
    force: bool = False,
    preset_uuid: str | None = None,
) -> tuple[Path, list[str]]:
    """Validate, render, and atomically write a LookMatch `.xmp` develop preset."""
    dest = Path(out_path)
    validate_preset_output_path(dest, force=force)
    xml_content, dropped = render_xmp_preset(
        settings=settings,
        name=name,
        group=group,
        preset_uuid=preset_uuid,
    )

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            delete=False,
            dir=dest.parent,
            prefix=f".{dest.name}.",
            suffix=".tmp",
        ) as fh:
            tmp_path = Path(fh.name)
            fh.write(xml_content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, dest)
        tmp_path = None
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)

    return dest, dropped
