<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/lookmatch-logo.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/lookmatch-logo-light.svg">
    <img alt="LookMatch Logo" src="assets/branding/lookmatch-logo-light.svg" width="520">
  </picture>

  <h1>LookMatch</h1>

  <p><strong>Reference-driven color grading &amp; Adaptive Idol Look Studio for Adobe Lightroom Classic. 100% offline, fully editable Develop sliders, and one-click undo.</strong></p>

  <p>
    <strong>English</strong> | <a href="README.id.md">Bahasa Indonesia</a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Version-1.5.0-F97316?style=flat-square" alt="Version 1.5.0">
    <img src="https://img.shields.io/badge/Lightroom%20Classic-12.0%2B-31A8FF?style=flat-square&logo=adobelightroomclassic&logoColor=white" alt="Adobe Lightroom Classic 12.0+">
    <img src="https://img.shields.io/badge/Platform-Windows%20%26%20macOS-0078D4?style=flat-square" alt="Windows & macOS">
    <img src="https://img.shields.io/badge/Engine%20Size-64%20MB%20(Pure%20NumPy)-14B8A6?style=flat-square" alt="64 MB Pure NumPy">
    <img src="https://img.shields.io/badge/Privacy-100%25%20Offline-0D9488?style=flat-square" alt="100% Offline">
    <img src="https://img.shields.io/badge/License-MIT-22C55E?style=flat-square" alt="MIT License">
  </p>

  <p>
    <a href="#3-step-installation">3-Step Installation</a> •
    <a href="#key-features">Features</a> •
    <a href="#before--after-preview">Preview</a> •
    <a href="#how-it-works">How It Works</a> •
    <a href="#frequently-asked-questions-faq">FAQ</a> •
    <a href="docs/user-guide.md">User Guide (ID)</a> •
    <a href="CHANGELOG.md">Changelog</a>
  </p>
</div>

---

## Overview

**LookMatch** is an open-source **Adobe Lightroom Classic** plugin paired with a fast, 100% offline local Python engine (`~64 MB`, pure NumPy + Pillow, zero Python installation needed for end users). It offers two complementary workflows inside one tabbed dialog:

1. **Reference Photo Mode:** Pick any JPEG/PNG/WebP reference photo (or another edited photo in your Lightroom catalog) and LookMatch estimates native Lightroom Develop sliders via a **CIELAB pipeline + Differentiable SWD Optimizer + Closed-Loop Lightroom Calibration** to transfer its tone, contrast, white balance, color grading, Presence (`Clarity2012`), RGB curves, and HSL balance onto your RAW or JPEG photos.
2. **Idol Look Studio (`v1.5`):** **10 curated adaptive presets** inspired by Korean fansite (*homma*), K-pop / JKT48 stage, concert, pastel portrait, and daylight editorial photography — backed by **Automatic Target Scene Adaptation** (low-light protection, spotlight recovery, stage LED cast rescue) and **4 composable Quick Effect Modifiers**.

Unlike locked 3D LUTs or cloud AI filters, LookMatch writes directly to **standard Lightroom Classic Develop sliders**. Every adjustment remains fully editable, non-destructive, grouped into a single History step, and reversible with one `Ctrl+Z` / `Cmd+Z`.

> **Disclaimer:** LookMatch is an independent open-source project and is not affiliated with, endorsed by, or sponsored by Adobe Inc. Adobe and Lightroom Classic are registered trademarks of Adobe Inc.

---

## 3-Step Installation

No Python installation is required when using the pre-built release archive.

