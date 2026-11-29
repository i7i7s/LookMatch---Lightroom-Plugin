# Changelog

All notable changes to **LookMatch** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- Professional open-source repository documentation (`README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `LICENSE`).
- Brand visual identity assets in `assets/branding/` (primary SVG logos for light/dark themes, icon mark, monochrome mark, and 1280×640 GitHub Social Preview).
- GitHub Issue Templates (Bug Report, Feature Request) and Pull Request Template.

### Changed
- Updated `engine/README.md` with accurate CLI and development instructions.
- Sanitized hardcoded local paths and updated version references in `docs/install-dev.md`.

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
