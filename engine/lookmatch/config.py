"""Centralized configuration constants for the LookMatch engine.

All tunable thresholds, color-space constants, and algorithm parameters live
here so no magic numbers are scattered across estimators or the simulator.
"""

from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Engine contract & exit codes
# ---------------------------------------------------------------------------
SCHEMA_VERSION: int = 1
EXIT_OK: int = 0
EXIT_BAD_INPUT: int = 2
EXIT_ANALYSIS_FAILED: int = 3

# ---------------------------------------------------------------------------
# Image I/O & preprocessing (PRD §9.2 #1, SKILL.md)
# ---------------------------------------------------------------------------
ANALYSIS_LONG_EDGE: int = 512
LOW_RES_WARNING_PX: int = 300
MAX_IMAGE_PIXELS: int = 50_000_000  # 50 MP limit (FR-01)
CLIP_L_MIN: float = 1.0
CLIP_L_MAX: float = 99.0
SUPPORTED_IMAGE_EXTS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")

# ---------------------------------------------------------------------------
# Luminance zones in CIELAB L* (0..100)
# ---------------------------------------------------------------------------
SHADOW_L_MAX: float = 30.0
MIDTONE_L_MIN: float = 30.0
MIDTONE_L_MAX: float = 70.0
HIGHLIGHT_L_MIN: float = 70.0

# ---------------------------------------------------------------------------
# Near-neutral pixel selection & robust statistics (PRD §9.1, SKILL.md)
# ---------------------------------------------------------------------------
NEAR_NEUTRAL_CHROMA: float = 12.0
NEAR_NEUTRAL_WEIGHT_SIGMA: float = 5.5    # Strongly prefer true grays (C<5) over faded clothes (C=9..12)
NEAR_NEUTRAL_FALLBACK_CHROMA: float = 22.0
NEAR_NEUTRAL_SOFT_CHROMA: float = 35.0
NEAR_NEUTRAL_MIN_PIXELS: int = 40
TRIM_PROPORTION: float = 0.15

# ---------------------------------------------------------------------------
# Skin detection in 8-bit YCrCb + RGB chroma guard (PRD §9.2 #2)
# ---------------------------------------------------------------------------
SKIN_CR_MIN: int = 137
SKIN_CR_MAX: int = 173
SKIN_CB_MIN: int = 77
SKIN_CB_MAX: int = 122
SKIN_Y_MIN: int = 40
SKIN_Y_MAX: int = 235
SKIN_MIN_R_MINUS_B: int = 18              # Reject warm-tinted neutral grays
SKIN_MORPH_KERNEL: int = 3
SKIN_SIGNIFICANT_FRACTION: float = 0.03

