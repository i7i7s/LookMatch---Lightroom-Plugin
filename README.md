<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/lookmatch-logo.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/lookmatch-logo-light.svg">
    <img alt="LookMatch Logo" src="assets/branding/lookmatch-logo-light.svg" width="520">
  </picture>

  <h1>LookMatch</h1>

  <p><strong>Reference-driven color grading for Adobe Lightroom Classic. 100% offline, fully editable Develop sliders, and one-click undo.</strong></p>

  <p>
    <strong>English</strong> | <a href="README.id.md">Bahasa Indonesia</a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Version-0.5.0-F97316?style=flat-square" alt="Version 0.5.0">
    <img src="https://img.shields.io/badge/Lightroom%20Classic-12.0%2B-31A8FF?style=flat-square&logo=adobelightroomclassic&logoColor=white" alt="Adobe Lightroom Classic 12.0+">
    <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D4?style=flat-square&logo=windows&logoColor=white" alt="Windows 10/11">
    <img src="https://img.shields.io/badge/Lua-5.1-2C2D72?style=flat-square&logo=lua&logoColor=white" alt="Lua 5.1">
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/Privacy-100%25%20Offline-14B8A6?style=flat-square" alt="100% Offline">
    <img src="https://img.shields.io/badge/License-MIT-22C55E?style=flat-square" alt="MIT License">
  </p>

  <p>
    <a href="#installation-guide">Installation</a> •
    <a href="#how-to-use">How to Use</a> •
    <a href="#how-it-works">How It Works</a> •
    <a href="#tech-stack">Tech Stack</a> •
    <a href="#roadmap">Roadmap</a> •
    <a href="#contributing-guidelines">Contributing</a>
  </p>
</div>

---

## Project Overview

**LookMatch** is an open-source **Adobe Lightroom Classic** plugin paired with a local Python computer-vision engine. Pick any reference photo whose color grade you admire, whether a JPEG/PNG/WebP saved from the web or another edited photo in your Lightroom catalog, and LookMatch estimates the native Lightroom Develop sliders needed to bring that tone, contrast, white balance, color grading, and HSL balance onto your own RAW or JPEG photos.

Unlike black-box filters or baked 3D LUTs, LookMatch writes directly to standard **Lightroom Classic Develop parameters**. Every result stays completely editable, non-destructive, recorded as a single History step, and reversible with a single `Ctrl+Z` (or `Cmd+Z`). Everything runs locally on your machine with zero cloud uploads.

> **Disclaimer:** LookMatch is an independent open-source project and is not affiliated with, endorsed by, or sponsored by Adobe Inc. Adobe and Lightroom Classic are registered trademarks of Adobe Inc.

---

## Why LookMatch?

Photographers regularly gather color inspiration from editorial shoots, film stills, or portfolios, only to spend 15 to 30 minutes manually nudging dozens of sliders in Lightroom's Reference View by trial and error.

| Challenge | How LookMatch Solves It |
|---|---|
| **Reference photos from the web have no edit metadata** | Analyzes pixel-level luminance curves, near-neutral chromaticity, zone tinting, and per-band HSL distributions in CIELAB space, and automatically checks for embedded `crs:` XMP metadata first when present. |
| **Scene content differs from your photo** | Rather than copying naive average colors (which breaks when matching a beach reference to a street portrait), LookMatch weights near-neutral pixels for White Balance & Color Grading and only adjusts HSL bands present in both images. |
| **Locked LUTs & third-party apps break workflow** | Outputs native Lightroom Classic Develop sliders and clean `.xmp` Develop Presets directly inside your catalog. No round-tripping to external editors. |
| **Color matching ruins skin tones on portraits** | Automatic YCrCb skin detection protects faces whenever skin exceeds 3% of the frame, excluding skin pixels from WB/Color Grading estimation and bounding Orange/Red HSL shifts. |
| **Privacy & subscription fatigue** | 100% offline local execution. No accounts, no telemetry, and no images ever leave your computer. |

---

## Key Features