### Step 1 — Download & Extract
Download the latest release zip from [GitHub Releases](https://github.com/i7i7s/LookMatch---Lightroom-Plugin/releases):
- **Windows (x64):** `LookMatch-v1.5.0-win.zip`
- **macOS (Apple Silicon + Intel):** `LookMatch-v1.5.0-mac.zip` *(or per-arch `-mac-arm64.zip` / `-mac-x86_64.zip`)*

Extract **`LookMatch.lrplugin`** to a permanent folder (do **not** run directly inside a `.zip`):
- Windows: `Documents\Lightroom Plugins\LookMatch.lrplugin`
- macOS: `~/Documents/Lightroom Plugins/LookMatch.lrplugin`

*(Optional SHA-256 verification: `Get-FileHash LookMatch-v1.5.0-win.zip -Algorithm SHA256` on Windows, or `shasum -a 256 LookMatch-v1.5.0-mac.zip` on macOS, compared against the `.sha256` file.)*

### Step 2 — Add to Lightroom Classic
1. Open **Adobe Lightroom Classic** (12.0 or newer).
2. Go to **File > Plug-in Manager...** (`Ctrl + Alt + Shift + ,` / `Cmd + Opt + Shift + ,`).
3. Click **Add**, select the extracted **`LookMatch.lrplugin`** folder, and click **Select Folder** / **Add Plug-in**.

*(Optional auto-load path: drop `LookMatch.lrplugin` into `%APPDATA%\Adobe\Lightroom\Modules\` on Windows or `~/Library/Application Support/Adobe/Lightroom/Modules/` on macOS.)*

### Step 3 — Verify with "Tes Engine"
1. Confirm **LookMatch** shows a green **Installed and running** status at version **`1.5.0`**.
2. Click **Tes Engine** inside Plug-in Manager — you should see `Engine OK, v1.5.0 (...)`.
3. Click **Done** and launch via **File > Plug-in Extras > LookMatch...** (or **Library > Plug-in Extras > LookMatch...**).

> **Windows Defender / Antivirus Note (Unsigned Build):** PyInstaller executables without a commercial signing certificate can occasionally trigger antivirus false positives. If **Tes Engine** reports a missing binary, check **Windows Security > Virus & threat protection > Protection history**, restore if quarantined, and add `LookMatch.lrplugin\bin\win` to Exclusions.
>
> **macOS Gatekeeper Note (Unsigned Build):** If macOS blocks the first run because this open-source build is not Apple-notarized, run:
> ```bash
> xattr -dr com.apple.quarantine "/path/to/LookMatch.lrplugin"
> ```
> *(LookMatch automatically ensures `chmod +x` on the macOS engine binary at runtime.)*

---

## Before / After Preview

<div align="center">
  <img src="assets/screenshots/before-after-demo.jpg" alt="LookMatch Before and After Demo Grid across 5 Looks" width="100%">
  <p><em>Procedural before/after look comparison generated directly by the LookMatch v1.5.0 engine (Original RAW baseline vs. 5 curated adaptive looks with Idol Skin Guard active).</em></p>
</div>

<div align="center">
  <img src="assets/branding/social-preview.png" alt="LookMatch Workflow Overview" width="100%">
</div>

---

## Key Features

- **Dual-Mode Tabbed Workflow:** Switch effortlessly between **Preset Idol (Korea × JKT48)** (10 curated looks with `<` / `>` cycling & Auto-Preview) and **Reference Photo** (disk JPEG/PNG/WebP or first selected catalog photo).
- **Differentiable SWD Optimizer + Closed-Loop Calibration (`FR-15`):** Refines initial CIELAB estimates using analytical NumPy gradients (`~0.6 s`) and optionally re-exports Lightroom's actual rendered preview (up to 2 iterations) to close simulator-vs-Adobe Camera Raw differences with automatic overshoot revert.
- **Full Verified Lightroom Classic PV `15.4` Slider Coverage:** Basic Tone, White Balance (Kelvin for RAW / Incremental for JPEG), Presence (`Clarity2012`, `Texture`, `Dehaze`), Master + RGB Channel Tone Curves, 3-Zone Color Grading, Camera Calibration (`ShadowTint`, R/G/B primaries), 8-band HSL, Vibrance/Saturation, Vignette & Film Grain.
- **Automatic Target Scene Adaptation & 4 Quick Effects:** Detects low-light scenes, highlight clipping, and stage LED color casts; layers **Dreamy Glow**, **Porcelain Skin**, **LED Rescue**, and **Matte Fade** cleanly before strength blending.
- **Asymmetric Skin-Tone Protection (*Idol Skin Guard*):** Automatically activates when skin area exceeds `3%`, keeping Orange/Red Hue tightly bounded (`±15`) while permitting bright *porcelain* skin luminance (`+30`).
- **In-Dialog Live Simulation Preview (`US-09`) & Slider Report (`FR-16`):** Inspect `Reference | Before | After` (or `Before | After`) strips before applying, and review/copy the complete changed-slider & scene report after applying.
- **Selective Slider Groups, Strength (`0–100%`), Batch & 1-Step Undo:** Toggle 5 independent Develop groups, process batches with `.npz` reference caching and safe cancellation, and revert everything with a single `Ctrl+Z` / `Cmd+Z`.
- **Clean `.xmp` Develop Preset Export (`FR-14`):** Export validated Camera Raw PV `15.4` `.xmp` presets into your **LookMatch** preset group without touching crop, camera profile, lens corrections, or local masks.
- **Built-in Plug-in Manager Diagnostics:** Verify engine health (**Tes Engine**), open the log folder (**Buka Folder Log**), and jump to documentation right from Lightroom's Plug-in Manager.

---

## How It Works

LookMatch pairs a zero-dependency **Lua 5.1 Lightroom Classic plugin** with a self-contained **Python 3.11 engine** (`numpy` + `Pillow`, bundled via PyInstaller into `~64 MB`). Communication uses temporary per-session JSON files that are automatically deleted upon completion or cancellation — zero background daemons, zero open ports, and zero network requests during image processing.

```mermaid
flowchart LR
  subgraph LR["Adobe Lightroom Classic (LookMatch.lrplugin)"]
    UI["Dialog.lua<br/>(Idol Presets | Reference | Advanced)"]
    CTRL["LookMatch.lua<br/>(Batch, Closed-Loop, 1x Undo)"]
    EXP["LrExportSession<br/>(768px sRGB Preview)"]
    APPLY["applyDevelopSettings()<br/>+ Report.lua + Preset.lua (.xmp)"]
  end

  subgraph TEMP["Temp Session Folder (Auto-Cleaned)"]
    FILES["preview.jpg • baseline.json<br/>options.json • ref_cache.npz<br/>result.json"]
  end

  subgraph ENG["LookMatch Engine (Pure NumPy + Pillow, ~64 MB)"]
    MODE["XMP Check / CIELAB + SWD Optimizer<br/>or Idol Preset + Scene Auto-Adapt"]
    CLAMP["Quick Modifiers, Strength Blend,<br/>Idol Skin Guard & Group Filter"]
  end

  UI --> CTRL --> EXP --> FILES
  CTRL -- "LrTasks.execute()" --> MODE
  FILES --> MODE --> CLAMP --> FILES --> APPLY
```

---

## Build from Source (Developers)

```powershell
# 1. Clone & set up Python 3.11 virtual environment
git clone https://github.com/i7i7s/LookMatch---Lightroom-Plugin.git
cd LookMatch---Lightroom-Plugin
python -m venv engine\.venv
engine\.venv\Scripts\pip install -e "engine[dev,build]"

# 2. Run all 69 unit & integration tests
engine\.venv\Scripts\pytest.exe engine\tests -v

# 3. Build engine binary (Windows or macOS)
engine\.venv\Scripts\python.exe engine\build_exe.py

# 4. Package clean production LookMatch.lrplugin + ZIP + SHA-256
engine\.venv\Scripts\python.exe tools\package_release.py --platform win
```

For developer setup, `LookMatch.lrdevplugin` reload workflow, and macOS CI details, see [`docs/install-dev.md`](docs/install-dev.md).

---

## Frequently Asked Questions (FAQ)

**Does LookMatch upload my photos or require an internet connection?**
No. All color analysis, optimization, scene adaptation, and preset export run 100% locally on your machine. Temporary preview files are deleted immediately after each session. *(The only URL calls are explicit browser shortcuts when you click "Panduan Pengguna" or "GitHub / Rilis" in Plug-in Manager.)*

**Does it work with Adobe Lightroom (Cloud / Desktop) or Lightroom Mobile?**
No. Adobe only exposes the Lua Develop Plugin SDK in **Adobe Lightroom Classic**. However, `.xmp` presets exported by LookMatch can be synced into Lightroom Cloud/Mobile through Adobe's preset sync.

**Why output Lightroom sliders instead of a `.cube` LUT?**
Native sliders stay fully editable and transparent inside Lightroom's Develop panels — you can inspect every adjustment, tweak individual sliders, protect skin tones natively, and undo in one step.

**Why did Windows Defender or macOS Gatekeeper flag the engine?**
LookMatch is a free, open-source MIT project distributed without paid code-signing certificates. PyInstaller binaries can occasionally trigger heuristic warnings on Windows or Gatekeeper quarantine on macOS. You can verify the file's SHA-256 checksum, inspect the full source code, or build the binary yourself in 2 minutes using the steps above.

**Does LookMatch work on JPEG targets, or only RAW?**
It works on RAW, DNG, JPEG, TIFF, and HEIC files. For non-RAW files, LookMatch automatically uses `IncrementalTemperature` and `IncrementalTint`. RAW/DNG files still provide the cleanest tonal and White Balance headroom.

---

## Roadmap

- [x] **Phase 0 (Research & SDK Setup):** Verified Lightroom Classic SDK 12.0+ / 15.5 (PV 15.4) parameter names, slider read/write, and 768 px preview export.
- [x] **Phase 1 (Python Engine Prototype):** Implemented 9-stage CIELAB computer-vision pipeline, CLI, and SWD evaluation harness.
- [x] **Phase 2 (MVP Plugin, `v0.1`):** End-to-end Lua to PyInstaller engine bridge, dialog UI, strength blending, single-step undo, and XMP shortcut.
- [x] **Phase 3 (Photographer Features, `v0.5`):** Selective slider groups, automatic YCrCb skin protection (`> 3%`), Vignette/Grain estimation, cancelable batch with `.npz` cache, catalog reference mode, and `.xmp` preset export.
- [x] **Phase 4 (Optimization & Closed-Loop, `v1.0`):** Pure-NumPy differentiable simulator & SWD optimizer, closed-loop Lightroom refinement, live preview, slider report, and 69% bundle size reduction (`64.3 MB`).
- [x] **Phase 5B (Idol Look Studio, `v1.5`):** 10 curated adaptive Korea × JKT48 presets, target scene auto-adaptation, 4 Quick Effect modifiers, `v2+` Presence/RGB Curves/Calibration parameters, and asymmetric Idol Skin Guard.
- [x] **Phase 6 (Distribution, `v1.5.0`):** Production `.lrplugin` packaging, Plug-in Manager diagnostics (`PluginInfoProvider.lua`), Windows & macOS (`arm64`/`x86_64`) CI release workflows, SHA-256 checksums, and complete third-party notices.

---

## License & Third-Party Notices

- LookMatch is licensed under the **MIT License** — see [`LICENSE`](LICENSE).
- All bundled runtime libraries, vendored skills, type stubs, and excluded research references are documented in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Author

**Daffa Alwafi** ([@i7i7s](https://github.com/i7i7s)) — [GitHub Repository](https://github.com/i7i7s/LookMatch---Lightroom-Plugin) • [Issues & Feature Requests](https://github.com/i7i7s/LookMatch---Lightroom-Plugin/issues)