# ---------------------------------------------------------------------------
# Tone / Luminance estimation & simulation (PRD §9.2 #3)
# ---------------------------------------------------------------------------
TONE_CURVE_ANCHORS: tuple[int, ...] = (0, 32, 64, 128, 192, 224, 255)
TONE_CURVE_MIN_POINTS: int = 5
TONE_CURVE_MAX_POINTS: int = 7
TONE_DEFAULT_CURVE: tuple[int, ...] = (0, 0, 255, 255)
TONE_CDF_BINS: int = 256
TONE_SMOOTH_SIGMA: float = 2.5
TONE_CONTRAST_SLOPE_SCALE: float = 0.008  # Contrast ±100 -> ±80% midtone slope
TONE_HIGHLIGHTS_SCALE: float = 0.25       # Highlights2012 ±100 -> ±25% upper-tone shift
TONE_SHADOWS_SCALE: float = 0.25          # Shadows2012 ±100 -> ±25% lower-tone shift
TONE_WHITES_SCALE: float = 0.20
TONE_BLACKS_SCALE: float = 0.20
TONE_CURVE_RESIDUAL_EPS: float = 1.5      # Ignore <1.5/255 deviation from identity
TONE_CURVE_MAX_DEVIATION: float = 28.0    # Prevent harsh cross-scene posterization kinks
TONE_CURVE_MIN_SLOPE: float = 0.65        # Prevent flat highlight/midtone plateaus
TONE_CURVE_MAX_SLOPE: float = 1.55        # Prevent steep posterization cliffs
TONE_CURVE_INTERIOR_DAMPING: float = 0.45 # Smooth cross-scene residual curve interior
TONE_CURVE_MAX_BLACK_LIFT: float = 24.0   # Cap stylistic matte black floor
TONE_EXPOSURE_NOISE_EPS: float = 0.03
TONE_CONTRAST_NOISE_EPS: float = 2.0
TONE_CONTRAST_MAX_EST: float = 40.0       # Keep contrast crisp without harsh crushing
TONE_CONTRAST_MIN_EST: float = -18.0      # Avoid flat milky washout
TONE_SHADOWS_MAX_EST: float = 35.0        # Avoid lifting black clothes/interiors to gray
TONE_HIGHLIGHTS_MAX_EST: float = 35.0
TONE_SHADOW_HIGHLIGHT_DEADBAND: float = 0.08
TONE_MID_PERCENTILES: tuple[float, float, float] = (25.0, 50.0, 75.0)
TONE_LINEAR_EPS: float = 1e-4

# ---------------------------------------------------------------------------
# White Balance estimation & simulation (PRD §9.2 #4)
# ---------------------------------------------------------------------------
WB_DEFAULT_BASELINE_TEMP: float = 5500.0  # Kelvin
WB_DEFAULT_BASELINE_TINT: float = 0.0
WB_MIRED_PER_LAB_B: float = 4.5           # 1 Lab b* unit ≈ 4.5 mired shift
WB_TINT_PER_LAB_A: float = 2.5            # 1 Lab a* unit ≈ 2.5 Tint units
WB_INC_TEMP_PER_LAB_B: float = 3.0        # Non-RAW IncrementalTemperature per b*
WB_INC_TINT_PER_LAB_A: float = 2.5        # Non-RAW IncrementalTint per a*
WB_MIN_KELVIN_DELTA: float = 35.0
WB_MIN_TINT_DELTA: float = 1.0
WB_MIN_INC_DELTA: float = 1.0
WB_A_NOISE_EPS: float = 0.35
WB_B_NOISE_EPS: float = 0.35
WB_MAX_TINT_DELTA_EST: float = 18.0       # Avoid neon magenta/green shadow shifts

# ---------------------------------------------------------------------------
# Color Grading per zone (PRD §9.2 #5)
# ---------------------------------------------------------------------------
CG_LAB_CHROMA_AT_FULL_SAT: float = 32.0   # Lab chroma shift at Sat = 100
CG_SAT_NOISE_FLOOR: float = 2.0
CG_MIDTONE_RESIDUAL_CAP: int = 8          # Prevent WB overflow / clothing color leaking into Midtones
CG_LUM_SCALE: float = 0.15                # ColorGrade*Lum ±100 -> ±15 L* units
CG_DEFAULT_BLENDING: int = 50
CG_DEFAULT_BALANCE: int = 0
CG_SHADOW_CENTER_L: float = 20.0
CG_MIDTONE_CENTER_L: float = 50.0
CG_HIGHLIGHT_CENTER_L: float = 80.0
CG_MIDTONE_SIGMA_L: float = 20.0
CG_MIN_BLEND_WIDTH_L: float = 10.0
CG_MAX_BLEND_WIDTH_L: float = 32.0
CG_BALANCE_MAX_SHIFT_L: float = 18.0
CG_HSV_SAMPLE_V: float = 0.65             # Reference brightness for hue wheel conversion
CG_HSV_SAMPLE_S: float = 0.45

