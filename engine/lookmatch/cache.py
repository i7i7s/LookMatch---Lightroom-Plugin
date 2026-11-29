"""Reference image caching for batch LookMatch analysis (`--ref-cache`).

Avoids re-decoding, resizing, CIELAB conversion, XMP scanning, and skin masking
of the reference image across photos 2..N in a batch while guaranteeing
bit-identical results compared to uncached analysis.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from lookmatch.io import LoadedImage

REF_CACHE_VERSION: int = 1


@dataclass(frozen=True)
class ReferenceCacheEntry:
    """Cached reference artifacts stored on disk in a single `.npz` file."""

    has_pixels: bool
    ref_img: LoadedImage | None
    ref_skin_mask: np.ndarray | None
    xmp_settings: dict[str, Any]
    xmp_warnings: list[str]


def _ref_fingerprint(ref_path: Path) -> dict[str, Any]:
    stat = ref_path.stat()
    return {
        "path": str(ref_path.resolve()),
        "size": int(stat.st_size),
        "mtime_ns": int(stat.st_mtime_ns),
    }


def load_ref_cache(cache_path: str | Path, ref_path: Path) -> ReferenceCacheEntry | None:
    """Load cached reference data if the cache exists and matches `ref_path`."""
    cp = Path(cache_path)
    if not cp.is_file():
        return None

    try:
        expected_fp = _ref_fingerprint(ref_path)
    except OSError:
        return None

    try:
        with np.load(cp, allow_pickle=False) as data:
            if "meta_json" not in data:
                return None
            meta = json.loads(str(data["meta_json"].item()))
            if meta.get("version") != REF_CACHE_VERSION:
                return None
            if meta.get("fingerprint") != expected_fp:
                return None

            xmp_settings = meta.get("xmp_settings") or {}
            xmp_warnings = list(meta.get("xmp_warnings") or [])
            has_pixels = bool(meta.get("has_pixels", False))

            if not has_pixels:
                return ReferenceCacheEntry(
                    has_pixels=False,
                    ref_img=None,
                    ref_skin_mask=None,
                    xmp_settings=xmp_settings,
                    xmp_warnings=xmp_warnings,
                )

            rgb = np.array(data["rgb"], dtype=np.float32, copy=True)
            lab = np.array(data["lab"], dtype=np.float32, copy=True)
            valid_mask = np.array(data["valid_mask"], dtype=bool, copy=True)
            ref_skin_mask = np.array(data["skin_mask"], dtype=bool, copy=True)
            orig_width = int(meta["orig_width"])
            orig_height = int(meta["orig_height"])

            ref_img = LoadedImage(
                rgb=rgb,
                lab=lab,
                valid_mask=valid_mask,
                orig_width=orig_width,
                orig_height=orig_height,
                path=ref_path,
            )
            return ReferenceCacheEntry(
                has_pixels=True,
                ref_img=ref_img,
                ref_skin_mask=ref_skin_mask,
                xmp_settings=xmp_settings,
                xmp_warnings=xmp_warnings,
            )
    except Exception:
        # Any corrupted or incompatible cache file is safely ignored and rebuilt.
        return None


def save_ref_cache(
    cache_path: str | Path,
    ref_path: Path,
    xmp_settings: dict[str, Any],
    xmp_warnings: list[str],
    ref_img: LoadedImage | None = None,
    ref_skin_mask: np.ndarray | None = None,
) -> None:
    """Atomically write reference cache data to `cache_path` (uncompressed `.npz`)."""
    cp = Path(cache_path)
    cp.parent.mkdir(parents=True, exist_ok=True)

    has_pixels = ref_img is not None and ref_skin_mask is not None
    meta: dict[str, Any] = {
        "version": REF_CACHE_VERSION,
        "fingerprint": _ref_fingerprint(ref_path),
        "has_pixels": has_pixels,
        "xmp_settings": xmp_settings,
        "xmp_warnings": list(xmp_warnings),
    }
    if ref_img is not None:
        meta["orig_width"] = int(ref_img.orig_width)
        meta["orig_height"] = int(ref_img.orig_height)

    arrays: dict[str, np.ndarray] = {
        "meta_json": np.array(json.dumps(meta, ensure_ascii=False)),
    }
    if has_pixels and ref_img is not None and ref_skin_mask is not None:
        arrays["rgb"] = ref_img.rgb.astype(np.float32, copy=False)
        arrays["lab"] = ref_img.lab.astype(np.float32, copy=False)
        arrays["valid_mask"] = ref_img.valid_mask.astype(bool, copy=False)
        arrays["skin_mask"] = ref_skin_mask.astype(bool, copy=False)

    tmp_path = cp.with_name(f"{cp.name}.{os.getpid()}.tmp")
    try:
        with open(tmp_path, "wb") as fh:
            np.savez(fh, **arrays)
        os.replace(tmp_path, cp)
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
