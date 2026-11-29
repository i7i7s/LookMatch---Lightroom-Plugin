# Fase 5 (Cadangan): Idol Look Studio & Preset Adaptif Korea × JKT48 (v1.5)

Kamu adalah engineer computer vision & color scientist di project **LookMatch**, plugin Lightroom Classic untuk color grading foto RAW secara offline. Ini adalah **Fase 5 Cadangan** (alternatif dari `phase-5-ai-model.md` apabila model AI dinilai *no-go* / terlalu berat).

Di fase ini, LookMatch diperluas agar **sangat cocok untuk fotografi idol** (JKT48, AKB48, event teater, off-air malam, konser panggung LED, festival outdoor, backstage/mall, hingga 2-shot/fansign) dengan estetika yang diadaptasi dari **fansite Korea (*Korean Homma / K-pop fansite look*)** — bukan sekadar preset statis, melainkan **Preset Adaptif berbasis analisis pencahayaan foto target + modifier efek cepat + parameter `v2+` terverifikasi**.

---

## Baca dulu (wajib)
1. `PRD.md` §3, §6, §7, **§10** (kolom `v2+`), §11 (NFR-01, NFR-06 ≤ 80 MB), §12.
2. `docs/develop-params.md` (terutama §2B Presence, §2C RGB Curves, §2G Calibration, dan §4 catatan `LrDevelopController` / AI Denoise).
3. `docs/progress/phase-3.md` (temuan nyata user soal gaya *dreamy/pastel portrait*: `Clarity2012` negatif, *lifted matte blacks*, RGB curves, dan batas kulit asimetris) serta `docs/progress/phase-4.md`.
4. Skill `lookmatch-engine`, `raw-photo-lightroom-preset`, dan `adobe-plugin-development`.

---

## Ringkasan Riset Domain: Estetika Fansite Korea (*Homma*) × Kondisi Event Idol (JKT48)

### Masalah pencahayaan nyata di event idol Indonesia
1. **Teater / Panggung Low-Light / Off-Air Malam (ISO 3200–12800):** sorotan *spotlight* keras (baju putih/wajah mudah *clip*), bayangan gelap penuh noise, dan *LED color spill* (biru, ungu, magenta, merah, hijau) yang membuat kulit tampak lebam, kekuningan, atau kemerahan.
2. **Indoor Mall / Van / Backstage (Lampu Campur):** lampu neon/fluoresen kehijauan atau tungsten kuning bercampur latar luar yang *backlit* (seperti sampel `DSC00562.ARW`).
3. **Outdoor Festival / Siang–Sore Tropis:** kontras matahari keras dan dedaunan hijau tropis yang terlalu jenuh mencuri fokus dari subjek idol.
4. **2-Shot / Direct Flash / Meet & Greet:** cahaya flash langsung membuat kulit mengilap/kemerahan dan latar jatuh gelap secara tiba-tiba.

### Ciri teknis *Korean Homma / K-pop Fansite Color Grading* di Lightroom Classic
1. **Porcelain / "Glass Skin" via Calibration + HSL Asimetris:**
   - `RedSaturation` negatif (`-15..-35`) membuang kemerahan/gerah panggung; `RedHue` (`+1..+5`) menetralkan rona merah kusam.
   - `BlueHue` negatif (`-8..-20`) + `BlueSaturation` positif (`+12..+30`) mengembalikan kilau kulit yang bersih/creamy sekaligus membuat area putih terasa *crisp* ala editorial Korea.
   - **HSL Kulit Asimetris:** `HueAdjustmentOrange/Red` tetap ketat (`±12..15`) agar kulit tidak pernah bergeser ke hijau/ungu, tetapi **`LuminanceAdjustmentOrange` positif (`+12..+30`)** dan **`SaturationAdjustmentOrange` negatif (`-5..-20`)** dibuka agar efek kulit cerah merata tercapai tanpa overexpose.
2. **Dreamy / Ethereal Glow:**
   - `Clarity2012` negatif (`-10..-30`) dan `Texture` negatif ringan (`-5..-12`) untuk tekstur kulit lembut ala *diffusion filter*.
   - Kontras dasar lembut (`Contrast2012 -10..-25`), *highlight recovery* kuat (`Highlights2012 -30..-60`), dan *matte black lift* halus di `ToneCurvePV2012`.
3. **Taming LED & Latar Tropis:**
   - Desaturasi `Yellow` (`-15..-35`) & `Green` (`-20..-45`, geser Hue ke mint/aqua `+20..+45`) agar panggung kuning/rumput hijau tidak mendominasi.
   - Pada skenario konser LED, redam saturasi `Blue`/`Purple`/`Magenta` spill (`-15..-40`) sambil menjaga warna utama panggung tetap hidup.
