"""Single source of truth for verified Lightroom Classic develop parameters.

Every parameter name, type, SDK range, and LookMatch safe clamp range is
verified against `docs/develop-params.md` (Lightroom Classic 15.5, PV 15.4).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from lookmatch import config


@dataclass(frozen=True)
class ParamSpec:
    """Specification for one verified Lightroom Classic develop parameter."""

    name: str
    group: str
    kind: str  # "float", "int", "bool", "str", "hue", "curve"
    default: Any
    sdk_min: float | None = None
    sdk_max: float | None = None
    safe_min: float | None = None
    safe_max: float | None = None
    safe_delta_from_baseline: float | None = None
    skin_safe_limit: float | None = None
    idol_skin_safe_min: float | None = None
    idol_skin_safe_max: float | None = None
    precision: int = 0
    choices: tuple[str, ...] | None = None


def _build_param_table() -> dict[str, ParamSpec]:
    specs: list[ParamSpec] = [
        # --- Basic: White Balance ---
        ParamSpec(
            name="WhiteBalance",
            group="wb",
            kind="str",
            default="As Shot",
            choices=("As Shot", "Auto", "Daylight", "Cloudy", "Shade", "Tungsten", "Fluorescent", "Flash", "Custom"),
        ),
        ParamSpec(
            name="Temperature",
            group="wb",
            kind="int",
            default=int(config.WB_DEFAULT_BASELINE_TEMP),
            sdk_min=2000,
            sdk_max=50000,
            safe_delta_from_baseline=1500,
        ),
        ParamSpec(
            name="Tint",
            group="wb",
            kind="int",
            default=int(config.WB_DEFAULT_BASELINE_TINT),
            sdk_min=-150,
            sdk_max=150,
            safe_delta_from_baseline=30,
        ),
        ParamSpec(
            name="IncrementalTemperature",
            group="wb",
            kind="int",
            default=0,
            sdk_min=-100,
            sdk_max=100,
            safe_min=-40,
            safe_max=40,
        ),
        ParamSpec(
            name="IncrementalTint",
            group="wb",
            kind="int",
            default=0,
            sdk_min=-100,
            sdk_max=100,
            safe_min=-30,
            safe_max=30,
        ),
        # --- Basic: Tone ---
        ParamSpec(
            name="Exposure2012",
            group="tone",
            kind="float",
            default=0.0,
            sdk_min=-5.0,
            sdk_max=5.0,
            safe_min=-2.0,
            safe_max=2.0,
            precision=2,
        ),
        ParamSpec("Contrast2012", "tone", "int", 0, -100, 100, -60, 60),
        ParamSpec("Highlights2012", "tone", "int", 0, -100, 100, -60, 60),
        ParamSpec("Shadows2012", "tone", "int", 0, -100, 100, -60, 60),
        ParamSpec("Whites2012", "tone", "int", 0, -100, 100, -60, 60),
        ParamSpec("Blacks2012", "tone", "int", 0, -100, 100, -60, 60),
        # --- Presence: Global Saturation / Vibrance & v2+ Presence ---
        ParamSpec("Texture", "presence", "int", 0, -100, 100, -35, 35),
        ParamSpec("Clarity2012", "presence", "int", 0, -100, 100, -45, 45),
        ParamSpec("Dehaze", "presence", "int", 0, -100, 100, -30, 30),
        ParamSpec("Vibrance", "saturation", "int", 0, -100, 100, -50, 50),
        ParamSpec("Saturation", "saturation", "int", 0, -100, 100, -50, 50),
        # --- Tone Curve (PV2012) ---
        ParamSpec("EnableToneCurve", "tone", "bool", True),
        ParamSpec(
            name="ToneCurveName2012",
            group="tone",
            kind="str",
            default="Linear",
            choices=("Linear", "Medium Contrast", "Strong Contrast", "Custom"),
        ),
        ParamSpec("ToneCurvePV2012", "tone", "curve", list(config.TONE_DEFAULT_CURVE), 0, 255, 0, 255),
        ParamSpec("ToneCurvePV2012Red", "tone", "curve", list(config.TONE_DEFAULT_CURVE), 0, 255, 0, 255),
        ParamSpec("ToneCurvePV2012Green", "tone", "curve", list(config.TONE_DEFAULT_CURVE), 0, 255, 0, 255),
        ParamSpec("ToneCurvePV2012Blue", "tone", "curve", list(config.TONE_DEFAULT_CURVE), 0, 255, 0, 255),
        ParamSpec("ParametricShadows", "tone", "int", 0, -100, 100, -60, 60),
        ParamSpec("ParametricDarks", "tone", "int", 0, -100, 100, -60, 60),
        ParamSpec("ParametricLights", "tone", "int", 0, -100, 100, -60, 60),
        ParamSpec("ParametricHighlights", "tone", "int", 0, -100, 100, -60, 60),
        ParamSpec("ParametricShadowSplit", "tone", "int", 25, 10, 70, 10, 70),
        ParamSpec("ParametricMidtoneSplit", "tone", "int", 50, 20, 80, 20, 80),
        ParamSpec("ParametricHighlightSplit", "tone", "int", 75, 30, 90, 30, 90),
        # --- HSL / Color Mixer ---
        ParamSpec("EnableColorAdjustments", "hsl", "bool", True),
        # --- Color Grading (Verified SplitToning* + ColorGrade* split from Phase 0) ---
        ParamSpec("EnableSplitToning", "color_grading", "bool", True),
        ParamSpec("SplitToningShadowHue", "color_grading", "hue", 0, 0, 359, 0, 359),
        ParamSpec("SplitToningShadowSaturation", "color_grading", "int", 0, 0, 100, 0, 40),
        ParamSpec("ColorGradeShadowLum", "color_grading", "int", 0, -100, 100, -30, 30),
        ParamSpec("ColorGradeMidtoneHue", "color_grading", "hue", 0, 0, 359, 0, 359),
        ParamSpec("ColorGradeMidtoneSat", "color_grading", "int", 0, 0, 100, 0, 40),
        ParamSpec("ColorGradeMidtoneLum", "color_grading", "int", 0, -100, 100, -30, 30),
        ParamSpec("SplitToningHighlightHue", "color_grading", "hue", 0, 0, 359, 0, 359),
        ParamSpec("SplitToningHighlightSaturation", "color_grading", "int", 0, 0, 100, 0, 40),
        ParamSpec("ColorGradeHighlightLum", "color_grading", "int", 0, -100, 100, -30, 30),
        ParamSpec("ColorGradeGlobalHue", "color_grading", "hue", 0, 0, 359, 0, 359),
        ParamSpec("ColorGradeGlobalSat", "color_grading", "int", 0, 0, 100, 0, 40),
        ParamSpec("ColorGradeGlobalLum", "color_grading", "int", 0, -100, 100, -30, 30),
        ParamSpec("ColorGradeBlending", "color_grading", "int", 50, 0, 100, 0, 100),
        ParamSpec("SplitToningBalance", "color_grading", "int", 0, -100, 100, -100, 100),
        # --- Effects (P1) ---
        ParamSpec("EnableEffects", "effects", "bool", True),
        ParamSpec("PostCropVignetteAmount", "effects", "int", 0, -100, 100, -40, 40),
        ParamSpec("PostCropVignetteMidpoint", "effects", "int", 50, 0, 100, 0, 100),
        ParamSpec("PostCropVignetteFeather", "effects", "int", 50, 0, 100, 0, 100),
        ParamSpec("PostCropVignetteRoundness", "effects", "int", 0, -100, 100, -100, 100),
        ParamSpec("PostCropVignetteStyle", "effects", "int", 1, 1, 3, 1, 3),
        ParamSpec("PostCropVignetteHighlightContrast", "effects", "int", 0, 0, 100, 0, 100),
        ParamSpec("GrainAmount", "effects", "int", 0, 0, 100, 0, 40),
        ParamSpec("GrainSize", "effects", "int", 25, 0, 100, 0, 100),
        ParamSpec("GrainFrequency", "effects", "int", 50, 0, 100, 0, 100),
        # --- Calibration (v2+, verified docs/develop-params.md §2G) ---
        ParamSpec("EnableCalibration", "calibration", "bool", True),
        ParamSpec("ShadowTint", "calibration", "int", 0, -100, 100, -25, 25),
        ParamSpec("RedHue", "calibration", "int", 0, -100, 100, -35, 35),
        ParamSpec("RedSaturation", "calibration", "int", 0, -100, 100, -45, 45),
        ParamSpec("GreenHue", "calibration", "int", 0, -100, 100, -35, 35),
        ParamSpec("GreenSaturation", "calibration", "int", 0, -100, 100, -45, 45),
        ParamSpec("BlueHue", "calibration", "int", 0, -100, 100, -35, 35),
        ParamSpec("BlueSaturation", "calibration", "int", 0, -100, 100, -45, 45),
        # --- XMP metadata control flag ---
        ParamSpec("AlreadyApplied", "xmp_meta", "bool", False),
    ]

    for band in config.HSL_BAND_NAMES:
        skin_limit = 15.0 if band in ("Red", "Orange") else None
        for prefix in ("HueAdjustment", "SaturationAdjustment", "LuminanceAdjustment"):
            idol_min: float | None = None
            idol_max: float | None = None
            if band in ("Red", "Orange"):
                if band == "Orange" and prefix == "SaturationAdjustment":
                    idol_min = config.IDOL_SKIN_ORANGE_SAT_MIN
                    idol_max = config.IDOL_SKIN_ORANGE_SAT_MAX
                elif band == "Orange" and prefix == "LuminanceAdjustment":
                    idol_min = config.IDOL_SKIN_ORANGE_LUM_MIN
                    idol_max = config.IDOL_SKIN_ORANGE_LUM_MAX
                else:
                    idol_min = -config.IDOL_SKIN_HUE_LIMIT
                    idol_max = config.IDOL_SKIN_HUE_LIMIT
            specs.append(
                ParamSpec(
                    name=f"{prefix}{band}",
                    group="hsl",
                    kind="int",
                    default=0,
                    sdk_min=-100,
                    sdk_max=100,
                    safe_min=-60,
                    safe_max=60,
                    skin_safe_limit=skin_limit,
                    idol_skin_safe_min=idol_min,
                    idol_skin_safe_max=idol_max,
                )
            )

    return {spec.name: spec for spec in specs}


PARAM_SPECS: dict[str, ParamSpec] = _build_param_table()

# Aliases sometimes found in Camera Raw XMP files -> verified LrC 15.5 SDK keys
XMP_KEY_ALIASES: dict[str, str] = {
    "ColorGradeShadowHue": "SplitToningShadowHue",
    "ColorGradeShadowSat": "SplitToningShadowSaturation",
    "ColorGradeHighlightHue": "SplitToningHighlightHue",
    "ColorGradeHighlightSat": "SplitToningHighlightSaturation",
    "ColorGradeBalance": "SplitToningBalance",
}

# Hue/Sat pairs whose strength scaling should interpolate in polar vector space
COLOR_GRADE_WHEEL_PAIRS: tuple[tuple[str, str], ...] = (
    ("SplitToningShadowHue", "SplitToningShadowSaturation"),
    ("ColorGradeMidtoneHue", "ColorGradeMidtoneSat"),
    ("SplitToningHighlightHue", "SplitToningHighlightSaturation"),
    ("ColorGradeGlobalHue", "ColorGradeGlobalSat"),
)

# Canonical 5 UI slider groups (PRD §6 / FR-10) mapped to internal ParamSpec groups
UI_GROUP_MAP: dict[str, tuple[str, ...]] = {
    "tone": ("tone", "presence"),
    "wb": ("wb",),
    "color_grading": ("color_grading", "calibration"),
    "hsl": ("hsl", "saturation"),
    "effects": ("effects",),
}

CALIBRATION_SLIDER_KEYS: tuple[str, ...] = (
    "ShadowTint",
    "RedHue",
    "RedSaturation",
    "GreenHue",
    "GreenSaturation",
    "BlueHue",
    "BlueSaturation",
)

TONE_CURVE_KEYS: tuple[str, ...] = (
    "ToneCurvePV2012",
    "ToneCurvePV2012Red",
    "ToneCurvePV2012Green",
    "ToneCurvePV2012Blue",
)


def get_ui_group_keys() -> dict[str, list[str]]:
    """Return single-source-of-truth mapping from UI group name -> sorted SDK keys.

    Exported in `result.json` metadata so the Lua plugin never duplicates the
    parameter-to-group table (FR-10).
    """
    result: dict[str, list[str]] = {group: [] for group in UI_GROUP_MAP}
    for key, spec in PARAM_SPECS.items():
        if spec.group == "xmp_meta":
            continue
        for ui_group, internal_groups in UI_GROUP_MAP.items():
            if spec.group in internal_groups:
                result[ui_group].append(key)
                break
    return {group: sorted(keys) for group, keys in result.items()}


def sanitize_curve(points: Any) -> list[int]:
    """Validate and enforce monotonic 0..255 flat curve `[x1, y1, ...]`."""
    if not isinstance(points, (list, tuple)) or len(points) < 4 or len(points) % 2 != 0:
        return list(config.TONE_DEFAULT_CURVE)

    pairs: list[tuple[int, int]] = []
    for i in range(0, len(points), 2):
        x = int(round(max(0.0, min(255.0, float(points[i])))))
        y = int(round(max(0.0, min(255.0, float(points[i + 1])))))
        pairs.append((x, y))

    # Sort by x and deduplicate x while keeping last y
    pairs.sort(key=lambda pt: pt[0])
    dedup: list[tuple[int, int]] = []
    for x, y in pairs:
        if dedup and dedup[-1][0] == x:
            dedup[-1] = (x, y)
        else:
            dedup.append((x, y))

    # Limit to max 7 points if longer (keep endpoints + evenly spaced interior)
    if len(dedup) > config.TONE_CURVE_MAX_POINTS:
        idxs = [
            round(i * (len(dedup) - 1) / (config.TONE_CURVE_MAX_POINTS - 1))
            for i in range(config.TONE_CURVE_MAX_POINTS)
        ]
        dedup = [dedup[i] for i in dict.fromkeys(idxs)]

    if len(dedup) < 2:
        return list(config.TONE_DEFAULT_CURVE)

    # Enforce monotonic non-decreasing y
    monotonic: list[int] = []
    prev_y = 0
    for x, y in dedup:
        y_clamped = max(prev_y, min(255, y))
        monotonic.extend([x, y_clamped])
        prev_y = y_clamped

    return monotonic


def _interpolate_curve(base_curve: list[int], est_curve: list[int], strength: float) -> list[int]:
    """Blend estimated tone curve toward baseline curve by strength k in [0, 1]."""
    est = sanitize_curve(est_curve)
    base = sanitize_curve(base_curve)

    # Build piecewise-linear lookup for base curve
    base_xs = base[0::2]
    base_ys = base[1::2]

    def eval_base(x: int) -> float:
        if x <= base_xs[0]:
            return float(base_ys[0])
        if x >= base_xs[-1]:
            return float(base_ys[-1])
        for i in range(len(base_xs) - 1):
            x0, x1 = base_xs[i], base_xs[i + 1]
            if x0 <= x <= x1:
                t = (x - x0) / max(1, x1 - x0)
                return base_ys[i] + t * (base_ys[i + 1] - base_ys[i])
        return float(x)

    blended: list[int] = []
    for i in range(0, len(est), 2):
        x = est[i]
        y_est = est[i + 1]
        y_base = eval_base(x)
        y_new = int(round(y_base + strength * (y_est - y_base)))
        blended.extend([x, y_new])

    return sanitize_curve(blended)


def _blend_polar_wheel(
    base_hue: float,
    base_sat: float,
    est_hue: float,
    est_sat: float,
    strength: float,
) -> tuple[int, int]:
    """Interpolate Color Grading (hue, sat) in Cartesian space so hue doesn't drift."""
    rad_b = math.radians(base_hue)
    rad_e = math.radians(est_hue)
    bx, by = base_sat * math.cos(rad_b), base_sat * math.sin(rad_b)
    ex, ey = est_sat * math.cos(rad_e), est_sat * math.sin(rad_e)
    nx = bx + strength * (ex - bx)
    ny = by + strength * (ey - by)
    sat = math.hypot(nx, ny)
    if sat < 0.5:
        return 0, 0
    hue = int(round(math.degrees(math.atan2(ny, nx)) % 360.0)) % 360
    return hue, int(round(sat))


