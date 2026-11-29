"""Package LookMatch.lrdevplugin into a clean release LookMatch.lrplugin + zip + SHA-256 checksum.

Strips all developer scripts (DumpSettings.lua, TestWrite.lua, TestExport.lua) and dev menus
from Info.lua, bundles platform binaries (`bin/win` or `bin/mac`), preserves POSIX +x bits inside
macOS zip archives, and outputs:
    dist/release/LookMatch-v<version>-<platform>.zip
    dist/release/LookMatch-v<version>-<platform>.zip.sha256

Usage:
    # Package Windows release using existing plugin/LookMatch.lrdevplugin/bin/win
    engine\\.venv\\Scripts\\python.exe tools\\package_release.py --platform win

    # Package macOS release (single-arch or combined arm64 + x86_64)
    python3 tools/package_release.py --platform mac --mac-bin-dir dist/mac_bin
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEV_PLUGIN_DIR = ROOT_DIR / "plugin" / "LookMatch.lrdevplugin"
DEFAULT_OUT_DIR = ROOT_DIR / "dist" / "release"

# Daftar file produksi yang disertakan di LookMatch.lrplugin (dev scripts TIDAK termasuk)
PRODUCTION_LUA_FILES = [
    "PluginInfoProvider.lua",
    "LookMatch.lua",
    "Dialog.lua",
    "Engine.lua",
    "Preset.lua",
    "Report.lua",
    "JSON.lua",
    "Logger.lua",
]

PRODUCTION_ASSET_FILES = [
    "placeholder.png",
]

DEV_ONLY_FILES = {
    "DumpSettings.lua",
    "TestWrite.lua",
    "TestExport.lua",
}

IGNORED_NAMES = {".DS_Store", "Thumbs.db", "__pycache__"}


def read_engine_version() -> str:
    init_file = ROOT_DIR / "engine" / "lookmatch" / "__init__.py"
    text = init_file.read_text(encoding="utf-8")
    m = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    if not m:
        raise RuntimeError(f"Gagal membaca __version__ dari {init_file}")
    return m.group(1)


def parse_semver(version: str) -> tuple[int, int, int]:
    parts = version.split(".")
    if len(parts) != 3:
        raise ValueError(f"Versi harus berformat X.Y.Z, ditemukan: {version}")
    return int(parts[0]), int(parts[1]), int(parts[2])


def generate_release_info_lua(version: str, build_id: str) -> str:
    major, minor, revision = parse_semver(version)
    return f'''--[[
    Info.lua
    Manifest rilis plugin LookMatch v{version} untuk Adobe Lightroom Classic (SDK 12.0+)
]]

return {{
    LrSdkVersion = 12.0,
    LrSdkMinimumVersion = 12.0,
    LrToolkitIdentifier = "com.lookmatch.plugin",
    LrPluginName = "LookMatch",
    LrPluginInfoUrl = "https://github.com/i7i7s/LookMatch---Lightroom-Plugin",
    LrPluginInfoProvider = "PluginInfoProvider.lua",

    LrLibraryMenuItems = {{
        {{
            title = "LookMatch...",
            file = "LookMatch.lua",
        }},
    }},

    LrExportMenuItems = {{
        {{
            title = "LookMatch...",
            file = "LookMatch.lua",
        }},
    }},

    VERSION = {{
        major = {major},
        minor = {minor},
        revision = {revision},
        build = "{build_id}",
        display = "{version}",
    }},
}}
'''


def generate_install_readme(version: str, platform_label: str) -> str:
    is_mac = platform_label.startswith("mac")
    if is_mac:
        os_notes = """Catatan macOS (Gatekeeper / Unsigned Build):
Jika macOS memblokir engine saat pertama kali dijalankan (karena build open-source
ini belum dinotarisasi Apple), buka Terminal lalu jalankan perintah berikut pada
folder LookMatch.lrplugin hasil ekstrak:

    xattr -dr com.apple.quarantine "/path/ke/LookMatch.lrplugin"

