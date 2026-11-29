"""Build LookMatch engine executable via PyInstaller and sync to plugin/LookMatch.lrdevplugin/bin/win/.

Usage:
    engine\\.venv\\Scripts\\python.exe engine\\build_exe.py [--mode onedir|onefile]
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ENGINE_DIR = ROOT_DIR / "engine"
ENTRY_SCRIPT = ENGINE_DIR / "pyinstaller_entry.py"
PLUGIN_WIN_BIN = ROOT_DIR / "plugin" / "LookMatch.lrdevplugin" / "bin" / "win"

EXCLUDED_MODULES = [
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


def build(mode: str, sync_plugin: bool = True) -> Path:
    pyinstaller_exe = Path(sys.executable).with_name("pyinstaller.exe")
    if not pyinstaller_exe.is_file():
        raise FileNotFoundError(
            f"PyInstaller tidak ditemukan di {pyinstaller_exe}. Jalankan: uv pip install pyinstaller"
        )

    dist_dir = ENGINE_DIR / "dist"
    work_dir = ENGINE_DIR / "build" / mode
    spec_dir = ENGINE_DIR / "build"

    if dist_dir.exists():
        shutil.rmtree(dist_dir)

    cmd = [
        str(pyinstaller_exe),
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
    for mod in EXCLUDED_MODULES:
        cmd.extend(["--exclude-module", mod])
    cmd.append(str(ENTRY_SCRIPT))

    print(f"[build_exe] Menjalankan PyInstaller ({mode})...")
    subprocess.run(cmd, check=True)

    if mode == "onedir":
        bundle_dir = dist_dir / "lookmatch"
        exe_path = bundle_dir / "lookmatch.exe"
        # LookMatch tidak membuka video; hapus DLL FFmpeg OpenCV (~29 MB) agar bundel lebih ramping
        for ffmpeg_dll in bundle_dir.rglob("opencv_videoio_ffmpeg*.dll"):
            ffmpeg_dll.unlink(missing_ok=True)
        size_mb = dir_size_mb(bundle_dir)
    else:
        exe_path = dist_dir / "lookmatch.exe"
        bundle_dir = dist_dir
        size_mb = dir_size_mb(exe_path)

    if not exe_path.is_file():
        raise RuntimeError(f"Build gagal: {exe_path} tidak ditemukan.")

    print(f"[build_exe] Build selesai: {exe_path} ({size_mb:.1f} MB)")

    if sync_plugin:
        if PLUGIN_WIN_BIN.exists():
            shutil.rmtree(PLUGIN_WIN_BIN)
        PLUGIN_WIN_BIN.mkdir(parents=True, exist_ok=True)
        if mode == "onedir":
            for item in bundle_dir.iterdir():
                dest = PLUGIN_WIN_BIN / item.name
                if item.is_dir():
                    shutil.copytree(item, dest)
                else:
                    shutil.copy2(item, dest)
        else:
            shutil.copy2(exe_path, PLUGIN_WIN_BIN / "lookmatch.exe")
        print(f"[build_exe] Disalin ke: {PLUGIN_WIN_BIN} ({dir_size_mb(PLUGIN_WIN_BIN):.1f} MB)")

    return exe_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build LookMatch engine executable with PyInstaller.")
    parser.add_argument("--mode", choices=("onedir", "onefile"), default="onedir")
    parser.add_argument("--no-sync", action="store_true", help="Jangan salin hasil ke folder plugin")
    args = parser.parse_args()
    build(mode=args.mode, sync_plugin=not args.no_sync)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