def clamp_param_value(
    spec: ParamSpec,
    value: Any,
    baseline_value: Any | None = None,
    skin_protect: bool = False,
    use_safe_clamp: bool = True,
    idol_skin_guard: bool = False,
) -> Any:
    """Clamp and coerce a single parameter value according to its ParamSpec."""
    if spec.kind == "bool":
        return bool(value)

    if spec.kind == "str":
        s = str(value)
        if spec.choices and s not in spec.choices:
            return spec.default
        return s

    if spec.kind == "curve":
        return sanitize_curve(value)

    if spec.kind == "hue":
        return int(round(float(value) % 360.0)) % 360

    num = float(value)
    if not math.isfinite(num):
        num = float(spec.default)

    lo = spec.sdk_min
    hi = spec.sdk_max

    if use_safe_clamp:
        if spec.safe_min is not None:
            lo = spec.safe_min if lo is None else max(lo, spec.safe_min)
        if spec.safe_max is not None:
            hi = spec.safe_max if hi is None else min(hi, spec.safe_max)
        if spec.safe_delta_from_baseline is not None:
            base = float(baseline_value) if baseline_value is not None else float(spec.default)
            d_lo = base - spec.safe_delta_from_baseline
            d_hi = base + spec.safe_delta_from_baseline
            lo = d_lo if lo is None else max(lo, d_lo)
            hi = d_hi if hi is None else min(hi, d_hi)
        if skin_protect:
            if idol_skin_guard and (spec.idol_skin_safe_min is not None or spec.idol_skin_safe_max is not None):
                if spec.idol_skin_safe_min is not None:
                    lo = spec.idol_skin_safe_min if lo is None else max(lo, spec.idol_skin_safe_min)
                if spec.idol_skin_safe_max is not None:
                    hi = spec.idol_skin_safe_max if hi is None else min(hi, spec.idol_skin_safe_max)
            elif spec.skin_safe_limit is not None:
                lo = -spec.skin_safe_limit if lo is None else max(lo, -spec.skin_safe_limit)
                hi = spec.skin_safe_limit if hi is None else min(hi, spec.skin_safe_limit)

    if lo is not None:
        num = max(lo, num)
    if hi is not None:
        num = min(hi, num)

    if spec.kind == "int":
        return int(round(num))
    return round(num, spec.precision)


