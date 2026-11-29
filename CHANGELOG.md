# Changelog

All notable changes to **LookMatch** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.5.0] - 2026-11-29

### Added
- **Idol Look Studio (`v1.5`, Phase 5B):** 10 curated adaptive presets tailored for Korean fansite (*homma*), K-pop / JKT48 stage, concert, pastel portrait, daylight, flash, and candid matte photography (`seoul_stage_clean`, `theater_soft_glow`, `neon_stage_pop`, `homma_porcelain`, `peach_blossom_airy`, `lavender_milk`, `airport_clean`, `golden_festival`, `twoshot_flash_clean`, `backstage_mixed_matte`).
- **Target Scene Auto-Adaptation (`scene_adapt.py`):** Automatically detects low-light exposure, spotlight highlight clipping, and stage LED casts (`blue_purple_led`, `magenta_red_led`, `green_fluorescent`, `warm_tungsten`) to protect technical image quality without flattening each preset's distinct mood.
- **4 Quick Effect Modifiers:** Composable *Dreamy Glow*, *Porcelain Skin*, *LED Rescue*, and *Matte Fade* modifiers working across both Idol Preset Mode and Reference Photo Mode.
- **Verified `v2+` Develop Parameters:** Activated `Clarity2012`, `Texture`, `Dehaze`, RGB per-channel tone curves (`ToneCurvePV2012Red/Green/Blue`), Camera Calibration (`ShadowTint`, `Red/Green/Blue Hue & Saturation`), and extended Grain/Vignette sliders across engine, simulator, and `.xmp` preset export.
- **Asymmetric Idol Skin Guard:** Keeps Orange/Red Hue tightly clamped (`±15`) while allowing brighter *porcelain* skin (`LuminanceAdjustmentOrange` up to `+30`, negative `SaturationAdjustmentOrange` down to `-20`).
- **Plug-in Manager Panel (`PluginInfoProvider.lua`, Phase 6):** Displays plugin version, OS/architecture, binary path, **Tes Engine** health-check button (`lookmatch version`), **Buka Folder Log** shortcut, and documentation links directly inside Lightroom Classic's Plug-in Manager.
- **Production `.lrplugin` Packaging & Cross-Platform CI (Phase 6):**
  - `tools/package_release.py` strips dev menus/scripts (`DumpSettings.lua`, `TestWrite.lua`, `TestExport.lua`), generates production `LookMatch.lrplugin`, creates platform release archives (`LookMatch-v1.5.0-win.zip`, `-mac.zip`, `-mac-arm64.zip`, `-mac-x86_64.zip`), preserves POSIX `+x` permissions for macOS, and outputs SHA-256 checksums.
  - Cross-platform `engine/build_exe.py` supporting Windows x64 and macOS `arm64`/`x86_64`/`universal2`.
  - Automated `chmod +x` and architecture-aware macOS binary resolution (`bin/mac/arm64/`, `bin/mac/x86_64/`, `bin/mac/lookmatch`) with Gatekeeper hints in `Engine.lua`.
  - GitHub Actions workflows (`.github/workflows/ci.yml` and `.github/workflows/release.yml`) for Windows & macOS testing, builds, optional signing hooks, and tag-based GitHub Releases.
  - Complete [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) covering all runtime, vendored skill, type stub, and excluded research licenses.

### Changed
- Upgraded plugin dialog (`Dialog.lua`) to a native 3-tab `f:tab_view` (**Preset Idol**, **Foto Referensi**, **Lanjutan**) with `<` / `>` preset cycling buttons and **Auto-Preview**, fixing Windows overlapping-view visibility quirks and single-`&` mnemonic truncation.
- Added `lookmatch version [--json] [--out]` and `--version` CLI commands for health diagnostics.
- Updated `README.md`, `README.id.md`, and `docs/user-guide.md` for `v1.5.0` public distribution with 3-step installation, before/after visual demo, Windows Defender & macOS Gatekeeper guidance, and updated FAQ.

---

## [1.0.0] - 2026-11-29

