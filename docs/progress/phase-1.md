# Laporan Serah-Terima — Fase 1: Prototipe Engine (Python CLI)

- **Tanggal:** 28 November 2026
- **Lingkungan Python:** CPython `3.11.18` di `engine/.venv` (`numpy`, `opencv-python-headless`, `scikit-image`, `pillow`, `scipy`, `pytest`)
- **Status:** Selesai ✅ — seluruh kriteria selesai Fase 1 terpenuhi (siap lanjut ke **Fase 2: MVP Plugin Lua**).

---

## 1. Arsitektur Engine (`engine/lookmatch/`)

```text
engine/
  pyproject.toml          # Paket Python 3.11 + CLI entrypoint `lookmatch`
  eval.py                 # Batch evaluasi pasangan + tabel metrik + grid perbandingan
  lookmatch/
    config.py             # Seluruh konstanta & threshold terpusat (tanpa magic number)
    params.py             # SATU tabel parameter terverifikasi LrC 15.5 + clamp aman + strength + skin limit
    io.py                 # Load EXIF-aware, resize 512px, sRGB<->Lab D65, mask clipping (1<=L<=99), trimmed mean
    xmp.py                # Deteksi & parse XMP `crs:` (FR-04/05), buang crop/geometri, set AlreadyApplied=false
    pipeline.py           # Orkestrasi v1 sekuensial residual (Tone -> WB -> Color Grading -> Sat/Vib -> HSL)
    simulate.py           # Renderer konsisten (linear gain, PCHIP curve, Lab WB/CG, HSV/Lab HSL) + strip `--compare`
    metrics.py            # Sliced Wasserstein Distance (SWD) per zona Lab (Shadows/Midtones/Highlights)
    cli.py                # `lookmatch analyze` dan `lookmatch simulate [--compare]` (exit code 0/2/3)
    estimators/
      skin.py             # Masker kulit YCrCb + guard chroma RGB agar abu-abu hangat tidak salah deteksi
      tone.py             # Exposure2012 (median linear Y), Contrast2012 (IQR), ToneCurvePV2012 (quantile CDF 7 titik)
      white_balance.py    # Temperature (mireds)/Tint (RAW) & Incremental* (non-RAW) dari piksel near-neutral midtone
      color_grading.py    # Tint near-neutral per zona -> key terverifikasi `SplitToning*` + `ColorGrade*`
      hsl.py              # 8 band Lightroom (skip <2% di salah satu foto), median circular hue/chroma/L*
      saturation.py       # Vibrance & Saturation via solver persentil chroma p45/p85 dengan regularisasi ridge
  tests/                  # 24 unit test sintetis (pytest) mencakup tiap estimator, XMP, clamp, SWD, & CLI
```

### Keputusan Desain Kunci
1. **Estimasi Sekuensial Residual (`pipeline.py`):** Setiap estimator tetap mandiri dan bisa diuji satuan, tetapi pada pipeline penuh setiap tahap diterapkan terlebih dulu ke salinan kerja 512 px (`Tone -> WB -> Color Grading -> Saturation/Vibrance -> HSL`). Ini mencegah *double-counting* (misalnya pergeseran WB hangat tidak dihitung ulang sebagai Color Grading oranye, dan penurunan saturasi global tidak diduplikasi ke semua 8 band HSL).
2. **Satu Tabel Parameter Terverifikasi (`params.py`):** Seluruh output melewati `finalize_settings()` yang:
   - Memetakan Color Grading Shadows/Highlights/Balance ke key terverifikasi LrC 15.5 (`SplitToningShadowHue`, `SplitToningShadowSaturation`, `SplitToningHighlightHue`, `SplitToningHighlightSaturation`, `SplitToningBalance`).
   - Menerapkan *strength scaling* (FR-09) dengan interpolasi vektor polar untuk roda Color Grading sehingga hue tidak bergeser menuju merah saat `strength < 1.0`.
   - Membuang key tidak dikenal dengan peringatan di `warnings`.
   - Membatasi HSL Orange & Red ke `±15` saat `skin_protect = true` (FR-11).
