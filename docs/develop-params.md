# Verified Lightroom Classic Develop Parameters (Phase 0)

Dokumen ini merupakan daftar nama parameter **resmi dan terverifikasi** dari `photo:getDevelopSettings()` dan `photo:applyDevelopSettings()` pada instalasi Lightroom Classic pengguna.

| Properti Lingkungan | Nilai Terverifikasi |
|---|---|
| **Lightroom Classic** | `15.5` (build `202607291506-b8869fa7`) |
| **OS** | Windows |
| **ProcessVersion** | `"15.4"` |
| **Foto Uji RAW** | `DSC00562.ARW` (`fileFormat = "RAW"`, `6192 × 4128 px`) |
| **Total Key Dikembalikan** | `173` parameter |
| **Foto Uji JPEG** | *Belum di-dump di Fase 0 (pengguna tidak menyimpan JPEG di katalog saat uji; catatan perbedaan WB non-RAW ditandai untuk diverifikasi saat dukungan target JPEG diuji di Fase 2/3).* |

---

## 1. Temuan Kritis & Koreksi Terhadap Asumsi Awal

1. **Color Grading Shadows & Highlights memakai key `SplitToning*` (bukan `ColorGradeShadowHue/Sat`!)**
   - Pada `TestWrite.lua`, kita mengirim `ColorGradeShadowHue = 200`, `ColorGradeShadowSat = 20`, `SplitToningShadowHue = 200`, `SplitToningShadowSaturation = 20`.
   - Hasil dump `getDevelopSettings()` menunjukkan bahwa **Lightroom Classic 15.5 hanya mengenal dan menyimpan**:
     - Shadows Hue/Sat: `SplitToningShadowHue`, `SplitToningShadowSaturation`
     - Highlights Hue/Sat: `SplitToningHighlightHue`, `SplitToningHighlightSaturation`
     - Balance: `SplitToningBalance`
   - Sementara untuk Luminance, Midtones, Global, dan Blending menggunakan prefix `ColorGrade*`:
     - `ColorGradeShadowLum`, `ColorGradeHighlightLum`
     - `ColorGradeMidtoneHue`, `ColorGradeMidtoneSat`, `ColorGradeMidtoneLum`
     - `ColorGradeGlobalHue`, `ColorGradeGlobalSat`, `ColorGradeGlobalLum`
     - `ColorGradeBlending`
   - **Implikasi untuk Engine (Fase 1):** Engine **WAJIB** memetakan Color Grading Shadows/Highlights/Balance ke key `SplitToning*` yang terverifikasi ini, bukan `ColorGradeShadowHue`/`ColorGradeShadowSat`/`ColorGradeBalance` seperti yang tertulis di draft PRD §10.

2. **Typo SDK lama TIDAK ada di LrC 15.5 `getDevelopSettings()`**
   - Di LrC 15.5, seluruh key HSL dan Parametric Tone Curve menggunakan ejaan yang **benar**:
     - `HueAdjustmentMagenta` (bukan `HueAdjustmentMagenha`)
     - `LuminanceAdjustmentAqua` (bukan `LuminanceAdjustmentAque`)
     - `ParametricLights` (bukan `Parametriclights`)
   - *Catatan:* Typo lama (`Magenha`, `Aque`) hanya muncul pada versi SDK lawas atau `LrDevelopPreset:getSetting()` yang legacy. Engine harus memakai ejaan standar di atas untuk `applyDevelopSettings()`.

3. **White Balance di RAW vs Non-RAW (JPEG)**
   - Pada file **RAW** (`DSC00562.ARW`), WB menggunakan:
     - `WhiteBalance`: `"As Shot"` (set ke `"Custom"` saat diubah secara eksplisit, atau biarkan LrC memindahkannya ke `"Custom"` saat `Temperature`/`Tint` ditulis)
     - `Temperature`: nilai Kelvin absolut (contoh terukur: `4400`)
     - `Tint`: nilai integer (`-150..150`, contoh terukur: `30`)
   - Pada file **JPEG / non-RAW**: belum ada dump langsung di Fase 0; secara konvensi Lightroom Classic, file non-RAW memakai `IncrementalTemperature` dan `IncrementalTint` (rentang `-100..100`) alih-alih Kelvin absolut. Engine & Lua harus memeriksa `fileFormat` (`"RAW"` / `"DNG"` vs `"JPG"` / `"TIFF"` / `"PNG"`) dan menverifikasi key WB non-RAW begitu ada sampel JPEG di katalog.

