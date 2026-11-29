# LookMatch Engine (Python)

Offline computer-vision engine that estimates native **Adobe Lightroom Classic** Develop sliders and validated `.xmp` Develop Presets from a reference photo.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\pip install -e ".[dev,build]"
```

## CLI Usage

```powershell
# Analyze a reference image against a target preview
lookmatch analyze --ref ref.jpg --target target.jpg --out result.json

# Render a side-by-side comparison strip (ref | target | simulated result)
lookmatch simulate --ref ref.jpg --target target.jpg --settings result.json --compare --out compare.jpg

# Export validated Camera Raw PV 15.4 Develop Preset (.xmp)
lookmatch export-preset --settings result.json --name "Warm Cinema" --group "LookMatch" --out "Warm Cinema.xmp"
```

## Testing & Building

```powershell
# Run unit and contract tests
.venv\Scripts\pytest.exe tests -v

# Build standalone Windows binary and sync into plugin/LookMatch.lrdevplugin/bin/win/
.venv\Scripts\python.exe build_exe.py
```

For full documentation, architecture, and Lightroom Classic installation steps, see the root [`README.md`](../README.md).