# ---------------------------------------------------------------------------
# HSL 8 Lightroom bands (PRD §9.2 #6)
# ---------------------------------------------------------------------------
HSL_BAND_NAMES: tuple[str, ...] = (
    "Red",
    "Orange",
    "Yellow",
    "Green",
    "Aqua",
    "Blue",
    "Purple",
    "Magenta",
)
# Canonical Lightroom HSV hue centers in degrees [0, 360)
HSL_BAND_CENTERS_DEG: dict[str, float] = {
    "Red": 0.0,
    "Orange": 30.0,
    "Yellow": 60.0,
    "Green": 120.0,
    "Aqua": 180.0,
    "Blue": 240.0,
    "Purple": 275.0,
    "Magenta": 315.0,
}
HSL_MIN_PIXEL_FRACTION: float = 0.02      # Skip band if < 2% in either image
HSL_FULL_CONFIDENCE_FRACTION: float = 0.04  # Ramp HSL confidence smoothly from 2% to 4%
HSL_MIN_CHROMA: float = 14.0              # Exclude near-neutral pixels from HSL
HSL_MIN_LUMINANCE: float = 18.0           # Exclude dark noisy shadow pixels from HSL
HSL_SOFT_CHROMA_LO: float = 8.0           # Soft transition start for simulator
HSL_SOFT_CHROMA_HI: float = 18.0          # Full HSL weight above this chroma
HSL_SOFT_LUMA_LO: float = 12.0            # Taper HSL off in deep shadows to prevent noise splatters
HSL_SOFT_LUMA_HI: float = 26.0
HSL_MAX_HUE_SHIFT_DEG: float = 30.0       # Slider ±100 -> ±30 degrees
HSL_SAT_SCALE: float = 0.80               # Slider ±100 -> ±80% chroma scaling
HSL_LUM_SCALE: float = 0.25               # Slider ±100 -> ±25 L* shift (weighted)
HSL_LUM_CROSS_MAX_EST: float = 35.0       # Prevent extreme luminance blowout on single bands
HSL_HUE_NOISE_EPS: float = 1.5            # Degrees
HSL_SAT_NOISE_EPS: float = 2.0            # Slider units
HSL_LUM_NOISE_EPS: float = 2.0            # Slider units

# ---------------------------------------------------------------------------
# Global Vibrance & Saturation (PRD §9.2 #7)
# ---------------------------------------------------------------------------
SAT_PERCENTILE_LOW: float = 35.0
SAT_PERCENTILE_HIGH: float = 82.0         # Wider separation for Vibrance while avoiding p90+ outliers
SAT_MIN_CHROMA_FLOOR: float = 8.0         # Ignore neutral clothing/walls in chroma stats
SAT_SLIDER_GAIN: float = 0.80             # Saturation ±100 -> (1 ± 0.80) chroma
VIBRANCE_SLIDER_GAIN: float = 0.65        # Vibrance ±100 -> low-chroma boost/drop
VIBRANCE_CHROMA_KNEE: float = 48.0        # Chroma where vibrance tapers down
VIBRANCE_RIDGE_REG: float = 0.025         # Ridge regularization for 2-percentile solver
SAT_MAX_EST: float = 30.0                 # Prevent zombie gray or neon cross-scene saturation
VIBRANCE_MAX_EST: float = 30.0
SAT_NOISE_EPS: float = 1.5
VIBRANCE_NOISE_EPS: float = 1.5

# ---------------------------------------------------------------------------
# Optional Effects (P1, PRD §9.2 #8)
# ---------------------------------------------------------------------------
VIGNETTE_MAX_STRENGTH: float = 0.65
VIGNETTE_CENTER_R_MAX: float = 0.35
VIGNETTE_EDGE_R_MIN: float = 0.85
VIGNETTE_NOISE_EPS: float = 3.0
VIGNETTE_MIN_CORNER_PX: int = 24
VIGNETTE_CORNER_CONSISTENCY_SPREAD: float = 0.25  # Dampen vignette if 4 corners strongly disagree