4. **Format `ToneCurvePV2012` dan `ToneCurveName2012`**
   - Format terverifikasi berupa **array 1D datar** berisi pasangan koordinat `[x1, y1, x2, y2, ...]` pada rentang `0..255`:
     - Default linear: `"ToneCurvePV2012": [ 0, 0, 255, 255 ]`
     - Default per channel: `ToneCurvePV2012Red`, `ToneCurvePV2012Green`, `ToneCurvePV2012Blue` masing-masing `[ 0, 0, 255, 255 ]`
   - Default nama kurva: `"ToneCurveName2012": "Linear"`. Saat engine menuliskan custom point curve, sertakan `"ToneCurveName2012": "Custom"` agar UI Develop panel menampilkan status *Custom* dengan benar.
   - Perhatikan bahwa di dalam tabel `Look.Parameters`, profil *Adobe Color* juga menyimpan kurva internal sendiri (`Look.Parameters.ToneCurvePV2012`). **Jangan** mengubah tabel `Look` secara langsung; cukup tulis `ToneCurvePV2012` di root `developSettings`.

5. **ProcessVersion & Enable Flags**
   - `ProcessVersion` saat ini bernilai string `"15.4"`.
   - Seluruh grup fitur memiliki flag boolean `Enable*` yang default-nya `true` (`EnableToneCurve`, `EnableColorAdjustments`, `EnableSplitToning`, `EnableEffects`, `EnableCalibration`, dll.). Jika suatu foto menonaktifkan salah satu panel, plugin dapat menyertakan flag `Enable* = true` sesuai grup yang diterapkan.

---

## 2. Tabel Parameter Terverifikasi yang Digunakan LookMatch

### A. Basic: Tone & White Balance
| Parameter SDK | Tipe | Default (RAW) | Rentang SDK | Target Fase | Catatan |
|---|---|---|---|---|---|
| `WhiteBalance` | string | `"As Shot"` | `"As Shot"`, `"Custom"`, dll. | v1 | Set `"Custom"` jika mengubah `Temperature`/`Tint` |
| `Temperature` | number | *sesuai foto* (`4400`) | `2000..50000` (Kelvin) | v1 | Khusus RAW/DNG. Untuk JPEG, cek `IncrementalTemperature` (`-100..100`) |
| `Tint` | number | *sesuai foto* (`30`) | `-150..150` | v1 | Khusus RAW/DNG. Untuk JPEG, cek `IncrementalTint` (`-100..100`) |
| `Exposure2012` | number | `0` | `-5.0..5.0` | v1 | Terverifikasi tulis `0.5` |
| `Contrast2012` | number | `0` | `-100..100` | v1 | Jangan pakai key lama `Contrast` (`25`) |
| `Highlights2012` | number | `0` | `-100..100` | v1 | Jangan pakai `HighlightRecovery` |
| `Shadows2012` | number | `0` | `-100..100` | v1 | Jangan pakai key lama `Shadows` (`5`) |
| `Whites2012` | number | `0` | `-100..100` | v1 | – |
| `Blacks2012` | number | `0` | `-100..100` | v1 | – |

### B. Presence
| Parameter SDK | Tipe | Default | Rentang SDK | Target Fase | Catatan |
|---|---|---|---|---|---|
| `Texture` | number | `0` | `-100..100` | v2+ | – |
| `Clarity2012` | number | `0` | `-100..100` | v2+ | Jangan pakai key lama `Clarity` |
| `Dehaze` | number | `0` | `-100..100` | v2+ | – |
| `Vibrance` | number | `0` | `-100..100` | v1 | – |
| `Saturation` | number | `0` | `-100..100` | v1 | – |