### Added
- **Pure-NumPy Differentiable Simulator (`diff_sim.py`):** Exact reverse-mode analytical gradients across 50 continuous Lightroom sliders (verified via finite-difference gradcheck `max_rel_err = 8.88e-7`).
- **SWD Gradient Optimizer (`optimizer.py`):** Refines v1 heuristic estimates by minimizing per-zone + global CIELAB Sliced Wasserstein Distance with L2 regularization, monotonic PCHIP curve projection, and relative skin-hue cone protection (`~0.59 s` average).
- **Closed-Loop Lightroom Refinement (`FR-15`, `lookmatch refine`):** Re-exports Lightroom's actual rendered preview after initial apply and applies bounded residual corrections (up to 2 iterations) with early stopping and overshoot-revert protection.
- **In-Dialog Before/After Simulation Preview (`US-09`):** `analyze --compare-out` renders a `Reference | Before | After` strip displayed with alternating paths (`sim_preview_0/1.jpg`) to prevent Lightroom bitmap cache memory leaks.
- **Changed Slider Report & Clipboard Copy (`FR-16`, `Report.lua`):** Displays grouped baseline-to-new slider changes, confidence, warnings, skin protection status, and closed-loop SWD delta with one-click UTF-8 clipboard copy.

### Changed
- **69% Bundle Size Reduction (`NFR-06`):** Removed all runtime `OpenCV`, `SciPy`, and `scikit-image` dependencies in favor of pure NumPy + Pillow, shrinking the PyInstaller `onedir` bundle from `207.9 MB` down to **`64.3 MB`** (well under the `80 MB` target) and cutting warm startup latency from `~2.5 s` to `0.44 s`.

---

## [0.5.0] - 2026-11-28

### Added
- **Selective Slider Groups (`FR-10`):** Toggle 5 independent Develop groups (`Tone & Contrast`, `White Balance`, `Color Grading`, `HSL & Saturation`, `Grain/Vignette`) with single-source-of-truth filtering in `engine/lookmatch/params.py` and defensive filtering in `Engine.lua`.
- **Automatic Skin-Tone Protection (`FR-11`):** YCrCb skin detection with `auto` (> 3% skin area), `on`, and `off` modes; excludes skin pixels from WB & Color Grading estimation and bounds Orange/Red HSL shifts to `±15`.
- **Effects Estimator (`estimators/effects.py`):** Estimates `PostCropVignetteAmount` (quadrant-damped corner-to-center luminance ratio) and `GrainAmount` (Immerkaer 3×3 Laplacian MAD on flat regions).
- **Validated `.xmp` Develop Preset Export (`FR-14`):** Added `lookmatch export-preset` CLI subcommand and `Preset.lua` to export clean Camera Raw PV `15.4` `.xmp` presets into the `LookMatch` preset folder without crop, camera profile, or lens corrections.
- **Catalog Photo Reference (`US-10`):** Option to use the first selected Lightroom photo as the reference for the remaining selected photos.
- **Mature Batch Processing:** Per-photo progress reporting, safe cancellation at 4 checkpoints per photo, isolated per-photo error handling, `.npz` reference caching, and structured batch summary dialogs.
- **Tabbed Dialog UI (`Dialog.lua`):** Compact `Main` and `Advanced` tabs via `LrView:tab_view` with persistent `LrPrefs` and live button validation.
- **Unit & Contract Tests:** Expanded test suite to 46 passing tests across 11 modules.

---

## [0.1.0] - 2026-11-28

### Added
- **Phase 0 (SDK Research & Verification):** Verified Lightroom Classic 12.0+ / 15.5 (PV 15.4) develop parameter keys, slider write/History behavior, and 768 px sRGB preview export utilities (`DumpSettings.lua`, `TestWrite.lua`, `TestExport.lua`).
- **Phase 1 (Python Engine Prototype):** Implemented core CIELAB pipeline (`tone`, `white_balance`, `color_grading`, `saturation`, `hsl`), embedded `crs:` XMP parser, preview simulator (`lookmatch simulate`), and Sliced Wasserstein Distance evaluation harness (`eval.py`).
- **Phase 2 (MVP Plugin):** Connected Lua plugin (`LookMatch.lua`, `Engine.lua`, `JSON.lua`, `Logger.lua`) to PyInstaller-bundled `lookmatch.exe` with strength blending (`0–100%`), single-step `Ctrl+Z` undo, XMP confirmation prompt, and automatic temp-folder cleanup.