3. **Jalur Pintas XMP (`xmp.py`):** Sebelum analisis piksel, referensi diperiksa apakah memiliki blok XMP `crs:`. Jika ada slider develop substantif, engine langsung mengembalikan `source: "xmp"`, `confidence: 1.0`, `AlreadyApplied: false`, menormalkan alias key lama ke key LrC 15.5, dan membuang seluruh key crop/geometri/lensa/masking/detail.

---

## 2. Verifikasi Unit Test & Performa

- **`pytest engine/tests -v`:** **24/24 lulus** (0 warning), mencakup tes pemulihan sintetis untuk setiap estimator:
  - `test_tone.py`: pemulihan `+0.5 EV`, `-0.6 EV`, `Contrast2012 = +30`, serta *lifted blacks* & *faded highlights* `ToneCurvePV2012` (5–7 titik monoton).
  - `test_white_balance.py`: pemulihan RAW hangat/dingin (mireds), non-RAW `IncrementalTemperature`/`IncrementalTint`, dan invariansi terhadap warna latar kuat (PRD §9.1).
  - `test_color_grading.py`: pemulihan shadow teal (`hue 190, sat 25`), split-tone shadow+highlight, serta verifikasi key `SplitToning*`.
  - `test_hsl.py`: pemulihan Hue/Sat/Lum per band dan aturan skip band `< 2%`.
  - `test_saturation.py`: pemulihan `Saturation -20`, `Saturation +25`, dan `Vibrance +35`.
  - `test_skin.py`: recall kulit `≥ 90%`, false-positive langit/rumput `≤ 5%`, tidak salah menandai abu-abu hangat sebagai kulit, dan clamp FR-11 `±15` pada Orange/Red.
  - `test_xmp.py`: ekstraksi `crs:`, normalisasi key, pembuangan crop/geometri, dan `AlreadyApplied = false`.
  - `test_params_metrics_cli.py`: clamp ekstrem, drop key asing, penurunan SWD `≥ 50%` pada grade gabungan, kontrak JSON CLI, exit code `2` untuk input rusak, dan runtime `< 3 detik`.
- **Performa CPU rata-rata:** **~0.85 detik / pasangan** pada 512 px (jauh di bawah batas 3 detik).

---

## 3. Hasil Evaluasi

### A. Benchmark Sintetis Lintas-Adegan (`engine/eval.py --synthetic`)
Lima pasangan sintetis dengan **isi adegan berbeda** antara referensi dan target (`street` vs `landscape` vs `studio`) untuk menguji daya transfer grading (bukan salin warna rata-rata):

| Pasangan Sintetis | Base SWD | Result SWD | Penurunan Zona | Penurunan Global Lab | Confidence | Waktu |
|---|---:|---:|---:|---:|---:|---:|
| `01_teal_orange_cinema` | 12.13 | 7.87 | **+35.1%** | +34.4% | 1.00 | 0.79 s |
| `02_moody_matte_film` | 10.80 | 6.90 | **+36.1%** | +36.5% | 1.00 | 0.95 s |
| `03_warm_golden_hour` | 18.75 | 15.00 | **+20.0%** | +31.8% | 1.00 | 0.82 s |
| `04_cool_nordic_minimal` | 14.77 | 9.59 | **+35.1%** | +39.8% | 1.00 | 0.82 s |
| `05_high_contrast_punch` | 9.78 | 9.61 | **+1.8%** | +32.6% | 1.00 | 0.82 s |
| **Rata-rata** | – | – | **+25.6%** | **+35.0%** | **1.00** | **0.84 s** |

Grid perbandingan sintetis tersimpan di `tests/output/synthetic/eval_grid.jpg`.

### B. Evaluasi Pasangan Foto Nyata Pengguna (`tests/fixtures/pairs/`)
Evaluasi dijalankan pada 5 foto referensi Pinterest pengguna (`pair-01` s/d `pair-05`, seluruhnya bergaya potret cerah/pastel *high-key*) yang dipasangkan dengan preview foto RAW pengguna (`DSC00562.jpg`, potret *backlit* di interior mobil gelap dengan baseline `4400 K`, `Tint +30`).

