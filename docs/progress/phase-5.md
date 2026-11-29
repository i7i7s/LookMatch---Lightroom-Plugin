# Laporan Serah-Terima — Fase 5 (Cadangan): Idol Look Studio & Preset Adaptif Korea × JKT48 (`v1.5`)

- **Tanggal:** 29 November 2026
- **Versi Plugin (`Info.lua`):** **`1.5`** (`major = 1, minor = 5, revision = 0, build = "v1.5"`, `engine/pyproject.toml`: `1.5.0`)
- **Target Lingkungan:** Adobe Lightroom Classic 12+ (diverifikasi terhadap spesifikasi SDK `15.5` / Process Version `15.4`, Windows)
- **Jalur yang Dipilih:** **Fase 5 Cadangan (`phase-5b-idol-presets.md`)** — setelah evaluasi **Fase 5A (Deep Preset Pretrained)** resmi diputuskan **NO-GO** (ukuran fp32 `1.071 MB` / INT8 `~270 MB` melanggar NFR-06, lisensi non-komersial tidak kompatibel MIT, serta tanpa peningkatan berarti terhadap `v1.0` pada pasangan gagal).
- **Status:** Implementasi engine + plugin Lua, seluruh 68 unit test, audit statis Lua, build binary `64.3 MB` ($\le 80\text{ MB}$), E2E binary (`0.57 s/foto`), dan inspeksi visual contact sheet `idol_presets_grid.jpg` **lulus ✅** — siap untuk **verifikasi langsung user di Lightroom Classic** sebelum masuk **Fase 6 (Distribusi)**.

---

## 1. Konteks Keputusan: Kenapa Memilih Fase 5 Cadangan (`v1.5`) Dibanding Model AI

| Evaluasi | Fase 5A: Deep Preset Pretrained (AI) | **Fase 5 Cadangan: Idol Look Studio (`v1.5`)** |
|---|---|---|
| **Ukuran Engine (`onedir`)** | `~270 MB+` INT8 (+ `onnxruntime`) ❌ melanggar NFR-06 | **`64.3 MB`** (pure NumPy + Pillow, tanpa PyTorch/ONNX) ✅ |
| **Lisensi** | Non-komersial / riset saja (konflik MIT) ❌ | **100% MIT / offline lokal** ✅ |
| **Kecepatan per foto** | `~0.16 s` inferensi saja, tapi akurasi datar | **`0.57 s`** (`apply-preset` penuh), **`1.92 s`** (+ preview) ✅ |
| **Kesenjangan Visual Fase 3–4** | Tidak menebak `Clarity2012`, RGB curves, atau Calibration secara berarti | **Aktif penuh:** `Clarity2012`, `Texture`, `Dehaze`, RGB curves, `Calibration`, *Idol Skin Guard*, + 10 Preset Adaptif + 4 Efek Cepat ✅ |

*(Seluruh rincian hasil eksperimen no-go Fase 5A tetap tersimpan di `research/phase5/output/` dan ringkasan keputusannya tercatat di atas.)*

---

## 2. Apa yang Sudah Dibangun di `v1.5`

### A. Aktivasi Parameter `v2+` Terverifikasi & Idol Skin Guard (5B-1)
1. **Parameter `v2+` di `PARAM_SPECS` ([params.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/engine/lookmatch/params.py)), Simulator ([simulate.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/engine/lookmatch/simulate.py)), Ekspor `.xmp` ([preset.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/engine/lookmatch/preset.py)), dan Uji Tulis ([TestWrite.lua](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/plugin/LookMatch.lrdevplugin/TestWrite.lua)):**
   - **Presence (`tone` UI group):** `Clarity2012` (`[-45, +45]`), `Texture` (`[-35, +35]`), `Dehaze` (`[-30, +30]`).
   - **RGB Channel Curves (`tone` UI group):** `ToneCurvePV2012Red`, `ToneCurvePV2012Green`, `ToneCurvePV2012Blue` (kurva monoton `0..255`, otomatis menyetel `EnableToneCurve = true` dan `ToneCurveName2012 = "Custom"`).
   - **Camera Calibration (`color_grading` UI group):** `EnableCalibration`, `ShadowTint` (`[-25, +25]`), `RedHue`, `RedSaturation`, `GreenHue`, `GreenSaturation`, `BlueHue`, `BlueSaturation` (matriks primary linear-RGB ter-normalisasi baris di simulator sehingga abu-abu netral `R=G=B` tetap netral 100%).
   - **Effects Detail (`effects` UI group):** `PostCropVignetteMidpoint`, `PostCropVignetteFeather`, `GrainSize`, `GrainFrequency`.
   - Seluruh key non-tujuan (Crop, Lens, Profile, Sharpening, Local/AI Masks) tetap diblokir ketat.