def finalize_settings(
    raw_settings: dict[str, Any],
    baseline: dict[str, Any] | None = None,
    options: config.AnalysisOptions | None = None,
    warnings: list[str] | None = None,
    source: str = "pixel",
    effective_skin_protect: bool | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Filter groups, scale by strength, validate keys, and clamp all output values.

    - Unknown/unverified parameter keys are dropped with a warning (SKILL.md rule 5).
    - Disabled groups are omitted from output for BOTH `pixel` and `xmp` sources (FR-10).
    - Strength scaling follows FR-09: `baseline + k * (estimated - baseline)`.
    - For `source == "xmp"`, SDK ranges are respected (and `AlreadyApplied=False` is kept).
    """
    opts = options or config.AnalysisOptions()
    base = baseline or {}
    out_warnings = list(warnings or [])
    working: dict[str, Any] = {}

    if effective_skin_protect is None:
        skin_protect_active = opts.skin_protect_mode == "on"
    else:
        skin_protect_active = bool(effective_skin_protect)

    # 1. Validate keys and filter by enabled groups (applies to both pixel & xmp)
    for key, val in raw_settings.items():
        canonical = XMP_KEY_ALIASES.get(key, key)
        spec = PARAM_SPECS.get(canonical)
        if spec is None:
            out_warnings.append(f"Parameter tidak dikenal/belum terverifikasi dibuang: {key}")
            continue
        if spec.group == "xmp_meta":
            if source == "xmp":
                working[canonical] = False
            continue
        if not opts.group_enabled(spec.group):
            continue
        working[canonical] = val

    # 2. Apply strength scaling (FR-09) for pixel estimation (and optional scaling for XMP)
    k = opts.strength
    handled_wheel_keys: set[str] = set()
    scaled: dict[str, Any] = {}

    for hue_key, sat_key in COLOR_GRADE_WHEEL_PAIRS:
        if hue_key in working or sat_key in working:
            handled_wheel_keys.add(hue_key)
            handled_wheel_keys.add(sat_key)
            est_h = float(working.get(hue_key, base.get(hue_key, 0)))
            est_s = float(working.get(sat_key, base.get(sat_key, 0)))
            base_h = float(base.get(hue_key, 0))
            base_s = float(base.get(sat_key, 0))
            new_h, new_s = _blend_polar_wheel(base_h, base_s, est_h, est_s, k)
            if hue_key in working:
                scaled[hue_key] = new_h
            if sat_key in working:
                scaled[sat_key] = new_s

    for key, val in working.items():
        if key in handled_wheel_keys:
            continue
        spec = PARAM_SPECS[key]
        if spec.kind in ("bool", "str"):
            scaled[key] = val
        elif spec.kind == "curve":
            base_curve = base.get(key, list(config.TONE_DEFAULT_CURVE))
            scaled[key] = _interpolate_curve(base_curve, val, k)
        elif spec.kind in ("int", "float"):
            base_val = float(base.get(key, spec.default))
            scaled[key] = base_val + k * (float(val) - base_val)
        else:
            scaled[key] = val

    # 3. Clamp every value to verified safe/SDK ranges
    use_safe = source != "xmp"
    use_idol_guard = bool(opts.idol_skin_guard) or (source == "preset")
    final: dict[str, Any] = {}
    for key, val in scaled.items():
        spec = PARAM_SPECS[key]
        base_val = base.get(key, spec.default)
        final[key] = clamp_param_value(
            spec=spec,
            value=val,
            baseline_value=base_val,
            skin_protect=skin_protect_active,
            use_safe_clamp=use_safe,
            idol_skin_guard=use_idol_guard,
        )

    # 4. Keep companion flags consistent (docs/develop-params.md)
    default_curve = list(config.TONE_DEFAULT_CURVE)
    if any(k in final for k in TONE_CURVE_KEYS):
        if any(k in final and final[k] != default_curve for k in TONE_CURVE_KEYS):
            final["EnableToneCurve"] = True
            final["ToneCurveName2012"] = "Custom"
        else:
            final.setdefault("ToneCurveName2012", "Linear")

    if any(k in final for k in ("Temperature", "Tint")):
        final.setdefault("WhiteBalance", "Custom")

    if any(
        final.get(sat_key, 0) > 0
        for _, sat_key in COLOR_GRADE_WHEEL_PAIRS
        if sat_key in final
    ):
        final.setdefault("EnableSplitToning", True)

    if any(final.get(cal_key, 0) != 0 for cal_key in CALIBRATION_SLIDER_KEYS if cal_key in final):
        final.setdefault("EnableCalibration", True)

    if any(k.startswith(("HueAdjustment", "SaturationAdjustment", "LuminanceAdjustment")) and final[k] != 0 for k in final):
        final.setdefault("EnableColorAdjustments", True)

    if final.get("PostCropVignetteAmount", 0) != 0 or final.get("GrainAmount", 0) > 0:
        final.setdefault("EnableEffects", True)

    return final, out_warnings
