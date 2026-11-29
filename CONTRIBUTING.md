# Contributing to LookMatch

Thank you for your interest in contributing to **LookMatch**! Whether you are a photographer reporting a color-grading edge case or a developer improving the CIELAB engine or Lightroom Classic Lua plugin, your help is welcome.

---

## Ways to Contribute

- **Report bugs** or unexpected slider behavior using the [Bug Report](.github/ISSUE_TEMPLATE/bug_report.yml) template.
- **Suggest features** or Lightroom workflow improvements using the [Feature Request](.github/ISSUE_TEMPLATE/feature_request.yml) template.
- **Improve color-estimation math** in `engine/lookmatch/estimators/`.
- **Improve the Lightroom Classic plugin** in `plugin/LookMatch.lrdevplugin/` (UI localization, macOS support, UX polish).
- **Improve documentation** or add evaluation test cases in `engine/tests/`.

---

## Development Setup

### Prerequisites

- **Python 3.11+**
- **Adobe Lightroom Classic 12.0+** (for testing the Lua plugin end-to-end)
- **VS Code / LuaLS** *(optional, recommended)*: `.luarc.json` is pre-configured for Lua 5.1 and [`tools/lightroom-sdk-types`](tools/lightroom-sdk-types/).

### 1. Clone & Set Up the Python Engine

```powershell
git clone https://github.com/i7i7s/LookMatch---Lightroom-Plugin.git
cd LookMatch---Lightroom-Plugin

python -m venv engine\.venv
engine\.venv\Scripts\pip install -e "engine[dev,build]"
```

### 2. Run the Test Suite

```powershell
engine\.venv\Scripts\pytest.exe engine\tests -v
```

All existing unit and contract tests must pass before opening a Pull Request.

### 3. Build the Standalone Engine Binary (Windows)

```powershell
engine\.venv\Scripts\python.exe engine\build_exe.py
```

This builds `lookmatch.exe` via PyInstaller and syncs it to `plugin\LookMatch.lrdevplugin\bin\win\`.

### 4. Load & Reload the Plugin in Lightroom Classic

1. Open **File > Plug-in Manager...** (`Ctrl + Alt + Shift + ,`).
2. Click **Add** and select `plugin\LookMatch.lrdevplugin`.
3. After editing any `.lua` file, click **Reload Plug-in** under **Plug-in Author Tools** without restarting Lightroom.

---

## Coding Standards & Guidelines

### Python Engine (`engine/lookmatch/`)
- Keep algorithmic thresholds and magic numbers centralized in `engine/lookmatch/config.py`.
- Keep Lightroom SDK parameter definitions and safety clamps in `engine/lookmatch/params.py` (single source of truth).
- Maintain 100% offline execution. Do not add telemetry or network calls.
- Write `pytest` unit tests for new estimators, bug fixes, or CLI changes.

### Lightroom Classic Lua Plugin (`plugin/LookMatch.lrdevplugin/`)
- Target **Lua 5.1** compatibility (Lightroom Classic's embedded Lua runtime).
- Keep all Develop edits inside a single `catalog:withWriteAccessDo` call so `Ctrl+Z` undoes everything in one step.
- Never modify user photos if the engine fails or exits non-zero.
- Clean up all temporary session directories after completion, cancellation, or error.
- Avoid duplicating parameter lists in Lua; rely on `result.meta.group_keys` returned by the engine.

### Repository Hygiene
- Do not commit large test images, RAW files, PyInstaller binaries (`bin/`), or personal file paths.
- Keep commits focused and descriptive.

---

## Pull Request Process

1. Fork the repository and create a feature branch from `main` (e.g., `feat/english-ui-localization` or `fix/skin-mask-threshold`).
2. Make your changes and run `pytest engine/tests -v`.
3. If you modified Lua code, verify it in Adobe Lightroom Classic and note the Lightroom version in your PR description.
4. Open a Pull Request using the PR template and clearly explain the motivation and testing performed.

---

## Code of Conduct

All contributors are expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md).