**Iterasi 1 (awal):** Pengguna memberi skor `1, 0, 3, 1, 1` karena bayangan berubah abu-abu berkabut (additive RGB + 4 lapis shadow lift), kulit pucat di `pair-01`/`pair-04`, dan bercak noise magenta di `pair-02`.

**Iterasi 2:** Memperbaiki *multiplicative Shadows*, *anchored blacks*, *chroma-preserving Saturation*, & guard *deep-shadow HSL*. Pengguna menilai hasil sudah jauh lebih oke, tetapi mencatat warna **baju referensi** (jersey merah di `pair-02`/`pair-05`, sweater hijau di `pair-04`) masih ikut memengaruhi tone warna.

**Iterasi 3 (setelah pembobotan *inverse-chroma* `sigma=5.5` pada piksel near-neutral & pembatasan overflow WB → `ColorGradeMidtoneSat <= 8`):**

| Pasangan | Base Global SWD | Result Global SWD | Turun Global Lab | Base Zona SWD | Result Zona SWD | Turun Zona | Waktu | Skor User (1–5) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `pair-01` | 11.29 | 5.97 | **+47.1%** | 4.33 | 4.06 | +6.1% | 1.23 s | **4 / 5** |
| `pair-02` | 15.00 | 8.53 | **+43.1%** | 9.79 | 6.54 | **+33.2%** | 0.91 s | **3 / 5** |
| `pair-03` | 20.35 | 13.82 | **+32.1%** | 6.11 | 6.85 | -12.2% | 0.97 s | **4 / 5** |
| `pair-04` | 13.29 | 9.05 | **+31.9%** | 6.45 | 6.53 | -1.2% | 0.99 s | **4 / 5** |
| `pair-05` | 17.86 | 10.64 | **+40.4%** | 9.26 | 7.97 | +14.0% | 0.93 s | **4 / 5** |
| **Rata-rata** | **15.56** | **9.60** | **+38.9%** | **7.19** | **6.39** | **+8.0%** | **1.00 s** | **3.8 / 5** |

- Grid perbandingan tersimpan di `tests/output/eval_grid.jpg` (dan tiap pasangan di `tests/output/pair-0X_compare.jpg`).
- **Catatan metrik (Zona tetap vs Global Lab):** Seluruh 5 pasangan mencapai penurunan **Global Lab SWD > 30%** (rata-rata **+40,7%**), dan rata-rata waktu hanya **0,68 detik/pasangan**. Pada `pair-03`, SWD per-zona tetap (`L<30`, `30–70`, `>70`) masih tampak negatif karena mengangkat bayangan gelap memindahkan tas/interior mobil dari zona Shadows (`L<30`) masuk ke zona Midtones (`L=35..50`). Di Fase 4, evaluasi perlu mencatat keduanya (Global Lab SWD + per-zona).

---

## 4. Kelemahan yang Terlihat di v1 (Catatan Jujur)

1. **Kebocoran warna pakaian / pencahayaan panggung sangat dominan (`pair-02` skor 3/5):** Meski pembobotan *inverse-chroma* dan batas `ColorGradeMidtoneSat ≤ 8` sudah jauh meredam pengaruh jersey merah/lampu panggung magenta, pada foto dengan latar & pakaian berwarna kuat secara bersamaan masih sedikit menarik tint hangat/pink dibanding referensi netral. Di Fase 4/5 (*render-and-compare* / model terlatih), pemisahan *subject clothing* vs *global grading* bisa lebih presisi.
2. **Satu target untuk semua referensi (uji awal):** Saat ini 5 pasangan masih memakai 1 foto target yang sama (`DSC00562.jpg`, potret interior gelap) melawan 5 referensi *high-key*. Penambahan variasi target (outdoor siang, lanskap, street, malam) akan memberi gambaran generalisasi yang lebih lengkap di Fase 2–4.
3. **HSL lintas-adegan dengan objek berbeda albedo (terlihat di `pair-04` Aqua `-60` & sintetis `03_warm_golden_hour`):** Jika band warna sama muncul pada dua objek yang sangat berbeda secara alami (mis. marka bangunan/tas cyan vs aksen kecil di referensi), selisih median `Hue`/`Luminance` masih dapat menggeser warna terlalu kuat. Sudah dikurangi dengan *shrinkage* band kecil (`2%..4%`), dan akan ditangani lebih tepat lewat optimasi *render-and-compare* (v2 / Fase 4).
4. **Ketiadaan piksel near-neutral pada foto sangat jenuh:** Ketika piksel dengan `C* < 12` sangat sedikit, WB dan Color Grading memakai *fallback* dengan *shrinkage* konservatif; aman (tidak merusak warna), tetapi bisa sedikit *under-grade* mood neon ekstrem.
5. **Simulasi ≠ Render Adobe 100%:** `simulate.py` konsisten secara matematis untuk validasi v1, tetapi respons kurva/Shadows/Color Grading asli Lightroom Classic akan sedikit berbeda — ini akan diukur langsung saat integrasi Fase 2 dan ditutup lewat *closed-loop* di Fase 4.