- **Reference-to-Slider Estimation (CIELAB Pipeline):** Estimates Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Tone Curve (`ToneCurvePV2012`), White Balance (`Temperature`/`Tint` for RAW or `IncrementalTemperature`/`IncrementalTint` for non-RAW), 3-Zone Color Grading (Shadows/Midtones/Highlights + Blending/Balance), 8-band HSL (Hue, Saturation, Luminance), Vibrance, Saturation, and optional Post-Crop Vignette & Film Grain.
- **Native Editable Sliders & Single-Step Undo:** Applies changes via `photo:applyDevelopSettings()` inside a single `catalog:withWriteAccessDo` transaction, logged in Develop History as `LookMatch: <reference name>`. Press `Ctrl+Z` once to revert everything cleanly.
- **Strength Blending (`0–100%`):** Scales every estimated slider smoothly from your photo's current baseline (`final = baseline + k × (estimated − baseline)`), defaulting to `80%`.
- **Selective Slider Groups:** Toggle any combination of 5 groups (**Tone & Contrast**, **White Balance**, **Color Grading**, **HSL & Saturation**, **Grain/Vignette**). Unchecked groups are strictly excluded by both the Python engine and Lua plugin so untouched sliders remain intact.
- **Automatic Skin-Tone Protection:** Built-in YCrCb skin masking (`Auto > 3%`, `Always On`, or `Off`) keeps portrait skin natural even when matching strongly tinted references.
- **Catalog Photo as Reference:** Select 2 or more photos in Lightroom Classic and use the first selected photo as the reference for the rest, with no disk browsing required.
- **Embedded XMP Shortcut:** Detects existing Lightroom/Camera Raw `crs:` metadata in reference files and asks whether to apply the exact embedded settings or run pixel analysis instead.
- **Batch Processing with Reference Caching & Safe Cancellation:** Process dozens of photos in one run. Reference statistics are cached (`.npz`) after the first photo, per-photo errors are isolated so one offline file won't abort the batch, and clicking cancel cleans up all temporary files safely.
- **Clean `.xmp` Develop Preset Export:** Optionally save the resulting look as a validated Camera Raw PV `15.4` `.xmp` Develop Preset under the **LookMatch** preset group, containing only LookMatch color/tone sliders (never crop, camera profiles, lens corrections, or local masks).
- **Standalone CLI & Simulation Tools:** Developers and power users can run `lookmatch analyze`, `lookmatch simulate`, and `lookmatch export-preset` directly from the command line.

---

## How It Works

LookMatch splits responsibilities cleanly between a lightweight **Lua 5.1 Lightroom Classic plugin** and a self-contained **Python computer-vision engine** bundled via PyInstaller. Communication uses temporary session directories and JSON contracts, with no local servers, open ports, or network calls.

```mermaid
flowchart LR
  subgraph LR["Adobe Lightroom Classic (Lua 5.1 Plugin)"]
    UI["Dialog.lua<br/>(Reference, Strength, Groups,<br/>Skin Protect, Preset)"]
    CTRL["LookMatch.lua<br/>(Batch Loop, Progress, Undo)"]
    EXP["LrExportSession<br/>(768px sRGB Preview)"]
    APPLY["applyDevelopSettings()<br/>+ Preset.lua (.xmp)"]
  end

  subgraph TEMP["Temp Session Folder (Auto-Cleaned)"]
    FILES["preview.jpg • baseline.json<br/>options.json • ref_cache.npz<br/>result.json"]
  end

  subgraph ENG["LookMatch Engine (Python 3.11 / PyInstaller)"]
    XMP["1. XMP crs: Check"]
    CV["2. CIELAB + YCrCb Pipeline<br/>(Skin Mask → Tone → WB →<br/>Color Grading → Sat → HSL → Effects)"]
    CLAMP["3. Strength Blend,<br/>Safe Clamping & Group Filter"]
  end

  UI --> CTRL
  CTRL --> EXP --> FILES
  CTRL -- "LrTasks.execute()" --> XMP
  FILES --> XMP
  XMP -- "No XMP / Pixel Mode" --> CV --> CLAMP
  XMP -- "Use Embedded XMP" --> CLAMP
  CLAMP --> FILES --> APPLY
```

### Computer Vision Pipeline (Engine v0.5)