2. **Proteksi Kulit Asimetris (*Idol Skin Guard*):**
   - Menjaga batas ketat **`±15`** untuk `HueAdjustmentOrange/Red`, `SaturationAdjustmentRed`, `LuminanceAdjustmentRed`, dan `SaturationAdjustmentOrange` positif.
   - Membuka batas asimetris **`LuminanceAdjustmentOrange` hingga `+30`** dan **`SaturationAdjustmentOrange` negatif hingga `-20`** saat `idol_skin_guard` aktif agar kulit cerah *porcelain* khas fansite Korea tercapai tanpa pernah menggeser rona kulit ke hijau/lebam.
3. **Estimator Opsional `v2+` di Mode Foto Referensi ([presence_rgb.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/engine/lookmatch/estimators/presence_rgb.py)):**
   - `estimate_clarity()` berbasis energi *mid-frequency* (DoG bandpass midtone) untuk menangkap nuansa *dreamy/soft diffusion* (`Clarity2012` negatif) dari foto referensi internet.
   - `estimate_rgb_curves_residual()` untuk menangkap split kurva channel R/G/B halus (*cool lavender*, *warm peach*, *filmic teal*).

### B. Katalog 10 Preset Idol Terkurasi Korea × JKT48 ([idol_presets.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/engine/lookmatch/idol_presets.py), 5B-2 — Revisi Anti-Monoton)

| # | ID Preset | Nama Tampilan | Kategori | Skenario Pencahayaan | Ciri Teknis Kunci (`v2+` & Kulit) |
|---|---|---|---|---|---|
| 1 | `seoul_stage_clean` | *Seoul Stage Clean (Icy Crisp LED Rescue)* | Low-Light & Panggung | Teater / Konser LED / Off-Air Malam | `Contrast +8`, `Dehaze +14`, `Clarity +6`, WB `-280 K`, `Highlights -52`, `Blue/Purple/Magenta Sat -26..-38`, shadow dingin `212°/18`, `Orange Lum +24` |
| 2 | `theater_soft_glow` | *Theater Soft Glow (Moody Dark Teal Stage)* | Low-Light & Panggung | Teater JKT48 / Panggung Gelap Dramatis | `Contrast +12`, `Blacks -14`, `Clarity -18`, bayangan **emerald-teal dalam** (`188°/28`, `ShadowTint -8`, kurva G/B), highlight gading `42°/16`, vignette `-22` |
| 3 | `neon_stage_pop` | *Neon Stage Pop (Cyber Concert Punch)* | Low-Light & Panggung | Konser Besar / Lightstick Neon | `Contrast +24`, `Blacks -18`, `Clarity +12`, `Dehaze +16`, `Vibrance +32`, `Aqua/Blue/Purple/Magenta +22..+30`, shadow `235°/26`, vignette `-26` |
| 4 | `homma_porcelain` | *Homma Porcelain Dream (High-Key Milky White)* | Korean Homma Pastel | Signature Fansite Korea / High-Key Glass Skin | `Exposure +0.48`, `Contrast -24`, `Shadows +44`, `Blacks +20`, `Clarity -26`, `Texture -10`, `RedSat -30`, `BlueHue -18 / BlueSat +28`, `Orange Lum +28`, matte `y(0)=22` |
| 5 | `peach_blossom_airy` | *Peach Blossom Airy (Sakura Warm Pink Glow)* | Korean Homma Pastel | Fansign / Spring Portrait / Warm Pastel | WB `+480 K / Tint +10`, highlight sakura `350°/24`, midtone coral `16°/12`, kurva Red `+10/+10` & Blue turun, `Clarity -22`, `Orange Lum +26` |
| 6 | `lavender_milk` | *Lavender Milk (Fairy Cool Lilac Pastel)* | Korean Homma Pastel | Editorial Dreamy / Fairy Cool Lilac | `Clarity -28`, matte `y(0)=20`, bayangan periwinkle/lilac `255°/28` + kurva Blue `+16` shadow, WB `-190 K`, kulit tetap *rosy porcelain* (`Orange Lum +26`) |
| 7 | `airport_clean` | *Airport Clean Natural (Japanese Summer Soda)* | Daylight & Event | Arrival / Bandara / Daylight Summer MV | `Contrast +6`, `Whites +12`, `Blacks -8`, `Vibrance +22`, WB `-240 K`, `Aqua Sat +28`, `Blue Sat +18`, hijau ke mint pastel (`Green Hue +45`) |
| 8 | `golden_festival` | *Golden Hour Festival (Amber Sunset Cinema)* | Daylight & Event | Festival Outdoor / Sore Keemasan | WB `+560 K`, highlight emas `42°/30`, shadow teal-slate `202°/22`, kurva Red naik + Blue roll-off `y(255)=236`, daun olive (`Green Hue -38, Sat -44`), `Grain 16` |
| 9 | `twoshot_flash_clean` | *2-Shot / Direct Flash Clean (Editorial Y2K Flash)* | Daylight & Event | 2-Shot / Meet & Greet / Direct Flash | `Exposure -0.10`, `Highlights -58`, `Whites -24`, `Texture -14`, `RedSat -28`, WB `-220 K`, tone perak-dingin `210°/16`, `Saturation -16` |
| 10 | `backstage_mixed_matte` | *Backstage Candid Matte (Kodak Film Warm Matte)* | Daylight & Event | Mall / Van / Backstage (`DSC00562.ARW`) | Netralkan neon hijau (`Tint +10`, `Green Sat -42`, `ShadowTint +6`), WB `+320 K`, matte faded `y(0)=18 / y(255)=242`, midtone hangat `36°/14`, `Grain 18` |

