"""Curated Idol Look Studio preset catalog (Korea x JKT48) & Quick Effect Modifiers (Phase 5B Rev 2).

All 10 presets are engineered for bold, unmistakable visual variety across Adobe Camera Raw
PV 15.4 (high-key milky pastel, warm sakura peach, cool fairy lilac, dark emerald-teal
theater, cyber concert punch, icy broadcast rescue, Japanese summer soda, amber sunset
cinema, sleek cool-silver Y2K flash, and warm analog backstage film) while keeping skin
porcelain/natural via Idol Skin Guard and verified `PARAM_SPECS` keys only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from lookmatch import config
from lookmatch.params import PARAM_SPECS, sanitize_curve


@dataclass(frozen=True)
class PresetAdaptConfig:
    """Scene-aware adaptation profile for an Idol preset."""

    target_median_l: float          # Reference luminance band for extreme dark/bright rescue only
    highlight_headroom: float       # Target p98 L* headroom before extra highlight recovery
    led_cast_sensitivity: float     # 0..1 multiplier for automatic LED/mixed-light cast neutralization
    wb_temp_offset: int = 0         # Kelvin delta relative to target RAW baseline
    wb_tint_offset: int = 0         # Tint delta relative to target RAW baseline
    max_low_light_ev: float = 0.65  # Guard against amplifying high-ISO noise in dark venues
    shadow_lift_cap: int = 46       # Cap Shadows2012 during low-light auto-adaptation


@dataclass(frozen=True)
class IdolPreset:
    """Structured built-in Idol color grading preset."""

    id: str
    name: str
    category: str                   # "low_light_stage" | "korean_homma_pastel" | "daylight_event"
    category_label: str
    lighting_tag: str
    description: str
    settings: dict[str, Any]
    adapt: PresetAdaptConfig

    def to_metadata_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "category_label": self.category_label,
            "lighting_tag": self.lighting_tag,
            "description": self.description,
            "adapt": {
                "target_median_l": self.adapt.target_median_l,
                "highlight_headroom": self.adapt.highlight_headroom,
                "led_cast_sensitivity": self.adapt.led_cast_sensitivity,
                "wb_temp_offset": self.adapt.wb_temp_offset,
                "wb_tint_offset": self.adapt.wb_tint_offset,
            },
        }


PRESET_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("low_light_stage", "Low-Light & Panggung"),
    ("korean_homma_pastel", "Korean Homma Pastel"),
    ("daylight_event", "Daylight & Event"),
)

_IDOL_PRESETS_LIST: tuple[IdolPreset, ...] = (
    # =========================================================================
    # Category 1: Low-Light & Panggung (Teater / Konser / Off-Air Malam)
    # =========================================================================
    IdolPreset(
        id="seoul_stage_clean",
        name="Seoul Stage Clean (Icy Crisp LED Rescue)",
        category="low_light_stage",
        category_label="Low-Light & Panggung",
        lighting_tag="Teater / Konser LED / Off-Air Malam",
        description="Bersih crisp ala music show Korea: putih dingin jernih, redam spill LED, selamatkan spotlight, kulit cerah.",
        settings={
            "Exposure2012": 0.25,
            "Contrast2012": 8,
            "Highlights2012": -52,
            "Shadows2012": 28,
            "Whites2012": 8,
            "Blacks2012": -10,
            "Clarity2012": 6,
            "Texture": -4,
            "Dehaze": 14,
            "Vibrance": 10,
            "Saturation": -8,
            "ToneCurvePV2012": [0, 0, 64, 58, 128, 134, 192, 200, 255, 255],
            "ToneCurvePV2012Blue": [0, 6, 128, 131, 255, 255],
            "HueAdjustmentRed": 4,
            "HueAdjustmentOrange": -2,
            "SaturationAdjustmentRed": -12,
            "SaturationAdjustmentOrange": -10,
            "LuminanceAdjustmentOrange": 24,
            "SaturationAdjustmentYellow": -24,
            "SaturationAdjustmentBlue": -26,
            "SaturationAdjustmentPurple": -38,
            "SaturationAdjustmentMagenta": -34,
            "SplitToningShadowHue": 212,
            "SplitToningShadowSaturation": 18,
            "SplitToningHighlightHue": 205,
            "SplitToningHighlightSaturation": 6,
            "ColorGradeBlending": 60,
            "SplitToningBalance": -15,
            "RedHue": 3,
            "RedSaturation": -22,
            "BlueHue": -14,
            "BlueSaturation": 20,
            "GrainAmount": 10,
            "GrainSize": 24,
            "GrainFrequency": 50,
            "PostCropVignetteAmount": -10,
            "PostCropVignetteMidpoint": 45,
            "PostCropVignetteFeather": 70,
        },
        adapt=PresetAdaptConfig(
            target_median_l=48.0,
            highlight_headroom=88.0,
            led_cast_sensitivity=1.0,
            wb_temp_offset=-280,
            wb_tint_offset=-4,
            max_low_light_ev=0.65,
            shadow_lift_cap=40,
        ),
    ),
    IdolPreset(
        id="theater_soft_glow",
        name="Theater Soft Glow (Moody Dark Teal Stage)",
        category="low_light_stage",
        category_label="Low-Light & Panggung",
        lighting_tag="Teater JKT48 / Panggung Gelap Dramatis",
        description="Moody sinematik panggung gelap: bayangan emerald-teal dalam, highlight gading hangat, wajah lembut bercahaya.",
        settings={
            "Exposure2012": 0.05,
            "Contrast2012": 12,
            "Highlights2012": -54,
            "Shadows2012": 18,
            "Whites2012": -12,
            "Blacks2012": -14,
            "Clarity2012": -18,
            "Texture": -8,
            "Dehaze": 8,
            "Vibrance": 8,
            "Saturation": -12,
            "ToneCurvePV2012": [0, 8, 64, 56, 128, 128, 192, 194, 255, 244],
            "ToneCurvePV2012Red": [0, 0, 64, 58, 128, 126, 192, 196, 255, 252],
            "ToneCurvePV2012Green": [0, 8, 64, 68, 128, 130, 192, 192, 255, 246],
            "ToneCurvePV2012Blue": [0, 12, 64, 72, 128, 129, 192, 188, 255, 240],
            "HueAdjustmentOrange": -2,
            "SaturationAdjustmentOrange": -10,
            "LuminanceAdjustmentOrange": 22,
            "HueAdjustmentYellow": -10,
            "SaturationAdjustmentYellow": -30,
            "HueAdjustmentGreen": 28,
            "SaturationAdjustmentGreen": -28,
            "HueAdjustmentAqua": -12,
            "SaturationAdjustmentAqua": 14,
            "SaturationAdjustmentBlue": -16,
            "SaturationAdjustmentPurple": -26,
            "SplitToningShadowHue": 188,
            "SplitToningShadowSaturation": 28,
            "SplitToningHighlightHue": 42,
            "SplitToningHighlightSaturation": 16,
            "ColorGradeBlending": 65,
            "SplitToningBalance": -25,
            "RedHue": 4,
            "RedSaturation": -20,
            "GreenHue": 12,
            "BlueHue": -20,
            "BlueSaturation": 24,
            "ShadowTint": -8,
            "GrainAmount": 14,
            "GrainSize": 28,
            "GrainFrequency": 50,
            "PostCropVignetteAmount": -22,
            "PostCropVignetteMidpoint": 40,
            "PostCropVignetteFeather": 72,
        },
        adapt=PresetAdaptConfig(
            target_median_l=42.0,
            highlight_headroom=86.0,
            led_cast_sensitivity=0.80,
            wb_temp_offset=-120,
            wb_tint_offset=-4,
            max_low_light_ev=0.50,
            shadow_lift_cap=34,
        ),
    ),
    IdolPreset(
        id="neon_stage_pop",
        name="Neon Stage Pop (Cyber Concert Punch)",
        category="low_light_stage",
        category_label="Low-Light & Panggung",
        lighting_tag="Konser Besar / Lightstick Neon",
        description="Kontras tajam & warna neon/lightstick meledak hidup (cyan-violet-magenta) dengan kulit tegas & vignette konser.",
        settings={
            "Exposure2012": 0.12,
            "Contrast2012": 24,
            "Highlights2012": -36,
            "Shadows2012": 14,
            "Whites2012": 14,
            "Blacks2012": -18,
            "Clarity2012": 12,
            "Texture": 4,
            "Dehaze": 16,
            "Vibrance": 32,
            "Saturation": 4,
            "ToneCurvePV2012": [0, 0, 64, 52, 128, 132, 192, 206, 255, 255],
            "HueAdjustmentRed": 2,
            "SaturationAdjustmentRed": 8,
            "SaturationAdjustmentOrange": -4,
            "LuminanceAdjustmentOrange": 18,
            "SaturationAdjustmentYellow": -16,
            "HueAdjustmentAqua": -16,
            "SaturationAdjustmentAqua": 30,
            "HueAdjustmentBlue": -18,
            "SaturationAdjustmentBlue": 26,
            "SaturationAdjustmentPurple": 22,
            "SaturationAdjustmentMagenta": 24,
            "SplitToningShadowHue": 235,
            "SplitToningShadowSaturation": 26,
            "SplitToningHighlightHue": 330,
            "SplitToningHighlightSaturation": 14,
            "ColorGradeBlending": 55,
            "SplitToningBalance": -10,
            "RedHue": 6,
            "RedSaturation": -10,
            "BlueHue": -24,
            "BlueSaturation": 34,
            "GrainAmount": 8,
            "GrainSize": 20,
            "GrainFrequency": 50,
            "PostCropVignetteAmount": -26,
            "PostCropVignetteMidpoint": 38,
            "PostCropVignetteFeather": 65,
        },
        adapt=PresetAdaptConfig(
            target_median_l=45.0,
            highlight_headroom=91.0,
            led_cast_sensitivity=0.30,
            wb_temp_offset=-60,
            wb_tint_offset=4,
            max_low_light_ev=0.50,
            shadow_lift_cap=30,
        ),
    ),
    # =========================================================================
    # Category 2: Korean Homma / Pastel & Dreamy (Fansite Signature)
    # =========================================================================
    IdolPreset(
        id="homma_porcelain",
        name="Homma Porcelain Dream (High-Key Milky White)",
        category="korean_homma_pastel",
        category_label="Korean Homma Pastel",
        lighting_tag="Signature Fansite Korea / High-Key Glass Skin",
        description="High-key milky white khas fansite Korea: sangat cerah lembut, diffusion glow kuat, kulit glass-skin porselen.",
        settings={
            "Exposure2012": 0.48,
            "Contrast2012": -24,
            "Highlights2012": -46,
            "Shadows2012": 44,
            "Whites2012": -4,
            "Blacks2012": 20,
            "Clarity2012": -26,
            "Texture": -10,
            "Dehaze": -4,
            "Vibrance": 6,
            "Saturation": -16,
            "ToneCurvePV2012": [0, 22, 64, 80, 128, 144, 192, 204, 255, 250],
            "ToneCurvePV2012Red": [0, 4, 128, 131, 255, 254],
            "ToneCurvePV2012Blue": [0, 8, 128, 132, 255, 254],
            "HueAdjustmentRed": 3,
            "HueAdjustmentOrange": -2,
            "SaturationAdjustmentRed": -14,
            "SaturationAdjustmentOrange": -16,
            "LuminanceAdjustmentOrange": 28,
            "SaturationAdjustmentYellow": -36,
            "HueAdjustmentGreen": 32,
            "SaturationAdjustmentGreen": -42,
            "LuminanceAdjustmentGreen": 14,
            "SaturationAdjustmentBlue": -16,
            "SplitToningShadowHue": 215,
            "SplitToningShadowSaturation": 14,
            "SplitToningHighlightHue": 345,
            "SplitToningHighlightSaturation": 10,
            "ColorGradeBlending": 78,
            "SplitToningBalance": 0,
            "RedHue": 3,
            "RedSaturation": -30,
            "BlueHue": -18,
            "BlueSaturation": 28,
            "GrainAmount": 6,
            "GrainSize": 22,
            "GrainFrequency": 50,
        },
        adapt=PresetAdaptConfig(
            target_median_l=60.0,
            highlight_headroom=91.0,
            led_cast_sensitivity=0.55,
            wb_temp_offset=-180,
            wb_tint_offset=3,
            max_low_light_ev=0.60,
            shadow_lift_cap=46,
        ),
    ),
    IdolPreset(
        id="peach_blossom_airy",
        name="Peach Blossom Airy (Sakura Warm Pink Glow)",
        category="korean_homma_pastel",
        category_label="Korean Homma Pastel",
        lighting_tag="Fansign / Spring Portrait / Warm Pastel",
        description="Nuansa sakura peach-pink hangat romantis, highlight merah muda lembut, glow dreamy untuk fansign & potret.",
        settings={
            "Exposure2012": 0.36,
            "Contrast2012": -18,
            "Highlights2012": -38,
            "Shadows2012": 36,
            "Whites2012": -6,
            "Blacks2012": 14,
            "Clarity2012": -22,
            "Texture": -8,
            "Vibrance": 14,
            "Saturation": -6,
            "ToneCurvePV2012": [0, 16, 64, 74, 128, 140, 192, 202, 255, 250],
            "ToneCurvePV2012Red": [0, 10, 64, 74, 128, 138, 192, 202, 255, 255],
            "ToneCurvePV2012Green": [0, 2, 64, 65, 128, 129, 192, 192, 255, 248],
            "ToneCurvePV2012Blue": [0, 0, 64, 60, 128, 122, 192, 184, 255, 240],
            "HueAdjustmentRed": 4,
            "HueAdjustmentOrange": -4,
            "SaturationAdjustmentRed": -6,
            "SaturationAdjustmentOrange": -8,
            "LuminanceAdjustmentOrange": 26,
            "HueAdjustmentYellow": -18,
            "SaturationAdjustmentYellow": -28,
            "HueAdjustmentGreen": 18,
            "SaturationAdjustmentGreen": -34,
            "SplitToningShadowHue": 22,
            "SplitToningShadowSaturation": 14,
            "ColorGradeMidtoneHue": 16,
            "ColorGradeMidtoneSat": 12,
            "SplitToningHighlightHue": 350,
            "SplitToningHighlightSaturation": 24,
            "ColorGradeBlending": 72,
            "SplitToningBalance": 18,
            "RedHue": 5,
            "RedSaturation": -16,
            "BlueHue": -12,
            "BlueSaturation": 20,
        },
        adapt=PresetAdaptConfig(
            target_median_l=58.0,
            highlight_headroom=92.0,
            led_cast_sensitivity=0.50,
            wb_temp_offset=480,
            wb_tint_offset=10,
            max_low_light_ev=0.55,
            shadow_lift_cap=42,
        ),
    ),
    IdolPreset(
        id="lavender_milk",
        name="Lavender Milk (Fairy Cool Lilac Pastel)",
        category="korean_homma_pastel",
        category_label="Korean Homma Pastel",
        lighting_tag="Editorial Dreamy / Fairy Cool Lilac",
        description="Pastel dingin ungu-lilac fairy khas editorial Korea: bayangan periwinkle lembut, diffusion kuat, kulit rosy bersih.",
        settings={
            "Exposure2012": 0.28,
            "Contrast2012": -22,
            "Highlights2012": -44,
            "Shadows2012": 38,
            "Whites2012": -10,
            "Blacks2012": 18,
            "Clarity2012": -28,
            "Texture": -10,
            "Vibrance": 8,
            "Saturation": -14,
            "ToneCurvePV2012": [0, 20, 64, 74, 128, 138, 192, 198, 255, 246],
            "ToneCurvePV2012Red": [0, 8, 64, 68, 128, 129, 192, 194, 255, 252],
            "ToneCurvePV2012Green": [0, 0, 64, 62, 128, 126, 192, 189, 255, 248],
            "ToneCurvePV2012Blue": [0, 16, 64, 72, 128, 129, 192, 198, 255, 255],
            "HueAdjustmentRed": -2,
            "HueAdjustmentOrange": -2,
            "SaturationAdjustmentOrange": -12,
            "LuminanceAdjustmentOrange": 26,
            "SaturationAdjustmentYellow": -34,
            "HueAdjustmentGreen": 40,
            "SaturationAdjustmentGreen": -42,
            "HueAdjustmentBlue": 14,
            "SaturationAdjustmentBlue": -6,
            "SplitToningShadowHue": 255,
            "SplitToningShadowSaturation": 28,
            "SplitToningHighlightHue": 310,
            "SplitToningHighlightSaturation": 14,
            "ColorGradeBlending": 76,
            "SplitToningBalance": -26,
            "RedHue": 2,
            "RedSaturation": -22,
            "BlueHue": -6,
            "BlueSaturation": 24,
            "ShadowTint": 8,
        },
        adapt=PresetAdaptConfig(
            target_median_l=56.0,
            highlight_headroom=90.0,
            led_cast_sensitivity=0.55,
            wb_temp_offset=-190,
            wb_tint_offset=4,
            max_low_light_ev=0.55,
            shadow_lift_cap=42,
        ),
    ),
    # =========================================================================
    # Category 3: Daylight, Indoor & Event (Festival / Arrival / Backstage / 2-Shot)
    # =========================================================================
    IdolPreset(
        id="airport_clean",
        name="Airport Clean Natural (Japanese Summer Soda)",
        category="daylight_event",
        category_label="Daylight & Event",
        lighting_tag="Arrival / Bandara / Daylight Summer MV",
        description="Segar jernih ala MV musim panas Jepang & bandara Korea: biru-aqua cerah sparkling, hijau jadi mint pastel.",
        settings={
            "Exposure2012": 0.22,
            "Contrast2012": 6,
            "Highlights2012": -34,
            "Shadows2012": 24,
            "Whites2012": 12,
            "Blacks2012": -8,
            "Clarity2012": 4,
            "Texture": -2,
            "Dehaze": 6,
            "Vibrance": 22,
            "Saturation": -4,
            "ToneCurvePV2012": [0, 0, 64, 62, 128, 134, 192, 202, 255, 255],
            "HueAdjustmentRed": 2,
            "SaturationAdjustmentRed": -8,
            "SaturationAdjustmentOrange": -8,
            "LuminanceAdjustmentOrange": 20,
            "HueAdjustmentYellow": -8,
            "SaturationAdjustmentYellow": -24,
            "HueAdjustmentGreen": 45,
            "SaturationAdjustmentGreen": -28,
            "LuminanceAdjustmentGreen": 14,
            "HueAdjustmentAqua": -10,
            "SaturationAdjustmentAqua": 28,
            "LuminanceAdjustmentAqua": 10,
            "HueAdjustmentBlue": -14,
            "SaturationAdjustmentBlue": 18,
            "SplitToningShadowHue": 200,
            "SplitToningShadowSaturation": 14,
            "SplitToningHighlightHue": 195,
            "SplitToningHighlightSaturation": 8,
            "ColorGradeBlending": 58,
            "SplitToningBalance": -10,
            "RedHue": 3,
            "RedSaturation": -18,
            "BlueHue": -16,
            "BlueSaturation": 22,
        },
        adapt=PresetAdaptConfig(
            target_median_l=54.0,
            highlight_headroom=92.0,
            led_cast_sensitivity=0.45,
            wb_temp_offset=-240,
            wb_tint_offset=-2,
            max_low_light_ev=0.55,
            shadow_lift_cap=36,
        ),
    ),
    IdolPreset(
        id="golden_festival",
        name="Golden Hour Festival (Amber Sunset Cinema)",
        category="daylight_event",
        category_label="Daylight & Event",
        lighting_tag="Festival Outdoor / Sore Keemasan",
        description="Sangat hangat keemasan ala film sunset: highlight amber-emas kaya, shadow teal-slate sinematik, dedaunan olive.",
        settings={
            "Exposure2012": 0.10,
            "Contrast2012": 4,
            "Highlights2012": -42,
            "Shadows2012": 22,
            "Whites2012": -6,
            "Blacks2012": 6,
            "Clarity2012": -6,
            "Texture": -4,
            "Dehaze": 4,
            "Vibrance": 18,
            "Saturation": -2,
            "ToneCurvePV2012": [0, 12, 64, 64, 128, 134, 192, 202, 255, 248],
            "ToneCurvePV2012Red": [0, 6, 64, 68, 128, 138, 192, 204, 255, 255],
            "ToneCurvePV2012Blue": [0, 4, 64, 62, 128, 120, 192, 180, 255, 236],
            "HueAdjustmentOrange": -2,
            "SaturationAdjustmentOrange": -6,
            "LuminanceAdjustmentOrange": 18,
            "HueAdjustmentYellow": -22,
            "SaturationAdjustmentYellow": -16,
            "HueAdjustmentGreen": -38,
            "SaturationAdjustmentGreen": -44,
            "LuminanceAdjustmentGreen": -10,
            "HueAdjustmentBlue": -18,
            "SaturationAdjustmentBlue": -20,
            "SplitToningShadowHue": 202,
            "SplitToningShadowSaturation": 22,
            "SplitToningHighlightHue": 42,
            "SplitToningHighlightSaturation": 30,
            "ColorGradeBlending": 66,
            "SplitToningBalance": 18,
            "RedHue": 5,
            "RedSaturation": -12,
            "BlueHue": -20,
            "BlueSaturation": 24,
            "GrainAmount": 16,
            "GrainSize": 28,
            "GrainFrequency": 50,
            "PostCropVignetteAmount": -12,
            "PostCropVignetteMidpoint": 48,
            "PostCropVignetteFeather": 72,
        },
        adapt=PresetAdaptConfig(
            target_median_l=50.0,
            highlight_headroom=90.0,
            led_cast_sensitivity=0.40,
            wb_temp_offset=560,
            wb_tint_offset=4,
            max_low_light_ev=0.50,
            shadow_lift_cap=36,
        ),
    ),
    IdolPreset(
        id="twoshot_flash_clean",
        name="2-Shot / Direct Flash Clean (Editorial Y2K Flash)",
        category="daylight_event",
        category_label="Daylight & Event",
        lighting_tag="2-Shot / Meet & Greet / Direct Flash",
        description="Gaya editorial Y2K direct-flash bersih: redam kilap & kemerahan flash keras, tone perak-dingin sleek, kulit halus.",
        settings={
            "Exposure2012": -0.10,
            "Contrast2012": -8,
            "Highlights2012": -58,
            "Shadows2012": 32,
            "Whites2012": -24,
            "Blacks2012": -10,
            "Clarity2012": -12,
            "Texture": -14,
            "Vibrance": 4,
            "Saturation": -16,
            "ToneCurvePV2012": [0, 4, 64, 66, 128, 128, 192, 186, 255, 240],
            "HueAdjustmentRed": 5,
            "HueAdjustmentOrange": -2,
            "SaturationAdjustmentRed": -14,
            "SaturationAdjustmentOrange": -16,
            "LuminanceAdjustmentOrange": 16,
            "SaturationAdjustmentYellow": -24,
            "SaturationAdjustmentGreen": -22,
            "SplitToningShadowHue": 210,
            "SplitToningShadowSaturation": 16,
            "SplitToningHighlightHue": 215,
            "SplitToningHighlightSaturation": 6,
            "ColorGradeBlending": 60,
            "SplitToningBalance": -15,
            "RedHue": 4,
            "RedSaturation": -28,
            "BlueHue": -12,
            "BlueSaturation": 18,
            "GrainAmount": 10,
            "GrainSize": 22,
            "GrainFrequency": 50,
            "PostCropVignetteAmount": -14,
            "PostCropVignetteMidpoint": 50,
            "PostCropVignetteFeather": 75,
        },
        adapt=PresetAdaptConfig(
            target_median_l=48.0,
            highlight_headroom=85.0,
            led_cast_sensitivity=0.55,
            wb_temp_offset=-220,
            wb_tint_offset=-4,
            max_low_light_ev=0.45,
            shadow_lift_cap=38,
        ),
    ),
    IdolPreset(
        id="backstage_mixed_matte",
        name="Backstage Candid Matte (Kodak Film Warm Matte)",
        category="daylight_event",
        category_label="Daylight & Event",
        lighting_tag="Mall / Van / Backstage Lampu Campur",
        description="Gaya film analog hangat dokumenter: netralkan neon hijau mall/van, matte faded klasik, kulit creamy & grain film.",
        settings={
            "Exposure2012": 0.18,
            "Contrast2012": -10,
            "Highlights2012": -46,
            "Shadows2012": 30,
            "Whites2012": -14,
            "Blacks2012": 14,
            "Clarity2012": -10,
            "Texture": -6,
            "Dehaze": 2,
            "Vibrance": 10,
            "Saturation": -12,
            "ToneCurvePV2012": [0, 18, 64, 72, 128, 134, 192, 194, 255, 242],
            "ToneCurvePV2012Red": [0, 4, 128, 132, 255, 250],
            "ToneCurvePV2012Green": [0, 0, 128, 125, 255, 246],
            "ToneCurvePV2012Blue": [0, 6, 128, 124, 255, 238],
            "HueAdjustmentRed": 4,
            "HueAdjustmentOrange": -2,
            "SaturationAdjustmentRed": -8,
            "SaturationAdjustmentOrange": -8,
            "LuminanceAdjustmentOrange": 22,
            "HueAdjustmentYellow": -14,
            "SaturationAdjustmentYellow": -26,
            "HueAdjustmentGreen": 28,
            "SaturationAdjustmentGreen": -42,
            "HueAdjustmentAqua": -10,
            "SaturationAdjustmentAqua": -22,
            "SplitToningShadowHue": 192,
            "SplitToningShadowSaturation": 16,
            "ColorGradeMidtoneHue": 36,
            "ColorGradeMidtoneSat": 14,
            "SplitToningHighlightHue": 38,
            "SplitToningHighlightSaturation": 16,
            "ColorGradeBlending": 70,
            "SplitToningBalance": 10,
            "RedHue": 6,
            "RedSaturation": -16,
            "GreenHue": 12,
            "GreenSaturation": -14,
            "BlueHue": -16,
            "BlueSaturation": 22,
            "ShadowTint": 6,
            "GrainAmount": 18,
            "GrainSize": 32,
            "GrainFrequency": 45,
        },
        adapt=PresetAdaptConfig(
            target_median_l=50.0,
            highlight_headroom=88.0,
            led_cast_sensitivity=0.90,
            wb_temp_offset=320,
            wb_tint_offset=10,
            max_low_light_ev=0.55,
            shadow_lift_cap=40,
        ),
    ),
)

IDOL_PRESETS: dict[str, IdolPreset] = {p.id: p for p in _IDOL_PRESETS_LIST}


def list_idol_presets(category: str | None = None) -> list[IdolPreset]:
    """Return ordered list of Idol presets, optionally filtered by category."""
    if not category or category == "all":
        return list(_IDOL_PRESETS_LIST)
    return [p for p in _IDOL_PRESETS_LIST if p.category == category]


def get_idol_preset(preset_id: str) -> IdolPreset:
    """Look up a built-in Idol preset by id, raising ValueError if unknown."""
    key = str(preset_id or "").strip().lower()
    preset = IDOL_PRESETS.get(key)
    if preset is None:
        valid = ", ".join(IDOL_PRESETS.keys())
        raise ValueError(f"Preset Idol tidak dikenal: {preset_id!r}. Pilihan: {valid}")
    return preset


def validate_all_idol_presets() -> list[str]:
    """Validate every slider in all built-in Idol presets against `PARAM_SPECS`."""
    errors: list[str] = []
    for preset in _IDOL_PRESETS_LIST:
        for key, val in preset.settings.items():
            spec = PARAM_SPECS.get(key)
            if spec is None:
                errors.append(f"{preset.id}: unknown key '{key}'")
                continue
            if spec.kind == "curve":
                clean = sanitize_curve(val)
                if len(clean) < 4:
                    errors.append(f"{preset.id}: invalid curve '{key}'")
            elif spec.kind in ("int", "float", "hue"):
                num = float(val)
                if spec.safe_min is not None and num < spec.safe_min:
                    errors.append(f"{preset.id}: {key}={num} < safe_min {spec.safe_min}")
                if spec.safe_max is not None and num > spec.safe_max:
                    errors.append(f"{preset.id}: {key}={num} > safe_max {spec.safe_max}")
    return errors


# ---------------------------------------------------------------------------
# Phase 5B-4: Composable Quick Effect Modifiers (for BOTH Preset & Reference)
# ---------------------------------------------------------------------------
def _add_delta(settings: dict[str, Any], key: str, delta: float, lo: float | None = None, hi: float | None = None) -> None:
    spec = PARAM_SPECS[key]
    cur = float(settings.get(key, spec.default))
    nxt = cur + delta
    if lo is not None:
        nxt = max(lo, nxt)
    if hi is not None:
        nxt = min(hi, nxt)
    if spec.kind == "int":
        settings[key] = int(round(nxt))
    else:
        settings[key] = round(nxt, spec.precision)


def _apply_matte_black_lift_to_curve(settings: dict[str, Any], target_black_y: int) -> None:
    """Lift tone-curve black floor y(0) smoothly to at least `target_black_y` while staying monotonic."""
    raw = settings.get("ToneCurvePV2012", list(config.TONE_DEFAULT_CURVE))
    clean = sanitize_curve(raw)
    xs = clean[0::2]
    ys = clean[1::2]

    anchors = (0, 64, 128, 192, 255)

    def eval_curve(x: int) -> float:
        if x <= xs[0]:
            return float(ys[0])
        if x >= xs[-1]:
            return float(ys[-1])
        for i in range(len(xs) - 1):
            if xs[i] <= x <= xs[i + 1]:
                t = (x - xs[i]) / max(1, xs[i + 1] - xs[i])
                return ys[i] + t * (ys[i + 1] - ys[i])
        return float(x)

    cur_y0 = eval_curve(0)
    lift_needed = max(0.0, float(target_black_y) - cur_y0)
    if lift_needed < 0.5 and clean != list(config.TONE_DEFAULT_CURVE):
        return

    new_flat: list[int] = []
    for x in anchors:
        y = eval_curve(x)
        if x == 0:
            y = max(y, float(target_black_y))
        elif x == 64:
            y = min(255.0, y + lift_needed * 0.35)
        elif x == 128:
            y = min(255.0, y + lift_needed * 0.10)
        new_flat.extend([x, int(round(y))])

    settings["ToneCurvePV2012"] = sanitize_curve(new_flat)
    settings["ToneCurveName2012"] = "Custom"
    settings["EnableToneCurve"] = True


def apply_quick_modifiers(
    raw_settings: dict[str, Any],
    options: config.AnalysisOptions,
    scene_info: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Compose the 4 Quick Effect Modifiers on top of raw settings BEFORE `finalize_settings()`."""
    out = dict(raw_settings)
    scene = scene_info or {}
    applied_log: dict[str, Any] = {
        "dreamy_glow": options.modifier_value("dreamy_glow"),
        "porcelain_skin": options.modifier_value("porcelain_skin"),
        "led_rescue": options.modifier_value("led_rescue"),
        "led_rescue_triggered": False,
        "matte_fade": options.modifier_value("matte_fade"),
    }

    # 1. Dreamy Glow / Softness
    glow = applied_log["dreamy_glow"]
    if glow == "soft":
        _add_delta(out, "Clarity2012", -12, lo=-40, hi=45)
        _add_delta(out, "Texture", -4, lo=-25, hi=35)
    elif glow == "strong":
        _add_delta(out, "Clarity2012", -26, lo=-45, hi=45)
        _add_delta(out, "Texture", -10, lo=-30, hi=35)

    # 2. Porcelain Skin Boost
    porcelain = applied_log["porcelain_skin"]
    if porcelain == "natural":
        _add_delta(out, "RedSaturation", -12, lo=-40, hi=40)
        _add_delta(out, "BlueSaturation", 10, lo=-40, hi=40)
        _add_delta(out, "LuminanceAdjustmentOrange", 12, lo=-15, hi=30)
        out["EnableCalibration"] = True
    elif porcelain == "homma":
        _add_delta(out, "RedSaturation", -24, lo=-42, hi=40)
        _add_delta(out, "BlueHue", -12, lo=-30, hi=30)
        _add_delta(out, "BlueSaturation", 20, lo=-40, hi=40)
        _add_delta(out, "LuminanceAdjustmentOrange", 24, lo=-15, hi=30)
        _add_delta(out, "SaturationAdjustmentOrange", -10, lo=-20, hi=15)
        out["EnableCalibration"] = True

    # 3. Low-Light LED Rescue
    led_mode = applied_log["led_rescue"]
    is_low_light = bool(scene.get("is_low_light", False))
    led_cast = str(scene.get("led_cast_type", "neutral"))
    should_rescue = (led_mode == "force") or (led_mode == "auto" and (is_low_light or led_cast != "neutral"))

    if should_rescue:
        applied_log["led_rescue_triggered"] = True
        _add_delta(out, "Highlights2012", -18, lo=-60, hi=60)
        _add_delta(out, "Dehaze", 6, lo=-30, hi=25)
        cur_grain = int(round(float(out.get("GrainAmount", 0))))
        out["GrainAmount"] = min(30, max(cur_grain, 10))
        out.setdefault("GrainSize", 25)
        out.setdefault("GrainFrequency", 50)

        if led_cast == "blue_purple_led":
            _add_delta(out, "SaturationAdjustmentBlue", -18, lo=-55, hi=60)
            _add_delta(out, "SaturationAdjustmentPurple", -24, lo=-55, hi=60)
        elif led_cast == "magenta_red_led":
            _add_delta(out, "SaturationAdjustmentMagenta", -22, lo=-55, hi=60)
            _add_delta(out, "SaturationAdjustmentRed", -10, lo=-15, hi=15)
        elif led_cast == "green_fluorescent":
            _add_delta(out, "SaturationAdjustmentGreen", -20, lo=-55, hi=60)
            _add_delta(out, "SaturationAdjustmentYellow", -14, lo=-55, hi=60)
        elif led_cast == "warm_tungsten":
            _add_delta(out, "SaturationAdjustmentYellow", -18, lo=-55, hi=60)
        else:
            _add_delta(out, "SaturationAdjustmentBlue", -14, lo=-55, hi=60)
            _add_delta(out, "SaturationAdjustmentPurple", -18, lo=-55, hi=60)
            _add_delta(out, "SaturationAdjustmentMagenta", -14, lo=-55, hi=60)

    # 4. Matte Film Fade
    matte = applied_log["matte_fade"]
    if matte == "soft":
        _apply_matte_black_lift_to_curve(out, target_black_y=12)
    elif matte == "strong":
        _apply_matte_black_lift_to_curve(out, target_black_y=22)

    return out, applied_log