1. **Preprocess:** Resizes reference and target previews to a `512 px` long edge, converts sRGB to CIELAB, and discards clipped pixels (`L* < 1` or `L* > 99`).
2. **Skin Masking:** Detects skin-tone regions in YCrCb space with an RGB chroma guard (`R - B >= 18`). In `auto` mode, protection activates whenever target skin exceeds `3%`.
3. **Tone & Contrast:** Performs smoothed L\* CDF histogram matching to estimate `Exposure2012`, `Contrast2012`, `Highlights2012`, `Shadows2012`, `Whites2012`, `Blacks2012`, and a monotonic 5 to 7 point residual `ToneCurvePV2012`.
4. **Global White Balance:** Compares chroma-weighted near-neutral midtone pixels (`a*`, `b*`) to estimate `Temperature` / `Tint` (RAW) or `IncrementalTemperature` / `IncrementalTint` (non-RAW).
5. **3-Zone Color Grading:** Splits pixels into Shadows (`L* < 30`), Midtones (`30–70`), and Highlights (`L* > 70`), computing near-neutral hue/saturation vectors for Lightroom's Color Grading wheels.
6. **Global Saturation & Vibrance:** Compares chroma percentiles to separate subtle low-chroma lift (`Vibrance`) from global chroma shifts (`Saturation`).
7. **Per-Band HSL (8 Bands):** Measures median Hue, Saturation, and Luminance deltas across Red, Orange, Yellow, Green, Aqua, Blue, Purple, and Magenta, adjusting only bands sufficiently represented (`>= 2%`) in both photos.
8. **Optional Effects:** Estimates `PostCropVignetteAmount` (corner-to-center luminance ratio with quadrant symmetry damping) and `GrainAmount` (Immerkaer 3×3 Laplacian MAD on flat non-clipped regions).
9. **Post-Processing:** Applies strength scaling, SDK & safety clamping, skin-tone Orange/Red limits (`±15`), and group filtering before writing `result.json`.

---

## Screenshots / Demo Section

<div align="center">
  <img src="assets/branding/social-preview.png" alt="LookMatch Visual Overview" width="100%">
</div>

> **Note on Live Lightroom Screenshots:** The visual above illustrates LookMatch's architecture and slider workflow. Real Lightroom Classic before/after comparisons and plugin dialog screenshots can be added under `assets/screenshots/` as public releases are packaged.
>
> You can also generate side-by-side `Reference | Target | LookMatch Result` comparison strips locally using the built-in simulator:
> ```powershell
> lookmatch simulate --ref path/to/ref.jpg --target path/to/target.jpg --settings result.json --compare --out compare.jpg
> ```

---

## Tech Stack