### C. Auto-Adaptasi Pencahayaan Target ([scene_adapt.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/engine/lookmatch/scene_adapt.py), 5B-3)
- Deteksi otomatis kondisi foto target: `is_low_light` (`median L* < 32` atau rasio shadow `> 55%`), `has_highlight_clip` (`p98 L* > 92`), `led_cast_type` (`blue_purple_led`, `magenta_red_led`, `green_fluorescent`, `warm_tungsten`, atau `neutral`) + `cast_strength`, serta `skin_fraction` (YCrCb).
- Adaptasi cerdas berbasis baseline foto (tidak menimpa Kelvin absolut): membatasi angkat Exposure & Shadow pada low-light agar noise ISO tinggi tidak meledak, memperkuat pemulihan `Highlights2012`/`Whites2012` saat spotlight/backlit, serta menetralkan spill LED lewat WB + HSL band terkait secara proporsional.
- Hasil deteksi dan catatan koreksi dilaporkan transparan di `result.json` (`meta.scene`) dan tampil di dialog Laporan (`Report.lua`, FR-16).

### D. 4 Quick Effect Modifiers & Integrasi UI Plugin (`v1.5`, 5B-4 & 5B-5)
- **4 Modifier Cepat** (berlaku untuk **Mode Preset Idol** maupun **Mode Foto Referensi**, dikomposisikan sebelum `finalize_settings()` sehingga menghormati Kekuatan, Grup Slider, clamp aman, dan 1× Undo):
  1. **Dreamy Glow:** `Off` / `Halus` (`Clarity -12, Texture -4`) / `Kuat` (`Clarity -26, Texture -10`)
  2. **Porcelain Skin:** `Off` / `Natural` (`RedSat -12, BlueSat +10, OrangeLum +12`) / `Homma` (`RedSat -24, BlueHue -12, BlueSat +20, OrangeLum +24, OrangeSat -10`)
  3. **LED Rescue:** `Off` / `Otomatis` (hanya menyala bila scene detector menemukan low-light/LED cast) / `Paksa Aktif` (`Highlights -18`, `Dehaze +6`, `GrainAmount >= 10` + redam spill LED)
  4. **Matte Fade:** `Off` / `Halus` (*black lift* `y(0)=12`) / `Kuat` (*black lift* `y(0)=22`)