4. **RGB Channel Curves & Low-Light Polish:**
   - `ToneCurvePV2012Red/Green/Blue` halus untuk nuansa *cool lavender milk*, *warm peach cream*, atau *filmic teal shadows*.
   - `Dehaze` ringan (`+4..+10`) untuk menembus asap panggung (*haze/smoke machine*), serta `GrainAmount` halus (`8..16`, `GrainSize 25`, `GrainFrequency 50`) untuk menyamarkan noise digital ISO tinggi menjadi tekstur editorial.

---

## Tugas

### 5B-1: Aktivasi Parameter `v2+` Terverifikasi & Perbaikan Batas Kulit
1. **Verifikasi tulis parameter `v2+` di Lightroom Classic** (gunakan/perluas `TestWrite.lua` jika ada key yang belum pernah diuji tulis balik di Fase 0):
   - Presence: `Clarity2012`, `Texture`, `Dehaze`.
   - RGB Curves: `ToneCurvePV2012Red`, `ToneCurvePV2012Green`, `ToneCurvePV2012Blue`.
   - Calibration: `EnableCalibration`, `ShadowTint`, `RedHue`, `RedSaturation`, `GreenHue`, `GreenSaturation`, `BlueHue`, `BlueSaturation`.
   - Effects detail: `PostCropVignetteMidpoint`, `PostCropVignetteFeather`, `GrainSize`, `GrainFrequency`.
   - Tambahkan ke `engine/lookmatch/params.py` (`PARAM_SPECS` + clamp aman) dan perbarui `simulator` (`simulate.py` / `diff_sim.py` untuk subset yang relevan seperti RGB curves & Clarity proxy) serta `preset.py` (agar ekspor `.xmp` ikut membawa parameter `v2+`).
2. **Proteksi Kulit Asimetris (Idol Skin Guard):**
   - Pertahankan batas ketat `±15` untuk `HueAdjustmentOrange/Red` (dan `SaturationAdjustmentOrange/Red` positif), tetapi izinkan **`LuminanceAdjustmentOrange` hingga `+30`** dan **`SaturationAdjustmentOrange` negatif hingga `-20`** saat mode proteksi kulit aktif.
   - Tambahkan estimasi `Clarity2012` (berbasis perbedaan energi mid-frequency / local contrast antara referensi dan target) dan estimasi residual `ToneCurvePV2012Red/Green/Blue` secara opsional pada mode **Referensi Foto** agar gaya *dreamy pastel Korea* dari referensi internet ikut tertangkap.

### 5B-2: Katalog Built-in Preset Idol (Korea × JKT48) — Terstruktur & Tervalidasi
3. Buat modul katalog preset terstruktur di engine (mis. `engine/lookmatch/idol_presets.py` atau file JSON terverifikasi yang dibundel di engine) berisi **9–10 Look Idol terkurasi** dalam **3 kategori skenario**:
   - **Low-Light & Panggung (Teater / Konser / Off-Air Malam):**
     1. `seoul_stage_clean` — *Seoul Stage Clean (Low-Light LED Rescue)*: meredam spill LED biru/ungu/merah, highlight recovery kuat, kulit cerah bersih, `Dehaze +8`, grain halus penyamar ISO tinggi.
     2. `theater_soft_glow` — *Theater Soft Glow (Dark Venue)*: khusus panggung gelap/teater kontras tinggi, menyelamatkan baju putih/seifuku, bayangan *clean cool teal*, kulit lembut tidak kekuningan.
     3. `neon_stage_pop` — *Neon Stage Pop (Concert Vibrant)*: menjaga warna lightstick/panggung neon tetap hidup dengan pemisahan kulit hangat bersih dan vignette panggung lembut.
   - **Korean Homma / Pastel & Dreamy (Fansite Signature):**
     4. `homma_porcelain` — *Homma Porcelain Dream (Milky Pastel)*: khas fansite Korea (`Clarity2012 -20`, `Texture -8`, `RedSaturation -24`, `BlueHue -14`, `BlueSaturation +20`, `Orange Lum +24`, matte black lift lembut).
     5. `peach_blossom_airy` — *Peach Blossom Airy (Warm Soft Idol)*: nuansa *peach-pink* hangat cerah untuk fansign/indoor terang, meredam kuning kusam.
     6. `lavender_milk` — *Lavender Milk (Cool Fairy Pastel)*: pastel dingin ungu-biru lembut ala editorial *dreamy* Korea dengan kurva Blue/Red halus.
   - **Daylight, Indoor & Event (Festival / Arrival / Backstage / 2-Shot):**
     7. `airport_clean` — *Airport Clean Natural (Daylight Editorial)*: jernih natural ala foto bandara Korea, hijau tropis diredam ke *mint pastel*, tanpa kabut berlebih.
     8. `golden_festival` — *Golden Hour Festival (Outdoor Sore)*: cahaya sore hangat + filmic shadow lembut untuk konser/festival outdoor.
     9. `twoshot_flash_clean` — *2-Shot / Direct Flash Clean*: melembutkan kontras *direct flash* keras, menurunkan kilap/kemerahan wajah, menstabilkan shadow latar.
     10. `backstage_mixed_matte` — *Backstage Candid Matte (Mixed Fluorescent)*: menetralkan lampu neon/fluoresen kehijauan di mall/lorong/van (kasus seperti `DSC00562.ARW`).
