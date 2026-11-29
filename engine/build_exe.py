"""Build LookMatch engine executable via PyInstaller (Windows & macOS) and sync into plugin bin/.

Usage:
    # Windows (auto-detects OS, builds onedir into plugin/LookMatch.lrdevplugin/bin/win/)
    engine\\.venv\\Scripts\\python.exe engine\\build_exe.py

    # macOS (auto-detects OS, builds onedir into plugin/LookMatch.lrdevplugin/bin/mac/ or bin/mac/<arch>/)
    engine/.venv/bin/python engine/build_exe.py --target-arch arm64 --mac-subdir arm64
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ENGINE_DIR = ROOT_DIR / "engine"
ENTRY_SCRIPT = ENGINE_DIR / "pyinstaller_entry.py"
PLUGIN_BIN_ROOT = ROOT_DIR / "plugin" / "LookMatch.lrdevplugin" / "bin"

EXCLUDED_MODULES = [
    "cv2",
    "scipy",
    "skimage",
    "torch",
    "torchvision",
    "torchaudio",
    "pytest",
    "_pytest",
    "pygments",
    "tkinter",
    "_tkinter",
    "matplotlib",
    "IPython",
    "networkx",
    "tifffile",
    "imageio",
    "PyQt5",
    "PyQt6",
    "PySide6",
    "wx",
    "pandas",
]


def dir_size_mb(path: Path) -> float:
    if path.is_file():
        return path.stat().st_size / (1024.0 * 1024.0)
    total = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    return total / (1024.0 * 1024.0)


def _detect_platform() -> str:
    sys_name = platform.system().lower()
    if sys_name.startswith("win"):
        return "win"
    if sys_name == "darwin":
        return "mac"
    return "linux"


def _ensure_executable(path: Path) -> None:
    if os.name == "posix" and path.is_file():
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def build(
    mode: str = "onedir",
    sync_plugin: bool = True,
    target_arch: str | None = None,
    mac_subdir: str | None = None,
    out_bin_dir: Path | None = None,
) -> Path:
    plat = _detect_platform()
    exe_name = "lookmatch.exe" if plat == "win" else "lookmatch"

    # Pastikan PyInstaller tersedia di environment Python aktif
    check = subprocess.run(
        [sys.executable, "-c", "import PyInstaller"],
        capture_output=True,
        text=True,
    )
    if check.returncode != 0:
        raise FileNotFoundError(
            "PyInstaller tidak ditemukan di environment Python ini. "
            "Jalankan: pip install -e 'engine[build]'"
        )

    dist_dir = ENGINE_DIR / "dist"
    work_dir = ENGINE_DIR / "build" / f"{plat}_{mode}"
    spec_dir = ENGINE_DIR / "build"

    if dist_dir.exists():
        shutil.rmtree(dist_dir)

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        f"--{mode}",
        "--name",
        "lookmatch",
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(spec_dir),
        "--paths",
        str(ENGINE_DIR),
    ]
    if plat == "mac" and target_arch and target_arch != "native":
        cmd.extend(["--target-arch", target_arch])
    for mod in EXCLUDED_MODULES:
        cmd.extend(["--exclude-module", mod])
    cmd.append(str(ENTRY_SCRIPT))

    print(f"[build_exe] Menjalankan PyInstaller ({plat}, {mode}, arch={target_arch or 'native'})...")
    subprocess.run(cmd, check=True)

    if mode == "onedir":
        bundle_dir = dist_dir / "lookmatch"
        exe_path = bundle_dir / exe_name
        # LookMatch tidak membuka video; hapus DLL/dylib FFmpeg jika terbawa
        for ffmpeg_lib in bundle_dir.rglob("opencv_videoio_ffmpeg*"):
            ffmpeg_lib.unlink(missing_ok=True)
        _ensure_executable(exe_path)
        size_mb = dir_size_mb(bundle_dir)
    else:
        exe_path = dist_dir / exe_name
        bundle_dir = dist_dir
        _ensure_executable(exe_path)
        size_mb = dir_size_mb(exe_path)

    if not exe_path.is_file():
        raise RuntimeError(f"Build gagal: {exe_path} tidak ditemukan.")

    print(f"[build_exe] Build selesai: {exe_path} ({size_mb:.1f} MB)")
    if size_mb > 80.0:
        print(f"[build_exe] PERINGATAN: Ukuran {size_mb:.1f} MB melebihi target NFR-06 (<= 80 MB).")

    if sync_plugin:
        if out_bin_dir is not None:
            dest_dir = out_bin_dir
        elif plat == "win":
            dest_dir = PLUGIN_BIN_ROOT / "win"
        elif plat == "mac":
            dest_dir = PLUGIN_BIN_ROOT / "mac" / mac_subdir if mac_subdir else PLUGIN_BIN_ROOT / "mac"
        else:
            dest_dir = PLUGIN_BIN_ROOT / plat

        if dest_dir.exists():
            shutil.rmtree(dest_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)

        if mode == "onedir":
            for item in bundle_dir.iterdir():
                dest = dest_dir / item.name
                if item.is_dir():
                    shutil.copytree(item, dest, symlinks=(plat != "win"))
                else:
                    shutil.copy2(item, dest)
        else:
            shutil.copy2(exe_path, dest_dir / exe_name)

        _ensure_executable(dest_dir / exe_name)
        print(f"[build_exe] Disalin ke: {dest_dir} ({dir_size_mb(dest_dir):.1f} MB)")

    return exe_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build LookMatch engine executable with PyInstaller.")
    parser.add_argument("--mode", choices=("onedir", "onefile"), default="onedir")
    parser.add_argument("--no-sync", action="store_true", help="Jangan salin hasil ke folder plugin")
    parser.add_argument(
        "--target-arch",
        choices=("native", "arm64", "x86_64", "universal2"),
        default="native",
        help="Target arsitektur PyInstaller (khusus macOS)",
    )
    parser.add_argument(
        "--mac-subdir",
        default=None,
        help="Subfolder di bawah bin/mac/ (mis. arm64 atau x86_64) saat sync",
    )
    parser.add_argument(
        "--out-bin-dir",
        type=Path,
        default=None,
        help="Override direktori tujuan salin binary",
    )
    args = parser.parse_args()
    build(
        mode=args.mode,
        sync_plugin=not args.no_sync,
        target_arch=args.target_arch,
        mac_subdir=args.mac_subdir,
        out_bin_dir=args.out_bin_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