Setelah itu klik "Tes Engine" di Lightroom Classic > File > Plug-in Manager > LookMatch.
"""
    else:
        os_notes = """Catatan Windows Defender / Antivirus:
Binary lookmatch.exe dibuat menggunakan PyInstaller dan bersifat 100% offline.
Jika Windows Defender atau antivirus pihak ketiga salah mendeteksi (false positive)
dan Lightroom melaporkan "Engine tidak ditemukan":
1. Buka Windows Security > Virus & threat protection > Protection history.
2. Pulihkan (Restore) jika terkarantina, lalu tambahkan folder LookMatch.lrplugin\\bin\\win
   ke daftar Exclusions.
3. Klik "Tes Engine" di Lightroom Classic > File > Plug-in Manager > LookMatch.
"""

    return f"""LookMatch v{version} ({platform_label}) — Panduan Instalasi Cepat (3 Langkah)
==========================================================================

Persyaratan: Adobe Lightroom Classic 12.0 atau lebih baru.

1. Ekstrak folder `LookMatch.lrplugin` dari arsip ZIP ini ke lokasi permanen
   (JANGAN jalankan langsung dari dalam file ZIP), misalnya:
   - Windows: Documents\\Lightroom Plugins\\LookMatch.lrplugin
   - macOS:   ~/Documents/Lightroom Plugins/LookMatch.lrplugin

   (Opsional auto-load tanpa perlu klik Add: salin ke folder Modules Lightroom:
    Windows: %APPDATA%\\Adobe\\Lightroom\\Modules\\
    macOS:   ~/Library/Application Support/Adobe/Lightroom/Modules/)

2. Buka Adobe Lightroom Classic > File > Plug-in Manager...
   Klik tombol "Add" (pojok kiri bawah), pilih folder `LookMatch.lrplugin`,
   lalu klik "Select Folder" / "Add Plug-in".

3. Pastikan status LookMatch berwarna hijau ("Installed and running", versi {version}),
   klik tombol "Tes Engine" untuk memverifikasi engine ("Engine OK, v{version}"),
   lalu klik "Done".

Cara Pakai:
- Pilih 1 atau lebih foto RAW/JPEG di Library atau Develop.
- Buka File > Plug-in Extras > LookMatch... (atau Library > Plug-in Extras > LookMatch...).