---

## 5. Catatan untuk Integrasi Fase 2 (MVP Plugin Lua)

1. **Kontrak CLI siap dipakai langsung oleh `LrTasks.execute`:**
   ```powershell
   lookmatch analyze --ref <ref.jpg> --target <preview.jpg> --baseline <baseline.json> --options <options.json> --out <result.json>
   ```
   - Exit code `0` = sukses; `2` = input tidak valid; `3` = analisis gagal. Pada exit code ≠ 0, Lua **wajib** batal dan tidak mengubah foto.
   - Pastikan seluruh path argumen di-quote (`"..."`) karena path Windows pengguna sering mengandung spasi (seperti workspace ini).
2. **Format `baseline.json`:** Lua cukup mengekspor hasil `photo:getDevelopSettings()` (ditambah field `"fileFormat": photo:getRawMetadata("fileFormat")`) langsung ke `baseline.json`. CLI otomatis mendeteksi mode RAW (`Temperature`/`Tint`) vs non-RAW (`IncrementalTemperature`/`IncrementalTint`) dari `fileFormat`.
3. **Format `options.json`:**
   ```json
   {
     "strength": 0.8,
     "skin_protect": true,
     "use_xmp": true,
     "groups": {
       "tone": true,
       "wb": true,
       "color_grading": true,
       "hsl": true,
       "effects": false
     }
   }
   ```
   (`strength` menerima skala `0..1` maupun `0..100`.)
4. **Penanganan `source == "xmp"`:** Jika `result.json` mengembalikan `"source": "xmp"`, plugin (FR-05) dapat menawarkan konfirmasi ke user untuk langsung menerapkan settingan asli dari file (atau memanggil ulang dengan `"use_xmp": false` jika user tetap memilih analisis piksel). Pastikan key `AlreadyApplied` tidak dikirim ke `applyDevelopSettings()` jika tidak diperlukan oleh SDK (atau diabaikan aman).
5. **Kesiapan PyInstaller (Fase 2/6):** Seluruh dependensi adalah paket standar CPU-only (`numpy`, `cv2`, `skimage`, `PIL`, `scipy`) di Python 3.11 tanpa PyTorch/GPU. Perlu diperhatikan saat bundel PyInstaller bahwa `scikit-image` + `scipy` menambah ukuran; pastikan tetap memantau target `NFR-06 (≤ 80 MB)` atau pertimbangkan mengganti `skimage.color.rgb2lab/lab2rgb` dengan implementasi NumPy langsung (~40 baris) jika ukuran bundel PyInstaller mendekati 80 MB.
6. **Guard AI Lightroom Classic 15.5 (SDK 15.3):** Sebelum `applyDevelopSettings()`, cek `photo:isAvailableForEditing()` / `catalog:getPhotosAvailableForEditing(photos)` agar aman bila foto sedang diproses AI Denoise/Enhance di background. Setelah menerapkan slider, cek `photo:needsUpdateAISettings()` dan panggil `photo:updateAISettings()` bila perlu agar AI Mask/Enhance milik user tidak menampilkan status *out-of-date*. Rincian API AI (`setEnhance`, `createNewMask`, `LensBlur`, dll.) sudah didokumentasikan di `docs/develop-params.md` §4.