GRAIN_MAX_STD: float = 0.08
GRAIN_SEED: int = 1337
GRAIN_LUMA_MIN: float = 0.06
GRAIN_LUMA_MAX: float = 0.94
GRAIN_FLAT_SMOOTH_SIGMA: float = 1.5
GRAIN_FLAT_GRAD_PERCENTILE: float = 35.0
GRAIN_FLAT_GRAD_MAX: float = 0.025
GRAIN_MIN_FLAT_PIXELS: int = 200
GRAIN_NOISE_EPS: float = 3.0

# ---------------------------------------------------------------------------
# Sliced Wasserstein Distance metric (PRD §12)
# ---------------------------------------------------------------------------
SWD_NUM_PROJECTIONS: int = 64
SWD_MAX_SAMPLES_PER_ZONE: int = 4096
SWD_SEED: int = 42

# ---------------------------------------------------------------------------
# Phase 4: Differentiable Simulator Optimizer & Closed-Loop (PRD §9.3, FR-15)
# ---------------------------------------------------------------------------
OPT_ENABLED_DEFAULT: bool = True
OPT_NUM_SAMPLES: int = 1280               # Unbiased pixel cloud size for fast CPU optimization
OPT_SWD_PROJECTIONS: int = 24             # Deterministic Fibonacci-sphere 3D Lab projections
OPT_MAX_ITERS: int = 75                   # Deterministic Adam iteration cap
OPT_TIME_BUDGET_S: float = 1.9            # Hard safety cutoff (keeps full analyze < 3.0s)
OPT_LR: float = 0.035                     # Smooth Adam LR in normalized slider space (avoids step-1 overshoot)
OPT_GLOBAL_SWD_WEIGHT: float = 0.30       # Joint global Lab SWD weight for smooth cross-zone L* transport
OPT_REG_LAMBDA: float = 0.18              # Mean-normalized L2 pull toward zero/baseline (λ·mean(‖slider‖²))
OPT_COLOR_REG_MULT: float = 1.20          # Slight extra regularization on chromatic tint knobs
OPT_CURVE_SMOOTH_LAMBDA: float = 0.15     # Gentle 2nd-difference smoothness penalty on 7-point tone curve
OPT_SKIN_GUARD_WEIGHT: float = 0.90       # Natural skin hue-cone guard weight when skin_protect active
OPT_CHARBONNIER_EPS: float = 0.05         # Smooth W1 corner epsilon (Lab units)
OPT_PATIENCE: int = 14                    # Early stop if loss stops improving
OPT_SEED: int = 42                        # Deterministic sampling & projection seed

# Closed-loop refinement (FR-15)
REFINE_MAX_ITERS_PLUGIN: int = 2          # Max Lightroom closed-loop passes
REFINE_OPT_ITERS: int = 60                # Residual delta optimization steps
REFINE_TIME_BUDGET_S: float = 1.35        # Time budget per refine call (keeps total <= 10s NFR-01)
REFINE_STEP_DAMPING: float = 0.85         # Damping factor η to prevent Adobe-mismatch overshoot
REFINE_REG_LAMBDA: float = 0.03           # Light mean-normalized regularization on residual corrections
REFINE_MIN_IMPROVEMENT_PCT: float = 2.0   # Stop if actual or predicted SWD improvement < 2%

# Bounded step limits per single refine iteration (closed-loop discipline: small bounded passes)
REFINE_MAX_EXPOSURE_STEP: float = 0.45
REFINE_MAX_TONAL_STEP: float = 18.0
REFINE_MAX_CURVE_STEP: float = 14.0       # On 0..255 scale
REFINE_MAX_WB_A_STEP: float = 4.0         # Lab a* (~10 Tint units)
REFINE_MAX_WB_B_STEP: float = 5.0         # Lab b* (~500-700 K)
REFINE_MAX_CG_SAT_STEP: float = 12.0
REFINE_MAX_CG_LUM_STEP: float = 10.0
REFINE_MAX_SAT_STEP: float = 15.0
REFINE_MAX_HSL_STEP: float = 15.0