### C. Tone Curve (PV2012)
| Parameter SDK | Tipe | Default | Rentang SDK | Target Fase | Catatan |
|---|---|---|---|---|---|
| `EnableToneCurve` | boolean | `true` | `true`/`false` | v1 | Pastikan `true` saat menerapkan kurva |
| `ToneCurveName2012` | string | `"Linear"` | `"Linear"`, `"Medium Contrast"`, `"Strong Contrast"`, `"Custom"` | v1 | Set `"Custom"` saat mengirim `ToneCurvePV2012` kustom |
| `ToneCurvePV2012` | number[] | `[0, 0, 255, 255]` | pasangan `[x, y]` `0..255` | v1 | Monoton menaik, 5–7 titik |
| `ToneCurvePV2012Red` | number[] | `[0, 0, 255, 255]` | pasangan `[x, y]` `0..255` | v2+ | Channel R |
| `ToneCurvePV2012Green` | number[] | `[0, 0, 255, 255]` | pasangan `[x, y]` `0..255` | v2+ | Channel G |
| `ToneCurvePV2012Blue` | number[] | `[0, 0, 255, 255]` | pasangan `[x, y]` `0..255` | v2+ | Channel B |
| `CurveRefineSaturation` | number | `100` | `0..100` | v2+ | Kontrol saturasi saat kurva diubah |
| `ParametricShadows` | number | `0` | `-100..100` | opsional | – |
| `ParametricDarks` | number | `0` | `-100..100` | opsional | – |
| `ParametricLights` | number | `0` | `-100..100` | opsional | Huruf `L` besar terverifikasi |
| `ParametricHighlights` | number | `0` | `-100..100` | opsional | – |
| `ParametricShadowSplit` | number | `25` | `10..70` | opsional | – |
| `ParametricMidtoneSplit` | number | `50` | `20..80` | opsional | – |
| `ParametricHighlightSplit` | number | `75` | `30..90` | opsional | – |

### D. HSL / Color Mixer (8 Band Warna)
Seluruh 24 key HSL terverifikasi menggunakan ejaan standar tanpa typo (`Red`, `Orange`, `Yellow`, `Green`, `Aqua`, `Blue`, `Purple`, `Magenta`), default `0`, rentang `-100..100`:

| Grup | Parameter Terverifikasi | Default | Target Fase |
|---|---|---|---|
| **Enable** | `EnableColorAdjustments` | `true` | v1 |
| **Hue** | `HueAdjustmentRed`, `HueAdjustmentOrange`, `HueAdjustmentYellow`, `HueAdjustmentGreen`, `HueAdjustmentAqua`, `HueAdjustmentBlue`, `HueAdjustmentPurple`, `HueAdjustmentMagenta` | `0` | v1 |
| **Saturation** | `SaturationAdjustmentRed`, `SaturationAdjustmentOrange`, `SaturationAdjustmentYellow`, `SaturationAdjustmentGreen`, `SaturationAdjustmentAqua`, `SaturationAdjustmentBlue`, `SaturationAdjustmentPurple`, `SaturationAdjustmentMagenta` | `0` | v1 |
| **Luminance** | `LuminanceAdjustmentRed`, `LuminanceAdjustmentOrange`, `LuminanceAdjustmentYellow`, `LuminanceAdjustmentGreen`, `LuminanceAdjustmentAqua`, `LuminanceAdjustmentBlue`, `LuminanceAdjustmentPurple`, `LuminanceAdjustmentMagenta` | `0` | v1 |