- **UI Plugin ([Dialog.lua](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/plugin/LookMatch.lrdevplugin/Dialog.lua), [Engine.lua](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/plugin/LookMatch.lrdevplugin/Engine.lua), [LookMatch.lua](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/plugin/LookMatch.lrdevplugin/LookMatch.lua), [Report.lua](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/plugin/LookMatch.lrdevplugin/Report.lua)):**
  - Switcher mode sumber kompak di tab Utama (`Dari Foto Referensi` vs `Preset Idol (Korea x JKT48)`) memakai `place = 'overlapping'` agar dialog tidak melar dan tanpa ruang kosong.
  - Preview US-09 (`Perbarui Preview`) bekerja untuk kedua mode (`Sebelum | Sesudah` untuk Preset Idol, `Ref | Sebelum | Sesudah` untuk Foto Referensi) tetap dengan pola alternating path `sim_preview_0/1.jpg`.
  - Catatan panduan **AI Denoise bawaan Lightroom** untuk foto ISO tinggi diletakkan terpisah di tab **Lanjutan** (tidak dicampur ke batch cepat).

---

## 2.5 Revisi Fase 5 Lanjutan (Berdasarkan Tangkapan Layar & Uji Langsung User)

Masukan langsung dari user pada pengujian awal `v1.5` di Lightroom Classic Windows mengungkap dua masalah nyata yang langsung diperbaiki pada revisi ini:

1. **Bug UI Switcher Preset Idol di Windows (`Dialog.lua`):**
   - **Akar masalah:** Pada `LrView` Windows, kontainer `f:column { visible = ... }` yang ditumpuk dalam `place = 'overlapping'` tidak menyembunyikan kontainer pertama secara andal, sehingga panel *Foto Referensi* menutupi dropdown Kategori & Preset Idol. Selain itu, karakter `&` tunggal di label Windows terpotong sebagai *mnemonic* (`Tone  Presence`, `HSL  Saturasi`).
   - **Perbaikan:** Mengganti switcher *overlapping* dengan **3 tab native `f:tab_view`** (`Preset Idol (Korea x JKT48)` | `Foto Referensi` | `Lanjutan`), menambahkan tombol navigasi cepat **`<`** / **`>`** + checkbox **Auto-Preview** di tab Preset Idol, mengaktifkan default **Grain / Vignette ON** agar karakter penuh preset langsung terasa, dan mengganti seluruh `&` tunggal dengan `+` / `/` (termasuk di `Report.lua`).
2. **Perombakan 10 Preset Anti-Monoton (`idol_presets.py` & `scene_adapt.py`):**
   - **Akar masalah:** Pada versi awal, nilai kontras, WB, dan Split Toning antar-preset terlalu berdekatan, sementara `scene_adapt.py` menarik seluruh preset ke kisaran `L* = 48..56` sehingga terasa seragam saat diterapkan di Adobe Camera Raw.
   - **Perbaikan:** Memperlebar rentang karakter secara tegas (Kontras `-24..+24`, Clarity `-28..+12`, WB `-280..+560 K`, Color Grading `Sat 14..30`, kurva RGB ekspresif) dan mengubah `scene_adapt.py` agar hanya menyelamatkan kondisi teknis ekstrem (*low-light*, *spotlight clip*, *LED cast*) tanpa meratakan mood asli tiap preset.

---

## 3. Hasil Verifikasi Otomatis, Binary E2E & Inspeksi Visual Simulasi