4. Setiap preset wajib memiliki metadata: `id`, `name`, `category`, `lighting_tag`, `description` (Bahasa Indonesia singkat), daftar slider tervalidasi terhadap `PARAM_SPECS`, dan konfigurasi **adaptasi otomatis** (target median luminance, highlight headroom, LED cast sensitivity).

### 5B-3: Auto-Adaptasi Pencahayaan Target (Scene-Aware Preset Engine)
5. Buat modul `engine/lookmatch/scene_adapt.py` + subcommand CLI baru `lookmatch apply-preset` (dan opsi modifier pada `analyze`):
   - **Deteksi Kondisi Foto Target otomatis:**
     - `is_low_light` (median `L* < 32` atau rasio shadow `> 55%`)
     - `has_highlight_clip` (persentil ke-98 `L* > 92`, mis. spotlight panggung / backlit)
     - `led_cast_type` (deteksi dominasi cast ekstrem: `blue_purple_led`, `magenta_red_led`, `green_fluorescent`, `warm_tungsten`, atau `neutral`)
     - `skin_fraction` (deteksi kulit YCrCb yang sudah ada)
   - **Adaptasi cerdas (bukan tempel mentah):**
     - Menyesuaikan `Exposure2012`, `Highlights2012`, `Shadows2012` terhadap kondisi target agar preset *Homma Porcelain* tetap aman dipakai pada foto *low-light* (tidak *blown-out* dan tidak mengangkat noise secara brutal).
     - Jika `led_cast_type` terdeteksi dan mode adaptasi aktif, otomatis menambahkan koreksi WB ringan + peredaman saturasi band HSL LED terkait sambil menjaga kulit tetap natural.
     - Melaporkan hasil deteksi scene ke `result.json` (`meta.scene`: kondisi terdeteksi + koreksi adaptif yang dilakukan) agar transparan di Dialog Laporan (FR-16).

### 5B-4: Quick Effect Modifiers (Kompatibel untuk Mode Preset & Mode Referensi)
6. Tambahkan 4 modifier efek cepat yang dapat dikombinasikan di atas **Preset Idol** maupun **Foto Referensi** (dan disimulasikan di Preview US-09!):
   - **Dreamy Glow / Softness:** `Off` / `Halus` (`Clarity -12, Texture -4`) / `Kuat` (`Clarity -26, Texture -10`)
   - **Porcelain Skin Boost:** `Off` / `Natural` (`RedSat -12, BlueSat +10, OrangeLum +12`) / `Homma` (`RedSat -24, BlueHue -12, BlueSat +20, OrangeLum +24, OrangeSat -10`)
   - **Low-Light LED Rescue:** `Off` / `Otomatis` (hanya aktif jika scene detector menemukan low-light / LED cast) / `Paksa Aktif` (highlight recovery + redam spill LED + `Dehaze +6` + `GrainAmount 10`)
   - **Matte Film Fade:** `Off` / `Halus` (*black lift* `y(0)=12`) / `Kuat` (*black lift* `y(0)=22`)
   - Semua modifier dikomposisikan sebelum `finalize_settings()` sehingga tetap menghormati slider **Kekuatan (0–100%)**, **Grup Slider aktif**, **clamp aman**, dan **1× Undo**.