### E. Color Grading (Terverifikasi Gabungan `SplitToning*` + `ColorGrade*`)
| Parameter SDK | Tipe | Default | Rentang SDK | Target Fase | Catatan |
|---|---|---|---|---|---|
| `EnableSplitToning` | boolean | `true` | `true`/`false` | v1 | Flag aktif untuk panel Color Grading |
| `SplitToningShadowHue` | number | `0` | `0..359` | v1 | **Terverifikasi tulis `200`** (menggantikan `ColorGradeShadowHue`) |
| `SplitToningShadowSaturation` | number | `0` | `0..100` | v1 | **Terverifikasi tulis `20`** (menggantikan `ColorGradeShadowSat`) |
| `ColorGradeShadowLum` | number | `0` | `-100..100` | v1 | Luminance Shadows |
| `ColorGradeMidtoneHue` | number | `0` | `0..359` | v1 | Hue Midtones |
| `ColorGradeMidtoneSat` | number | `0` | `0..100` | v1 | Saturation Midtones |
| `ColorGradeMidtoneLum` | number | `0` | `-100..100` | v1 | Luminance Midtones |
| `SplitToningHighlightHue` | number | `0` | `0..359` | v1 | Menggantikan `ColorGradeHighlightHue` |
| `SplitToningHighlightSaturation` | number | `0` | `0..100` | v1 | Menggantikan `ColorGradeHighlightSat` |
| `ColorGradeHighlightLum` | number | `0` | `-100..100` | v1 | Luminance Highlights |
| `ColorGradeGlobalHue` | number | `0` | `0..359` | v1 | Hue Global |
| `ColorGradeGlobalSat` | number | `0` | `0..100` | v1 | Saturation Global |
| `ColorGradeGlobalLum` | number | `0` | `-100..100` | v1 | Luminance Global |
| `ColorGradeBlending` | number | `50` | `0..100` | v1 | Blending Color Grading |
| `SplitToningBalance` | number | `0` | `-100..100` | v1 | Menggantikan `ColorGradeBalance` |

### F. Effects (P1)
| Parameter SDK | Tipe | Default | Rentang SDK | Target Fase |
|---|---|---|---|---|
| `EnableEffects` | boolean | `true` | `true`/`false` | P1 |
| `PostCropVignetteAmount` | number | `0` | `-100..100` | P1 |
| `PostCropVignetteMidpoint` | number | `50` | `0..100` | P1 |
| `PostCropVignetteFeather` | number | `50` | `0..100` | P1 |
| `PostCropVignetteRoundness` | number | `0` | `-100..100` | P1 |
| `PostCropVignetteStyle` | number | `1` | `1..3` | P1 |
| `PostCropVignetteHighlightContrast` | number | `0` | `0..100` | P1 |
| `GrainAmount` | number | `0` | `0..100` | P1 |
| `GrainSize` | number | `25` | `0..100` | P1 |
| `GrainFrequency` | number | `50` | `0..100` | P1 |

### G. Calibration (v2+)
| Parameter SDK | Tipe | Default | Rentang SDK | Target Fase |
|---|---|---|---|---|
| `EnableCalibration` | boolean | `true` | `true`/`false` | v2+ |
| `ShadowTint` | number | `0` | `-100..100` | v2+ |
| `RedHue` / `RedSaturation` | number | `0` | `-100..100` | v2+ |
| `GreenHue` / `GreenSaturation` | number | `0` | `-100..100` | v2+ |
| `BlueHue` / `BlueSaturation` | number | `0` | `-100..100` | v2+ |

---

## 3. Parameter yang Tidak Boleh Diubah LookMatch (Non-Tujuan)

Key berikut muncul di dump `getDevelopSettings()` tetapi **dilarang** disentuh oleh LookMatch (sesuai PRD §3 Non-Tujuan):
- Crop & Transform: `CropAngle`, `CropTop/Bottom/Left/Right`, `Perspective*`, `Upright*`, `orientation`
- Detail & Noise Reduction: `Sharpness`, `Sharpen*`, `LuminanceSmoothing`, `ColorNoiseReduction*`
- Lens Corrections & Blur: `LensProfile*`, `AutoLateralCA`, `Defringe*`, `VignetteAmount`, `LensBlur`
- Profile & HDR: `CameraProfile`, `Look`, `HDREditMode`, `HDRMaxValue`, `SDR*`
- Legacy PV2003/2010: `Exposure`, `Contrast`, `Brightness`, `FillLight`, `HighlightRecovery`, `Shadows`, `Clarity`
- Local/AI: `AILook`, `FilterList`, `RedEyeInfo`, `PointColors`, `EnableDistractionRemoval`, `EnableMaskGroupBasedCorrections`

---

## 4. Fitur AI Lightroom Classic 15.5 (`LrDevelopController` & Guard SDK 15.3)