{os_notes}
Dokumentasi lengkap & sumber kode (Lisensi MIT):
https://github.com/i7i7s/LookMatch---Lightroom-Plugin
"""


def _is_macos_executable(rel_path: Path) -> bool:
    parts = rel_path.parts
    if len(parts) >= 3 and parts[0] == "bin" and parts[1] == "mac":
        if rel_path.name == "lookmatch":
            return True
        if rel_path.suffix in (".dylib", ".so"):
            return True
    return False


def _compile_lua_file(luac_bin: str, src: Path, dst: Path) -> None:
    subprocess.run([luac_bin, "-o", str(dst), str(src)], check=True)


def _copy_tree_clean(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.name in IGNORED_NAMES or item.suffix == ".log":
            continue
        target = dst / item.name
        if item.is_dir():
            _copy_tree_clean(item, target)
        else:
            shutil.copy2(item, target)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_size_mb(path: Path) -> float:
    total = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    return total / (1024.0 * 1024.0)


def create_release_zip(stage_root: Path, zip_path: Path, is_mac: bool) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in sorted(stage_root.rglob("*")):
            if not file_path.is_file():
                continue
            arcname = file_path.relative_to(stage_root).as_posix()
            # Relatif terhadap LookMatch.lrplugin/ untuk cek bit eksekusi macOS
            rel_in_plugin = (
                file_path.relative_to(stage_root / "LookMatch.lrplugin")
                if arcname.startswith("LookMatch.lrplugin/")
                else Path(arcname)
            )

            zinfo = zipfile.ZipInfo(arcname)
            st = file_path.stat()
            zinfo.date_time = (2026, 11, 29, 0, 0, 0)
            zinfo.compress_type = zipfile.ZIP_DEFLATED

            if is_mac and _is_macos_executable(rel_in_plugin):
                # POSIX rwxr-xr-x agar bit eksekusi tidak hilang saat unzip di macOS
                zinfo.create_system = 3
                zinfo.external_attr = (stat.S_IFREG | 0o755) << 16
            elif is_mac:
                zinfo.create_system = 3
                zinfo.external_attr = (stat.S_IFREG | 0o644) << 16
            else:
                zinfo.external_attr = (st.st_mode & 0xFFFF) << 16

            with file_path.open("rb") as fh:
                zf.writestr(zinfo, fh.read())


def package_release(
    target_platform: str,
    version: str,
    out_dir: Path,
    bin_dir: Path | None = None,
    mac_arm64_dir: Path | None = None,
    mac_x86_64_dir: Path | None = None,
    build_id: str = "20261129",
    compile_lua: bool = False,
    luac_bin: str = "luac",
    keep_stage: bool = False,
) -> tuple[Path, Path]:
    stage_root = out_dir / f"_stage_{target_platform}"
    if stage_root.exists():
        shutil.rmtree(stage_root)
    plugin_out = stage_root / "LookMatch.lrplugin"
    plugin_out.mkdir(parents=True, exist_ok=True)

    # 1. Tulis Info.lua produksi (bebas menu dev)
    (plugin_out / "Info.lua").write_text(
        generate_release_info_lua(version, build_id),
        encoding="utf-8",
        newline="\n",
    )

    # 2. Salin (atau kompilasi opsional) seluruh file Lua produksi
    for lua_name in PRODUCTION_LUA_FILES:
        src = DEV_PLUGIN_DIR / lua_name
        if not src.is_file():
            raise FileNotFoundError(f"File plugin wajib tidak ditemukan: {src}")
        dst = plugin_out / lua_name
        if compile_lua:
            _compile_lua_file(luac_bin, src, dst)
        else:
            shutil.copy2(src, dst)

    # 3. Salin aset plugin & file lisensi
    for asset_name in PRODUCTION_ASSET_FILES:
        src = DEV_PLUGIN_DIR / asset_name
        if not src.is_file():
            raise FileNotFoundError(f"Aset plugin wajib tidak ditemukan: {src}")
        shutil.copy2(src, plugin_out / asset_name)

    for doc_name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        src = ROOT_DIR / doc_name
        if src.is_file():
            shutil.copy2(src, plugin_out / doc_name)

    # 4. Salin binary engine sesuai platform
    is_mac = target_platform.startswith("mac")
    if target_platform == "win":
        src_bin = bin_dir or (DEV_PLUGIN_DIR / "bin" / "win")
        exe_check = src_bin / "lookmatch.exe"
        if not exe_check.is_file():
            raise FileNotFoundError(
                f"Binary Windows tidak ditemukan di {exe_check}. Jalankan engine/build_exe.py dulu."
            )
        _copy_tree_clean(src_bin, plugin_out / "bin" / "win")
    elif is_mac:
        mac_bin_root = plugin_out / "bin" / "mac"
        if mac_arm64_dir or mac_x86_64_dir:
            if mac_arm64_dir:
                if not (mac_arm64_dir / "lookmatch").is_file():
                    raise FileNotFoundError(f"Binary macOS arm64 tidak ditemukan di {mac_arm64_dir}")
                _copy_tree_clean(mac_arm64_dir, mac_bin_root / "arm64")
            if mac_x86_64_dir:
                if not (mac_x86_64_dir / "lookmatch").is_file():
                    raise FileNotFoundError(f"Binary macOS x86_64 tidak ditemukan di {mac_x86_64_dir}")
                _copy_tree_clean(mac_x86_64_dir, mac_bin_root / "x86_64")
        else:
            src_bin = bin_dir or (DEV_PLUGIN_DIR / "bin" / "mac")
            if not (src_bin / "lookmatch").is_file() and not (src_bin / "arm64" / "lookmatch").is_file() and not (src_bin / "x86_64" / "lookmatch").is_file():
                raise FileNotFoundError(f"Binary macOS tidak ditemukan di {src_bin}.")
            _copy_tree_clean(src_bin, mac_bin_root)
    else:
        raise ValueError(f"Platform tidak didukung: {target_platform}")

    # Validasi ketat: pastikan TIDAK ADA file dev ikut terpaket
    for dev_file in DEV_ONLY_FILES:
        if (plugin_out / dev_file).exists():
            raise RuntimeError(f"File dev tidak boleh masuk ke .lrplugin: {dev_file}")

    info_text = (plugin_out / "Info.lua").read_text(encoding="utf-8")
    if "LookMatch Dev" in info_text:
        raise RuntimeError("Menu dev masih ditemukan di Info.lua rilis!")

    # 5. Tulis panduan instalasi cepat di akar arsip zip
    (stage_root / "INSTALL.txt").write_text(
        generate_install_readme(version, target_platform),
        encoding="utf-8",
        newline="\r\n" if target_platform == "win" else "\n",
    )

    plugin_mb = dir_size_mb(plugin_out)
    zip_name = f"LookMatch-v{version}-{target_platform}.zip"
    zip_path = out_dir / zip_name
    create_release_zip(stage_root, zip_path, is_mac=is_mac)

    digest = sha256_file(zip_path)
    sha_path = out_dir / f"{zip_name}.sha256"
    sha_path.write_text(f"{digest}  {zip_name}\n", encoding="utf-8", newline="\n")

    zip_mb = zip_path.stat().st_size / (1024.0 * 1024.0)
    print(f"[package_release] LookMatch.lrplugin: {plugin_mb:.1f} MB (uncompressed)")
    print(f"[package_release] ZIP dibuat: {zip_path} ({zip_mb:.1f} MB)")
    print(f"[package_release] SHA-256:    {digest}")

    if not keep_stage:
        shutil.rmtree(stage_root, ignore_errors=True)

    return zip_path, sha_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Package LookMatch.lrplugin release zip + SHA-256.")
    parser.add_argument(
        "--platform",
        choices=("win", "mac", "mac-arm64", "mac-x86_64"),
        required=True,
        help="Target platform rilis",
    )
    parser.add_argument("--version", default=None, help="Override versi (default baca dari engine/lookmatch/__init__.py)")
    parser.add_argument("--build-id", default="20261129", help="String build untuk Info.lua VERSION.build")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--bin-dir", type=Path, default=None, help="Direktori binary engine sumber")
    parser.add_argument("--mac-arm64-dir", type=Path, default=None, help="Direktori binary macOS arm64 (untuk paket gabungan mac)")
    parser.add_argument("--mac-x86-64-dir", type=Path, default=None, help="Direktori binary macOS x86_64 (untuk paket gabungan mac)")
    parser.add_argument("--compile-lua", action="store_true", help="Kompilasi file Lua menjadi bytecode memakai luac (opsional)")
    parser.add_argument("--luac", default="luac", help="Path binary luac jika --compile-lua aktif")
    parser.add_argument("--keep-stage", action="store_true", help="Pertahankan folder staging LookMatch.lrplugin untuk inspeksi/uji lokal")
    args = parser.parse_args()

    version = args.version or read_engine_version()
    package_release(
        target_platform=args.platform,
        version=version,
        out_dir=args.out_dir,
        bin_dir=args.bin_dir,
        mac_arm64_dir=args.mac_arm64_dir,
        mac_x86_64_dir=args.mac_x86_64_dir,
        build_id=args.build_id,
        compile_lua=args.compile_lua,
        luac_bin=args.luac,
        keep_stage=args.keep_stage,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