### 5B-5: Integrasi UI Plugin (`Dialog.lua`, `Engine.lua`, `LookMatch.lua`, `Report.lua`)
7. **Mode Sumber di Tab Utama `Dialog.lua` (tetap ringkas, tanpa dialog melar):**
   - Pilihan mode: **`Dari Foto Referensi`** *(fitur v1.0 utuh)* vs **`Preset Idol (Korea × JKT48)`**.
   - Saat memilih **Preset Idol**: dropdown **Kategori** (`Semua`, `Low-Light & Panggung`, `Korean Homma Pastel`, `Daylight & Event`) + dropdown **Preset** + deskripsi singkat 1 baris + centang **Auto-Adaptasi Pencahayaan Target** (default ON).
   - Panel kompak **Efek Cepat Idol** (4 dropdown ringan: *Dreamy Glow*, *Porcelain Skin*, *Low-Light LED Rescue*, *Matte Fade* — default `Off` / `Otomatis` sesuai mode) yang bisa dipakai baik saat mode Preset maupun saat mode Referensi!
   - Tombol **Perbarui Preview** (US-09) bekerja untuk kedua mode (menampilkan `Sebelum | Sesudah` untuk Preset Idol, atau `Referensi | Sebelum | Sesudah` untuk Foto Referensi, tetap dengan pola path bergantian `sim_preview_0/1.jpg`).
   - Tombol/opsi **Simpan juga sebagai Preset (.xmp)** (FR-14) tetap bekerja penuh untuk menyimpan kombinasi Preset Adaptif + Efek Cepat ke panel Presets Lightroom Classic.
   - *(Opsional terpisah — jangan campur ke batch cepat)*: tambahkan catatan/bantuan di tab Lanjutan untuk **AI Denoise bawaan Lightroom** pada foto ISO tinggi (karena `LrDevelopController.setEnhance("denoise", ...)` berjalan di GPU per foto aktif).
8. **Evaluasi & Uji Kualitas:**
   - Tambahkan unit test baru di `engine/tests/test_idol_presets_and_scene.py` (validasi seluruh 10 preset terhadap `PARAM_SPECS`, validasi ekspor `.xmp` tiap preset, uji deteksi scene low-light / backlit / LED cast, uji komposisi modifier + kekuatan + clamp kulit asimetris).
   - Buat contact sheet perbandingan visual seluruh 10 preset idol pada foto target nyata (`tests/fixtures/pairs/pair-01/target.jpg` / foto konser/low-light user) di `tests/output/idol_presets_grid.jpg`.
   - Rebuild `lookmatch.exe` (`onedir`) dan pastikan ukuran tetap **≤ 80 MB** dan waktu `apply-preset` **≤ 3 detik** per foto.

---

## Batasan
- **Jangan membundel PyTorch atau ONNX** — jaga ukuran engine tetap **≤ 80 MB** (NFR-06, target ~64–68 MB) dan 100% offline (NFR-02).
- **Jangan merusak fitur v1.0** (Mode Foto Referensi + Optimizer SWD + Closed-Loop FR-15 + Batch + XMP Shortcut harus tetap lulus seluruh 51 test yang ada).
- Semua parameter `v2+` wajib cocok persis dengan key terverifikasi di `docs/develop-params.md` dan **dilarang** menyentuh key non-tujuan (Crop, Lens, Profile, Sharpening, Local/AI Masks).
- Tetap jujur memisahkan validasi otomatis/binary/simulasi dengan verifikasi visual langsung di Lightroom Classic.

---

## Kriteria selesai
- [ ] Seluruh parameter `v2+` (`Clarity2012`, `Texture`, `Dehaze`, RGB curves, `Calibration`) tervalidasi di `PARAM_SPECS`, simulator, dan ekspor `.xmp`.
- [ ] 10 Preset Idol (Low-Light/Panggung, Korean Homma Pastel, Daylight/Event) tersedia di engine & UI dengan Auto-Adaptasi Pencahayaan + 4 Quick Effect Modifiers.
- [ ] Contact sheet `tests/output/idol_presets_grid.jpg` menunjukkan 10 look yang berbeda jelas, kulit tetap natural (*porcelain/healthy*, 0 kasus kulit hijau/lebam), dan aman di foto low-light.
- [ ] Seluruh unit test (51 lama + test baru Fase 5B) dan audit Lua lulus; ukuran `lookmatch.exe` **≤ 80 MB**; durasi `apply-preset` **≤ 3 detik/foto** di binary E2E.
- [ ] Diuji langsung oleh user di Lightroom Classic pada foto idol (low-light panggung / indoor / outdoor) dengan skor subjektif rata-rata **≥ 4,0 / 5**.

---

## Serah-terima
Tulis `docs/progress/phase-5.md` (catat bahwa proyek memilih jalur **Fase 5 Cadangan: Idol Look Studio & Preset Adaptif** dibanding Model AI, daftar lengkap 10 preset & parameter `v2+`, hasil uji otomatis/E2E, dan hasil uji user di Lightroom Classic), perbarui `docs/user-guide.md`, dan naikkan versi ke **`v1.5`** (siap lanjut ke `phase-6-distribution.md`).