Fitur AI di Lightroom Classic 15.5 **tidak** dikontrol lewat `photo:applyDevelopSettings()`, melainkan melalui `LrDevelopController` (foto aktif di modul Develop) dan helper status AI di `LrPhoto`/`LrCatalog` (sumber: LrC 15.3 SDK + dump nyata LrC 15.5 `dump_DSC00562.ARW.json`).

| Fitur AI | Kontrol via Plugin | API Resmi (`LrDevelopController` / `LrPhoto` / `LrCatalog`) | Key di `getDevelopSettings()` |
|---|---|---|---|
| **AI Denoise, Raw Details, Super Resolution** | ✅ Ya *(SDK 14.5 / 15.3)* | `setEnhance(param, bool, denoiseAmount)` (`param`: `"denoise"`, `"rawDetails"`, `"superRes"`; `denoiseAmount`: `1..100`), `changeDenoiseAmount(1..100)`, `getEnhancePanelState()`, `hasFilterWithName("enhance")`, `resetFilterWithName("enhance")` | Tidak ada slider langsung (`FilterList: []`) |
| **AI Masking** *(Subject, Sky, Background, Objects, People, Landscape)* | ✅ Ya *(SDK 11.0+)* | `createNewMask("aiSelection", subtype)`, `addToCurrentMask`, `subtractFromCurrentMask`, `intersectWithCurrentMask`, `deleteAllEmptyMasks` | `EnableMaskGroupBasedCorrections: true` (+ `MaskGroupBasedCorrections`) |
| **AI Lens Blur** | ✅ Ya *(SDK 13.3+)* | `setValue()` untuk `LensBlurActive`, `LensBlurAmount`, `LensBlurCatEye`, `LensBlurHighlightsBoost`, `LensBlurFocalRange`; `setLensBlurBokeh("Circle"\|"SoapBubble"\|"Blade"\|"Ring"\|"Anamorphic")` | `LensBlur: []` |
| **AI Distraction Removal** *(Reflection & People)* | ✅ Ya *(SDK 14.5+)* | `toggleReflectionRemoval()`, `changeReflectionRemovalAmount(-100..100)`, `changeReflectionRemovalQuality("preview"\|"standard"\|"best")`, `detectDistractingPeople()`, `applyRemovalOnDetectedDistractingPeople()`, `setSelectedSpotType(type, useGenAI)` | `EnableDistractionRemoval: true`, `FilterList: []` |
| **AI Look / Adaptive Presets** | ❌ Read-only | Tidak ada API publik untuk membuat AI Look baru | `AILook: []` |
| **Guard Status AI Background** | ✅ Ya *(SDK 13.3 / 15.3)* | `photo:isAvailableForEditing()`, `catalog:getPhotosAvailableForEditing(photos)`, `photo:needsUpdateAISettings()`, `photo:updateAISettings()`, `catalog:updateAISettings(photos)` | – |

### Catatan Arsitektur & Batasan untuk LookMatch
1. **Beda jalur dengan batch `applyDevelopSettings()`:** `LrDevelopController` hanya bekerja pada foto yang sedang aktif di modul Develop (butuh `LrApplicationView.switchToModule("develop")` dan jauh lebih lambat karena GPU), sehingga fitur seperti AI Denoise sebaiknya menjadi opsi terpisah/eksplisit (bukan bagian dari pipeline warna cepat v1).
2. **Guard wajib di Fase 2:** Sebelum memanggil `applyDevelopSettings()`, cek `photo:isAvailableForEditing()` (atau `catalog:getPhotosAvailableForEditing(photos)` saat batch) agar tidak gagal ketika foto sedang dikunci oleh proses AI Denoise/Enhance di background. Setelah apply, cek `photo:needsUpdateAISettings()` untuk menyegarkan AI Mask/Enhance yang sudah terpasang sebelumnya lewat `photo:updateAISettings()`.
3. **Keamanan XMP:** Allowlist `engine/lookmatch/params.py` otomatis membuang seluruh key AI (`AILook`, `FilterList`, `LensBlur`, `EnableDistractionRemoval`, `MaskGroupBasedCorrections`) sehingga tidak pernah tersalin dari JPEG referensi.