# ---------------------------------------------------------------------------
# Phase 5B: v2+ Presence, RGB Curves, Calibration, Scene Adapt & Modifiers
# ---------------------------------------------------------------------------
CLARITY_MID_SIGMA_FINE: float = 1.6
CLARITY_MID_SIGMA_COARSE: float = 8.0
CLARITY_MAX_EST: float = 25.0
CLARITY_MIN_EST: float = -35.0
CLARITY_NOISE_EPS: float = 3.0

RGB_CURVE_ANCHORS: tuple[int, ...] = (0, 64, 128, 192, 255)
RGB_CURVE_DAMPING: float = 0.32
RGB_CURVE_MAX_DEVIATION: float = 12.0
RGB_CURVE_RESIDUAL_EPS: float = 2.0

# Asymmetric Idol Skin Guard limits (Phase 5B-1)
IDOL_SKIN_HUE_LIMIT: float = 15.0
IDOL_SKIN_ORANGE_SAT_MIN: float = -20.0
IDOL_SKIN_ORANGE_SAT_MAX: float = 15.0
IDOL_SKIN_ORANGE_LUM_MIN: float = -15.0
IDOL_SKIN_ORANGE_LUM_MAX: float = 30.0

# Scene-aware adaptation thresholds (Phase 5B-3)
SCENE_LOW_LIGHT_MEDIAN_L: float = 32.0
SCENE_LOW_LIGHT_SHADOW_RATIO: float = 0.55
SCENE_HIGHLIGHT_CLIP_P98_L: float = 92.0

# Quick Effect Modifier valid modes (Phase 5B-4)
MODIFIER_CHOICES: dict[str, tuple[str, ...]] = {
    "dreamy_glow": ("off", "soft", "strong"),
    "porcelain_skin": ("off", "natural", "homma"),
    "led_rescue": ("off", "auto", "force"),
    "matte_fade": ("off", "soft", "strong"),
}

# ---------------------------------------------------------------------------
# Confidence scoring (SKILL.md)
# ---------------------------------------------------------------------------
CONFIDENCE_BASE: float = 1.0
CONFIDENCE_LOW_RES_PENALTY: float = 0.20
CONFIDENCE_FEW_VALID_THRESHOLD: float = 0.60
CONFIDENCE_FEW_VALID_PENALTY: float = 0.25
CONFIDENCE_MONOCHROME_MIN_BANDS: int = 2
CONFIDENCE_MONOCHROME_PENALTY: float = 0.15
CONFIDENCE_FEW_NEUTRAL_PENALTY: float = 0.10
CONFIDENCE_MIN_VALUE: float = 0.10