| Pengujian | Level Validasi | Hasil | Rincian |
|---|---|---|---|
| Unit test lengkap (`pytest engine/tests -v`) | Unit / Integrasi / XMP | ✅ **68 / 68 lulus** (`26.51 s`) | Seluruh **51 test lama v1.0 lulus 100%** + **17 test baru** di [test_idol_presets_and_scene.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/engine/tests/test_idol_presets_and_scene.py) (termasuk guard anti-monoton: rentang Kontras ≥ 40, Clarity ≥ 35, WB ≥ 800 K) |
| Audit statis Lua 5.1 + paritas preset | Statis | ✅ **11 / 11 file lulus** | 0 isu syntax/block/bracket, tanpa `collectgarbage`/`LrHttp`/`LrSocket`, `Info.lua = 1.5 (v1.5)`, paritas 10/10 ID preset Lua ↔ Python |
| Build PyInstaller (`build_exe.py --mode onedir`) | Binary / NFR-06 | ✅ **`64.3 MB`** ($\le 80\text{ MB}$) | Tersinkron ke `plugin/LookMatch.lrdevplugin/bin/win/lookmatch.exe` (0 dependency PyTorch/ONNX) |
| Binary E2E `lookmatch.exe` (path berspasi) | Binary E2E / NFR-01 | ✅ **Lulus** | `list-presets`: `2.33 s` (cold); `apply-preset` (warm, 48 slider): **`0.42 s`** ($\le 3\text{ s}$); `apply-preset --compare-out`: **`1.69 s`** (`44.6 KB`); `export-preset`: **`0.25 s`** (`2931 B` XML valid); `analyze + v2 + mods`: **`2.56 s`** (`Clarity=-6`, 55 slider) |
| Contact sheet visual (`idol_presets_grid.jpg`) | Visual Simulasi | ✅ **Diperiksa** | [idol_presets_grid.jpg](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/tests/output/idol_presets_grid.jpg) — 10 look sangat berbeda karakter & mood pada `DSC00562.ARW`; seluruh kulit sehat & natural (`L* = 60.3–77.3`, `a* = +3.8..+17.2`, `b* = +10.3..+36.8`, **0 kasus kulit hijau/lebam**) |

---

## 4. Checklist Uji Langsung di Lightroom Classic (Verifikasi Visual & Runtime User)

Validasi di atas mencakup level *parser*, *generator*, *unit*, *binary E2E*, dan *simulasi*. Verifikasi **Lightroom import-level** dan **visual fidelity-level** perlu diuji langsung oleh user di Lightroom Classic:

- [ ] **Reload plugin ke `v1.5`:** Di *File > Plug-in Manager*, klik **Reload Plug-in** dan pastikan versi menampilkan **`1.5`**.
- [ ] **Verifikasi tulis balik parameter `v2+`:** Pilih 1 foto RAW, jalankan menu **File > Plug-in Extras > LookMatch Dev: Test Write**, pastikan dialog melaporkan seluruh nilai `Clarity2012`, `Texture`, `Dehaze`, `ShadowTint`, `Red/Green/Blue Hue/Sat`, dan `RGB Curves = OK`, lalu tekan **`Ctrl+Z` 1×** untuk memastikan batal bersih.
- [ ] **Uji Mode Preset Idol + Preview + Auto-Adaptasi:** Buka **LookMatch...**, pilih mode **`Preset Idol (Korea x JKT48)`**, coba minimal 3 kategori foto idol (panggung low-light/teater, indoor/backstage, outdoor/2-shot), klik **Perbarui Preview**, lalu klik **Terapkan** dan cek Laporan Slider & Deteksi Scene.
- [ ] **Uji Efek Cepat + Simpan Preset (`.xmp`):** Aktifkan kombinasi *Dreamy Glow* + *Porcelain Skin* + centang **Simpan juga sebagai Preset**, pastikan file `.xmp` terimpor bersih di panel **Presets > LookMatch** membawa parameter `v2+` (Clarity, Calibration, RGB Curves).
- [ ] **Uji Regresi Mode Foto Referensi (`v1.0`):** Pastikan mode **`Dari Foto Referensi`** + Optimizer SWD + Closed-Loop + 1× `Ctrl+Z` tetap berjalan normal.
- [ ] **Penilaian Subjektif (Target: rata-rata ≥ 4,0 / 5):**

| Skenario Foto Idol | Preset Idol yang Diuji | Skor (1–5) | Catatan Visual (Kulit, Highlight, Mood) |
|---|---|:---:|---|
| Teater / Panggung Low-Light / LED | `seoul_stage_clean` / `theater_soft_glow` | _ | _ |
| Indoor / Backstage / Fansign | `homma_porcelain` / `peach_blossom_airy` / `backstage_mixed_matte` | _ | _ |
| Outdoor / Festival / 2-Shot | `airport_clean` / `golden_festival` / `twoshot_flash_clean` | _ | _ |
| **Rata-rata** | — | **_** | *(Target ≥ 4,0 / 5)* |

---

## 5. Kesiapan Masuk Fase 6 (Distribusi)

Versi **`v1.5`** kini siap diuji user di Lightroom Classic dan dilanjutkan ke **`phase-6-distribution.md`** (build macOS, packaging rilis `.lrplugin`, installer/panduan rilis publik).
