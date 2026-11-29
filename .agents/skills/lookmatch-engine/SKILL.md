---
name: lookmatch-engine
description: Project skill for LookMatch, a Lightroom Classic plugin that estimates develop sliders from an internet reference JPEG. Use when working on the Python engine (color analysis, slider estimation, optimization, PyInstaller build), the Lua-to-engine contract, develop-parameter mapping, or the evaluation test set in this repo.
---

# LookMatch Engine

The source of truth for scope and requirements is `PRD.md` at the repo root. Read §8–§10 before changing the engine or the contract.

## Related skills
- `adobe-plugin-development` (in this repo): Lightroom Classic SDK, Lua 5.1, `LrExportSession`, `LrTasks.execute`, develop parameter catalog (`lrc-sdk.md` §7). Load it for any Lua work.
- `raw-photo-lightroom-preset` (in this repo): closed-loop editing discipline and `scripts/generate_xmp_preset.py`, which validates Camera Raw keys and ranges. Reuse its key table when writing `.xmp` presets. Its MCP route does not apply here.
- `color-expert` (global): color science (CIELAB/OKLab, ΔE, chroma, hue angles).

## Hard rules
1. Lua does no pixel work. Lightroom exports a preview, the engine analyzes it, and Lua only applies JSON.
2. The engine never touches the user's originals or the catalog. It reads two images and writes one JSON file.
3. Never copy a reference's mean color. Estimate transferable grading traits only (PRD §9.1): tone-curve shape, tint of near-neutral pixels per luminance zone, per-band HSL shifts that exist in **both** images, and global chroma ratio.
4. Every output value is clamped to the safe range below and scaled by `strength`.
5. Unknown or unverified parameter names are dropped with a warning. Never invent keys.

## Engine CLI contract (v1)
```
lookmatch analyze --ref REF --target PREVIEW --baseline baseline.json --options options.json --out result.json
```
`result.json` = `{ "version": 1, "source": "pixel"|"xmp", "confidence": 0..1, "settings": {...}, "warnings": [...] }`.
Exit code 0 = success, 2 = bad input, 3 = analysis failed. On non-zero exit, Lua must not modify the photo.

## Develop parameters: safe output ranges
| Key | SDK range | LookMatch clamp |
|---|---|---|
| `Exposure2012` | -5..5 | ±2 |
| `Contrast2012`, `Highlights2012`, `Shadows2012`, `Whites2012`, `Blacks2012` | -100..100 | ±60 |
| `Temperature` (RAW, Kelvin) / `Tint` | 2000..50000 / -150..150 | ±1500 K from baseline (compute in mireds) / ±30 |
| `Vibrance`, `Saturation` | -100..100 | ±50 |
| `HueAdjustment*`, `SaturationAdjustment*`, `LuminanceAdjustment*` | -100..100 | ±60 (Orange/Red ±15 when skin protection is on) |
| `ColorGradeMidtoneHue` / `ColorGradeGlobalHue` | 0..359 | – |
| `SplitToningShadowHue` / `SplitToningHighlightHue` | 0..359 | – |
| `SplitToningShadowSaturation` / `SplitToningHighlightSaturation` | 0..100 | ≤40 |
| `ColorGradeMidtoneSat` / `ColorGradeGlobalSat` | 0..100 | ≤40 |
| `ColorGrade{Shadow,Midtone,Highlight,Global}Lum` | -100..100 | ±30 |
| `ColorGradeBlending` / `SplitToningBalance` | 0..100 / -100..100 | – |
| `ToneCurvePV2012` | flat list `[x1,y1,x2,y2,...]`, 0..255 | monotonic, 5–7 points (also set `ToneCurveName2012 = "Custom"`) |
| `PostCropVignetteAmount` / `GrainAmount` | -100..100 / 0..100 | ±40 / ≤40 |

Verified against `photo:getDevelopSettings()` in Phase 0 on **Lightroom Classic 15.5 (Windows, ProcessVersion `"15.4"`)** — see `docs/develop-params.md` for full table:
- **Color Grading key split (critical):** Shadows/Highlights hue & sat and balance MUST use `SplitToningShadowHue`, `SplitToningShadowSaturation`, `SplitToningHighlightHue`, `SplitToningHighlightSaturation`, and `SplitToningBalance`. `ColorGradeShadowHue` / `ColorGradeShadowSat` are ignored by LrC! Luminance, Midtones, Global, and Blending use `ColorGradeShadowLum`, `ColorGradeHighlightLum`, `ColorGradeMidtone{Hue,Sat,Lum}`, `ColorGradeGlobal{Hue,Sat,Lum}`, and `ColorGradeBlending`.
- **No typos in LrC 15.5 `getDevelopSettings()`:** Official keys returned are `HueAdjustmentMagenta`, `LuminanceAdjustmentAqua`, and `ParametricLights` (all spelled cleanly). Still centralize all parameter names in a single mapping table in the engine.
- **Tone Curve:** `ToneCurvePV2012` is a flat 0..255 array (default `[0, 0, 255, 255]`, `ToneCurveName2012 = "Linear"`). Always pair custom curves with `ToneCurveName2012 = "Custom"` and `EnableToneCurve = true`. Never modify `Look.Parameters.ToneCurvePV2012`.
- **White Balance (RAW vs non-RAW):** RAW (`fileFormat == "RAW"`) uses `WhiteBalance` (`"As Shot"` / `"Custom"`), `Temperature` (Kelvin), and `Tint` (`-150..150`). Non-RAW JPEG dump was deferred (no JPEG in user's catalog during Phase 0); keep a separate non-RAW guard (`IncrementalTemperature` / `IncrementalTint`, `-100..100`) and verify when a JPEG target is tested in Phase 2.

## Analysis conventions
- Work at 512 px long edge in CIELAB (D65). Drop clipped pixels (L < 1 or L > 99).
- Zones: Shadows L < 30, Midtones 30–70, Highlights L > 70.
- "Near-neutral" = chroma < 12. Use these pixels for WB and Color Grading tint estimation.
- HSL bands follow Lightroom's 8 bands. Skip a band if it has < 2% of the pixels in either image.
- Use trimmed means and medians, never plain means.
- `confidence` drops when valid pixels are few, the reference is dominated by one hue, or the reference is under 300 px.

## Testing
- `tests/fixtures/` holds reference/target pairs plus expected value **ranges** (not exact values).
- Unit-test each estimator on synthetic images with known transforms (e.g., apply a +0.5 EV, teal-shadow grade, then assert recovery within tolerance).
- Report metric: per-zone Sliced Wasserstein distance in Lab, result versus untouched baseline (target ≥ 50% reduction).