@dataclass(frozen=True)
class AnalysisOptions:
    """Normalized runtime options passed via --options JSON or Python API.

    `skin_protect` supports:
    - `True` / `"on"`: always enable skin masking & Orange/Red ±15 clamp.
    - `False` / `"off"`: disable skin protection.
    - `"auto"`: enable automatically when detected target skin fraction > 3% (FR-11).
    """

    strength: float = 1.0
    skin_protect: bool | str = True
    idol_skin_guard: bool = False
    use_xmp: bool = True
    is_raw: bool = True
    optimize: bool = OPT_ENABLED_DEFAULT
    estimate_v2: bool = False
    auto_adapt: bool = True
    modifiers: tuple[tuple[str, str], ...] = (
        ("dreamy_glow", "off"),
        ("porcelain_skin", "off"),
        ("led_rescue", "off"),
        ("matte_fade", "off"),
    )
    groups: tuple[tuple[str, bool], ...] = (
        ("tone", True),
        ("wb", True),
        ("color_grading", True),
        ("hsl", True),
        ("saturation", True),
        ("effects", False),
    )

    @property
    def skin_protect_mode(self) -> str:
        if isinstance(self.skin_protect, str):
            low = self.skin_protect.strip().lower()
            if low == "auto":
                return "auto"
            if low in ("false", "off", "0", "no"):
                return "off"
            return "on"
        return "on" if self.skin_protect else "off"

    def group_enabled(self, group: str) -> bool:
        mapping = dict(self.groups)
        if group == "presence":
            return bool(mapping.get("presence", mapping.get("tone", False)))
        if group == "calibration":
            return bool(mapping.get("calibration", mapping.get("color_grading", False)))
        return bool(mapping.get(group, False))

    def modifier_value(self, name: str) -> str:
        mapping = dict(self.modifiers)
        return str(mapping.get(name, "off"))

    def has_active_modifiers(self) -> bool:
        return any(val != "off" for _, val in self.modifiers)

    @classmethod
    def from_dict(cls, data: dict | None) -> "AnalysisOptions":
        if not data:
            return cls()
        raw_strength = float(data.get("strength", 1.0))
        # Support either 0..1 or 0..100 percentage input gracefully
        if raw_strength > 1.0:
            raw_strength = raw_strength / 100.0
        strength = max(0.0, min(1.0, raw_strength))

        raw_skin = data.get("skin_protect", "auto")
        skin_protect: bool | str
        if raw_skin is None:
            skin_protect = "auto"
        elif isinstance(raw_skin, bool):
            skin_protect = raw_skin
        elif isinstance(raw_skin, str):
            low = raw_skin.strip().lower()
            if low == "auto":
                skin_protect = "auto"
            elif low in ("false", "off", "0", "no"):
                skin_protect = False
            else:
                skin_protect = True
        else:
            skin_protect = bool(raw_skin)

        use_xmp = bool(data.get("use_xmp", True))
        is_raw = bool(data.get("is_raw", True))
        optimize = bool(data.get("optimize", OPT_ENABLED_DEFAULT))
        estimate_v2 = bool(data.get("estimate_v2", False))
        auto_adapt = bool(data.get("auto_adapt", True))

        # Parse 4 Quick Effect Modifiers (Phase 5B-4)
        mod_map: dict[str, str] = {
            "dreamy_glow": "off",
            "porcelain_skin": "off",
            "led_rescue": "off",
            "matte_fade": "off",
        }
        raw_mods = data.get("modifiers")
        if isinstance(raw_mods, dict):
            for mod_key, allowed in MODIFIER_CHOICES.items():
                if mod_key in raw_mods and raw_mods[mod_key] is not None:
                    val_str = str(raw_mods[mod_key]).strip().lower()
                    if val_str in allowed:
                        mod_map[mod_key] = val_str

        # Activate Idol Skin Guard if explicitly requested OR porcelain_skin boost is active
        idol_skin_guard = bool(data.get("idol_skin_guard", False)) or (mod_map["porcelain_skin"] != "off")

        default_groups = {
            "tone": True,
            "wb": True,
            "color_grading": True,
            "hsl": True,
            "saturation": True,
            "effects": False,
        }
        raw_groups = data.get("groups")
        if isinstance(raw_groups, dict):
            for key in default_groups:
                if key in raw_groups:
                    default_groups[key] = bool(raw_groups[key])
            # If caller only passed PRD 5 groups without "saturation", tie to hsl
            if "saturation" not in raw_groups and "hsl" in raw_groups:
                default_groups["saturation"] = bool(raw_groups["hsl"])

        return cls(
            strength=strength,
            skin_protect=skin_protect,
            idol_skin_guard=idol_skin_guard,
            use_xmp=use_xmp,
            is_raw=is_raw,
            optimize=optimize,
            estimate_v2=estimate_v2,
            auto_adapt=auto_adapt,
            modifiers=tuple(mod_map.items()),
            groups=tuple(default_groups.items()),
        )