### Programming Languages
![Lua 5.1](https://img.shields.io/badge/Lua-5.1-2C2D72?style=flat-square&logo=lua&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)

### Frameworks & Libraries
![NumPy](https://img.shields.io/badge/NumPy-%E2%89%A51.26-013243?style=flat-square&logo=numpy&logoColor=white)
![Pillow](https://img.shields.io/badge/Pillow-%E2%89%A510.2-3776AB?style=flat-square)
![SciPy](https://img.shields.io/badge/SciPy-%E2%89%A51.12%20(dev)-8CAAE6?style=flat-square&logo=scipy&logoColor=white)

- **Python Engine Core:** `numpy` (vectorized CIELAB/YCrCb color math & CDF matching), `Pillow` (image loading, EXIF orientation, resizing, comparison strips), Python standard library (`argparse`, `json`, `xml.etree.ElementTree`, `dataclasses`, `pathlib`, `tempfile`, `uuid`).
- **Lua Plugin Core:** Zero-dependency pure Lua 5.1, including a custom sandbox-safe `JSON.lua` encoder/decoder.

### Adobe Lightroom SDK / API
![Lightroom Classic SDK](https://img.shields.io/badge/Lightroom%20Classic%20SDK-12.0%2B%20(PV%2015.4)-31A8FF?style=flat-square&logo=adobelightroomclassic&logoColor=white)

- Uses `LrApplication`, `LrBinding`, `LrCatalog`, `LrDate`, `LrDialogs`, `LrExportSession`, `LrFileUtils`, `LrFunctionContext`, `LrLogger`, `LrPathUtils`, `LrPrefs`, `LrProgressScope`, `LrTasks`, and `LrView`.
- Generates validated Camera Raw Process Version `15.4` `.xmp` Develop Presets.

### Development Tools
![pytest](https://img.shields.io/badge/pytest-%E2%89%A58.0-0A9EDC?style=flat-square&logo=pytest&logoColor=white)
![LuaLS](https://img.shields.io/badge/LuaLS-Type%20Checked-2C2D72?style=flat-square&logo=lua&logoColor=white)

- `pytest` for engine unit & contract tests (`46` automated tests across 11 test modules).
- `LuaLS` (`lua-language-server`) configured via [`.luarc.json`](.luarc.json) with bundled [`lightroom-sdk-types`](tools/lightroom-sdk-types/) stubs for all 59 Lightroom Classic SDK modules.

### Build & Packaging Tools
![PyInstaller](https://img.shields.io/badge/PyInstaller-%E2%89%A56.0-FFCC00?style=flat-square&logoColor=black)
![setuptools](https://img.shields.io/badge/setuptools-%E2%89%A568.0-3776AB?style=flat-square)

- `setuptools` & `wheel` (`engine/pyproject.toml`) for Python package management.
- `PyInstaller` (`engine/build_exe.py`) for compiling the standalone `lookmatch.exe` (`onedir` or `onefile`) so end users never need to install Python.

### External Dependencies
- **Adobe Lightroom Classic 12.0+** (verified on `15.5` with Process Version `15.4`).
- No cloud APIs, no internet connection, and no external databases required.

---

## System Requirements

| Requirement | Minimum / Supported | Notes |
|---|---|---|
| **Host Application** | Adobe Lightroom Classic **12.0+** | Verified on Lightroom Classic `15.5` (PV `15.4`). Lightroom Cloud / Mobile is not supported (no Develop plugin SDK). |
| **Operating System** | **Windows 10 / 11 (64-bit)** | Pre-configured build target (`bin/win/lookmatch.exe`). macOS Lua paths are prepared, while native macOS engine packaging is planned for Phase 6. |
| **Python (Source Builds Only)** | **Python 3.11+** | Only required if you build the engine from source or run the CLI directly. Not needed when using a pre-built release bundle. |
| **Supported Reference Formats** | `.jpg`, `.jpeg`, `.png`, `.webp` (up to 50 MP) | WebP works for color analysis; Lightroom's dialog preview widget only renders JPEG/PNG thumbnails. |
| **Supported Target Photos** | RAW, DNG, JPEG, TIFF, HEIC | Works on any photo in your catalog; **RAW / DNG** files yield the best dynamic range and White Balance accuracy. |

---

## Installation Guide

### Before You Begin

1. Make sure **Adobe Lightroom Classic** (version 12.0 or newer) is installed.
2. If you are installing from source (no pre-built release archive yet), install **Python 3.11+** (and optionally [`uv`](https://docs.astral.sh/uv/) for faster virtual environment setup).

---

### Option A: Windows (Build & Install from Source)

1. **Clone the repository:**
   ```powershell
   git clone https://github.com/i7i7s/LookMatch---Lightroom-Plugin.git
   cd LookMatch---Lightroom-Plugin
   ```

2. **Create a Python virtual environment and install dependencies:**
   ```powershell
   python -m venv engine\.venv
   engine\.venv\Scripts\pip install -e "engine[dev,build]"
   ```
   *(Or using `uv`: `uv venv engine\.venv --python 3.11 && uv pip install --python engine\.venv\Scripts\python.exe -e "engine[dev,build]"`)*

3. **Build the standalone engine executable (`lookmatch.exe`):**
   ```powershell
   engine\.venv\Scripts\python.exe engine\build_exe.py
   ```
   This builds the PyInstaller `onedir` bundle and automatically copies it into `plugin\LookMatch.lrdevplugin\bin\win\`.

4. **Verify the compiled engine binary:**
   ```powershell
   plugin\LookMatch.lrdevplugin\bin\win\lookmatch.exe --help
   ```

5. **Add the plugin to Adobe Lightroom Classic:**
   - Open **Adobe Lightroom Classic**.
   - Go to **File > Plug-in Manager...** (shortcut: `Ctrl + Alt + Shift + ,`).
   - Click **Add** in the bottom-left corner.
   - Select the folder `plugin\LookMatch.lrdevplugin` and click **Select Folder**.

6. **Enable and verify:**
   - Confirm **LookMatch** appears in the left sidebar with a green indicator (**Installed and running**) and version **`0.5`**.
   - Click **Done**.
   - Confirm **File > Plug-in Extras > LookMatch...** and **Library > Plug-in Extras > LookMatch...** are visible.

> **Windows Defender / Antivirus Note:** Unsigned PyInstaller executables can occasionally be flagged or quarantined by antivirus software. If Lightroom reports *"Engine executable not found"*, add an exclusion for `plugin\LookMatch.lrdevplugin\bin\win\`.

---

### Option B: Pre-Built Release Archive (When Available)

1. Download and extract the latest `LookMatch.lrplugin` release zip to a permanent folder (e.g., `Documents\Lightroom Plugins\LookMatch.lrplugin`).
2. Open **Adobe Lightroom Classic** > **File > Plug-in Manager...** > **Add**.
3. Select the extracted `LookMatch.lrplugin` folder, verify the green **Installed and running** status, and click **Done**.

---

### macOS Notes

LookMatch's Lua bridge (`Engine.lua` and `Preset.lua`) already includes macOS path resolution (`bin/mac/lookmatch` and `~/Library/Application Support/Adobe/CameraRaw/Settings/LookMatch/`), while official macOS binary builds and signing are scheduled for **Phase 6**. Developers on macOS can run the Python engine natively via CLI (`pip install -e engine`) or package `engine/pyinstaller_entry.py` with PyInstaller into `plugin/LookMatch.lrdevplugin/bin/mac/lookmatch`.

---

## Getting Started

1. Open a catalog in **Adobe Lightroom Classic** and select a well-exposed RAW photo.
2. Save any color-graded JPEG/PNG reference image to your computer.
3. Open **File > Plug-in Extras > LookMatch...**, click **Browse...** to select your reference image, keep the default **80%** strength and **Protect skin tones** enabled, and click **Apply** (*Terapkan*).
4. Inspect the **Develop** panel (`D`) to see the exact sliders LookMatch adjusted, or press `Ctrl+Z` to compare before/after instantly.

*(Optional CLI quick check without Lightroom Classic:)*
```powershell
engine\.venv\Scripts\python.exe -m lookmatch.cli analyze ^
  --ref path\to\reference.jpg ^
  --target path\to\target_preview.jpg ^
  --out result.json
```

---

## How to Use

> **UI Language Note:** The current `v0.5` Lightroom dialog labels are written in Indonesian (e.g., *Terapkan*, *Kekuatan*, *Utama*, *Lanjutan*). Both English meanings and exact UI labels are shown below.

### Step 1: Preparation
- In Lightroom Classic's **Library** (Grid/Filmstrip) or **Develop** module, select **1 or more photos** you want to grade (RAW/DNG recommended).
- If your photo is heavily under- or over-exposed, do a quick base exposure adjustment first because LookMatch uses your current Develop settings as its baseline (**Mode A**).

### Step 2: Opening the Plugin
- Launch LookMatch from either menu:
  - **File > Plug-in Extras > LookMatch...**
  - **Library > Plug-in Extras > LookMatch...**

### Step 3: Choosing Features & Options
In the **Main** (*Utama*) tab:
- **Reference (*Referensi*):** Click **Browse...** to pick a `.jpg`, `.jpeg`, `.png`, or `.webp` reference image.
  - *Catalog Reference (optional):* If **2 or more photos** are selected, check **"Use first selected photo as reference"** (*Pakai foto terpilih pertama sebagai referensi*) to transfer the first photo's look onto the remaining selected photos.
- **Strength (*Kekuatan*, `0–100%`):** Controls how strongly the matched grade blends over your baseline (default: **80%**).
- **Slider Groups (*Tiru Grup Slider*):** Choose which Develop panels LookMatch may adjust:
  - **Tone & Contrast** (*Tone & Kontras*): Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Tone Curve.
  - **White Balance**: Temperature & Tint (or Incremental WB for JPEG/non-RAW).
  - **Color Grading**: Shadows, Midtones, Highlights, Blending, Balance.
  - **HSL & Saturation** (*HSL & Saturasi*): 8-band HSL + Vibrance & Saturation.
  - **Grain/Vignette** *(off by default)*: Post-Crop Vignette & Film Grain.
- **Protect Skin Tones (*Lindungi warna kulit*):** Enabled by default (`Auto > 3%` skin area).
- **Save as Preset (*Simpan juga sebagai Preset*):** Optionally check this and enter a preset name to save a clean `.xmp` Develop Preset in the **LookMatch** preset group.

### Step 4: Running the Process
- Click **Apply** (*Terapkan*).
- If the reference JPEG contains embedded Lightroom `crs:` metadata, LookMatch asks whether you want to apply the embedded settings directly or run pixel analysis.
- Monitor progress in Lightroom's top-left progress bar (`Photo i/N`). You can click the **X** button at any time to cancel a batch cleanly without corrupting your catalog or leaving temporary files behind.

### Step 5: Viewing & Refining Results
- Switch to the **Develop** module (`D`) to fine-tune any individual slider.
- Check the **History** panel (`F7`) to see the single entry `LookMatch: <reference name>`.
- Press **`Ctrl+Z`** once to undo the entire LookMatch grade on the active photo.
- If you saved a preset, find it under **Presets > LookMatch** *(restart Lightroom Classic once if the newly created folder hasn't refreshed yet)*.

---

## Configuration

### Plugin Preferences (Dialog & `LrPrefs`)
LookMatch automatically remembers your last used settings across sessions via Lightroom's `LrPrefs`:
- Reference file path & catalog-reference toggle
- Strength percentage (`0–100`)
- Enabled slider groups (`tone`, `wb`, `color_grading`, `hsl`, `effects`)
- **Advanced (*Lanjutan*) Tab:**
  - **Skin Detection Mode:** `Auto (> 3%)` *(recommended)*, `Always On`, or `Off`
  - **Reference XMP Behavior:** `Ask when embedded settings exist` *(default)* or `Ignore XMP, always analyze pixels`

### Engine Configuration (`options.json` & `config.py`)
When invoking the CLI (`lookmatch analyze --options options.json`), you can pass:

```json
{
  "strength": 0.8,
  "skin_protect": "auto",
  "use_xmp": true,
  "is_raw": true,
  "groups": {
    "tone": true,
    "wb": true,
    "color_grading": true,
    "hsl": true,
    "effects": false
  }
}
```

All algorithmic constants (luminance zone thresholds, near-neutral chroma weights, skin-mask bounds, curve damping, and safety clamps) are centralized in [`engine/lookmatch/config.py`](engine/lookmatch/config.py) and [`engine/lookmatch/params.py`](engine/lookmatch/params.py).

---

## Project Structure

```text
LookMatch---Lightroom-Plugin/
├── assets/
│   └── branding/                  # SVG/PNG logos, icon, monochrome mark & 1280×640 social preview
├── docs/
│   ├── develop-params.md          # Verified Lightroom Classic 15.5 (PV 15.4) parameter reference
│   ├── install-dev.md             # Developer build, reload & debugging guide
│   ├── user-guide.md              # End-user guide (Indonesian, v0.5)
│   └── progress/                  # Phase 0–3 milestone handoff reports
├── engine/
│   ├── lookmatch/
│   │   ├── estimators/            # Modular CV estimators (tone, wb, color_grading, hsl, saturation, skin, effects)
│   │   ├── cache.py               # .npz reference statistics cache for fast batch runs
│   │   ├── cli.py                 # CLI entrypoint (analyze, simulate, export-preset)
│   │   ├── config.py              # Centralized thresholds & algorithm constants
│   │   ├── io.py                  # Image loading, sRGB/CIELAB/HSV/YCrCb conversions
│   │   ├── metrics.py             # Per-zone Sliced Wasserstein Distance (SWD) metrics
│   │   ├── params.py              # Single source of truth for Lightroom SDK parameters & clamping
│   │   ├── pipeline.py            # End-to-end analysis orchestrator
│   │   ├── preset.py              # Validated Camera Raw PV 15.4 .xmp preset generator
│   │   ├── simulate.py            # Preview simulator & side-by-side comparison generator
│   │   └── xmp.py                 # Embedded crs: XMP parser
│   ├── tests/                     # 11 pytest test modules (46 unit & contract tests)
│   ├── build_exe.py               # PyInstaller build script & plugin bin/ sync
│   ├── eval.py                    # Batch SWD benchmark runner (real & synthetic pairs)
│   ├── pyinstaller_entry.py       # PyInstaller entry wrapper
│   └── pyproject.toml             # Python package metadata & dependencies
├── plugin/
│   └── LookMatch.lrdevplugin/
│       ├── Info.lua               # Lightroom Classic plugin manifest (SDK 12.0+, v0.5)
│       ├── LookMatch.lua          # Main workflow, batch loop, progress, undo & cleanup
│       ├── Dialog.lua             # Tabbed LrView UI (Main & Advanced tabs)
│       ├── Engine.lua             # CLI bridge, Windows/POSIX quoting & defensive group filter
│       ├── Preset.lua             # Preset folder resolution & unique .xmp export
│       ├── JSON.lua               # Pure Lua 5.1 JSON encoder/decoder
│       ├── Logger.lua             # LrLogger file logging helper
│       ├── DumpSettings.lua       # Dev utility: dump photo:getDevelopSettings()
│       ├── TestWrite.lua          # Dev utility: verify slider write + History
│       └── TestExport.lua         # Dev utility: verify 768px preview export
├── tools/
│   └── lightroom-sdk-types/       # LuaLS type stubs for 59 Adobe Lightroom Classic SDK modules
├── .github/                       # Issue templates & Pull Request template
├── .luarc.json                    # LuaLS configuration (Lua 5.1 + SDK stubs)
├── PRD.md                         # Product Requirements Document & algorithm specification
├── README.md                      # Main documentation (English)
├── README.id.md                   # Documentation in Bahasa Indonesia
├── CHANGELOG.md                   # Version history
├── CONTRIBUTING.md                # Contributor guide
├── CODE_OF_CONDUCT.md             # Community code of conduct
├── SECURITY.md                    # Security & privacy policy
└── LICENSE                        # MIT License
```

---

## Troubleshooting

| Issue | Cause & Solution |
|---|---|
| **"Engine executable not found"** | Ensure `plugin\LookMatch.lrdevplugin\bin\win\lookmatch.exe` exists (run `build_exe.py` if building from source) and wasn't quarantined by Windows Defender / antivirus. No photos are modified when this error occurs. |
| **Saved `.xmp` preset doesn't appear immediately** | Lightroom Classic caches preset folders at startup. Restart Lightroom Classic to reload `CameraRaw\Settings\LookMatch\`, or import the `.xmp` file manually from the path shown in the summary dialog. |
| **No sliders changed after an error** | Intentional safety guarantee: if analysis fails, LookMatch aborts without touching your photo. Inspect the log file at `%LOCALAPPDATA%\Adobe\Lightroom\Logs\LrClassicLogs\LookMatch.log`. |
| **Grade feels too strong or too subtle** | Press `Ctrl+Z`, reopen **LookMatch...**, and adjust the **Strength** slider or uncheck individual slider groups. |
| **Portrait skin tones still shifted** | Ensure **Protect skin tones** is checked. For wide-angle portraits where faces occupy `< 3%` of the frame, switch Skin Detection Mode to **Always On** in the **Advanced** tab. |
| **Photo locked by Lightroom AI process** | Wait for background AI Denoise / Enhance operations in Lightroom Classic to finish, then re-run LookMatch. |

To tail plugin logs in real time on Windows PowerShell:
```powershell
Get-Content "$env:LOCALAPPDATA\Adobe\Lightroom\Logs\LrClassicLogs\LookMatch.log" -Wait -Tail 40
```

---

## Frequently Asked Questions (FAQ)

**Does LookMatch upload my photos or require an internet connection?**
No. Image analysis, slider estimation, and preset export all run 100% locally on your computer. Temporary preview files are stored in a unique per-session temp directory and deleted automatically when the session finishes or is canceled.

**Does it work with Adobe Lightroom (Cloud / Desktop) or Lightroom Mobile?**
No. Adobe only provides the Lua Develop Plugin SDK in **Adobe Lightroom Classic**. However, `.xmp` presets exported by LookMatch can be imported into Lightroom Cloud/Mobile through Adobe's standard preset sync.

**Why output Lightroom sliders instead of a `.cube` LUT?**
Sliders stay completely transparent and editable inside Lightroom's Develop panels. You can see *how* the look was built, tweak individual sliders, protect skin tones natively, and undo in one step.

**Does LookMatch work on JPEG targets, or only RAW?**
It works on RAW, DNG, JPEG, TIFF, and HEIC files. For non-RAW files, LookMatch automatically switches White Balance estimation to `IncrementalTemperature` and `IncrementalTint`. RAW/DNG files still give the cleanest tonal and color headroom.

**Is LookMatch an official Adobe product?**
No. LookMatch is an independent, community-driven open-source project built on top of the public Adobe Lightroom Classic SDK.

---

## Roadmap

- [x] **Phase 0 (Research & SDK Setup):** Verified Lightroom Classic SDK 12.0+ / 15.5 (PV 15.4) parameter names, slider read/write, and 768 px preview export.
- [x] **Phase 1 (Python Engine Prototype):** Implemented 9-stage CIELAB computer-vision pipeline, CLI (`analyze`, `simulate`), and SWD evaluation harness.
- [x] **Phase 2 (MVP Plugin, `v0.1`):** End-to-end Lua to PyInstaller engine bridge, dialog UI, strength blending, single-step undo, and XMP metadata detection.
- [x] **Phase 3 (Core Photographer Features, `v0.5`, Current):** Selective slider groups, automatic YCrCb skin protection (`> 3%`), Vignette/Grain estimation, cancelable batch processing with reference caching, catalog reference mode, and validated `.xmp` Develop Preset export.
- [ ] **Phase 4 (Optimization, `v1.0`):** Differentiable simulator refinement, closed-loop Lightroom render correction, Presence (`Clarity2012`/`Texture`/`Dehaze`) & RGB channel curve support, leaner engine bundle size (`<= 80 MB`), and English UI localization.
- [ ] **Phase 5 (Learned Models, `v2.0`):** Explore Deep Preset / ONNX CPU inference for complex stylistic looks while keeping offline execution.
- [ ] **Phase 6 (Distribution):** Signed Windows & macOS builds, packaged `.lrplugin` releases, and automated CI release workflows.

---

## Contributing Guidelines

Contributions from both developers and photographers are welcome, whether improving color-estimation math, adding macOS build support, localizing the Lua dialog, reporting edge cases, or submitting test pairs.

Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) and our [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) before opening a Pull Request.

Quick dev setup & test verification:
```powershell
engine\.venv\Scripts\pytest.exe engine\tests -v
```

---

## License

This project is licensed under the **MIT License**. See the [`LICENSE`](LICENSE) file for details.

Third-party type stubs in `tools/lightroom-sdk-types/` retain their original license (see [`tools/lightroom-sdk-types/LICENSE`](tools/lightroom-sdk-types/LICENSE)).

---

## Credits and Acknowledgements

- **Adobe Lightroom Classic SDK** for providing the Lua extensibility framework (`LrPhoto`, `LrExportSession`, `LrView`).
- **[`lightroom-sdk-types`](tools/lightroom-sdk-types/README.md)** for LuaLS type definitions covering 59 Lightroom Classic SDK modules.
- **NumPy**, **Pillow**, **PyInstaller**, and **pytest** for powering the offline engine and test suite.
- **Color Transfer & Grading Research** that inspired the pipeline design, including Reinhard et al. (*Color Transfer between Images*, IEEE CG&A 2001) and Ho & Zhou (*Deep Preset*, WACV 2022).

---

## Author / Developer

**Daffa Alwafi** ([@i7i7s](https://github.com/i7i7s))

- Repository: [github.com/i7i7s/LookMatch---Lightroom-Plugin](https://github.com/i7i7s/LookMatch---Lightroom-Plugin)
- Issues & Feature Requests: [GitHub Issues](https://github.com/i7i7s/LookMatch---Lightroom-Plugin/issues)
