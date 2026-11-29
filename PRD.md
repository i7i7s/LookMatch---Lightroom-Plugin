# PRD: LookMatch, Plugin Lightroom Classic untuk Meniru Color Grading dari Foto Referensi

> Nama "LookMatch" masih nama kerja dan bisa diganti.

| | |
|---|---|
| **Status** | Draft v1.0 |
| **Tanggal** | 28 November 2026 |
| **Pemilik** | Daffa Alwafi |
| **Platform** | Adobe Lightroom Classic (Windows dulu, macOS menyusul) |

---

## 1. Ringkasan

LookMatch adalah plugin Lightroom Classic. User memilih **satu foto referensi berformat JPEG**, biasanya foto dari internet yang color grading-nya disukai. Plugin lalu **otomatis mengatur slider Lightroom** di foto RAW user supaya look-nya mirip.

Hasilnya berupa **slider Lightroom biasa**, bukan filter piksel atau LUT yang terkunci. User tetap bisa mengubah hasilnya sesuka hati.

## 2. Latar Belakang dan Masalah

- User sering menemukan foto di Pinterest, Instagram, atau Behance yang grading-nya bagus, lalu ingin menerapkannya ke foto sendiri.
- Saat ini caranya manual: buka **Reference View** (Shift+R), lalu menggeser puluhan slider dengan coba-coba. Prosesnya lambat dan butuh pengalaman.
- Lightroom **tidak punya** fitur "match look" otomatis. Fitur seperti itu ada di Capture One (Match Look) dan Evoto (AI Color Match), tapi user harus pindah aplikasi.
- Foto dari internet hampir selalu **sudah tidak punya metadata edit**. Settingannya tidak bisa disalin, jadi harus ditebak dari pikselnya.
- Isi foto referensi biasanya **berbeda** dengan foto user. Contoh: referensinya pantai, foto user jalanan kota. Warna rata-rata foto tidak bisa disalin mentah-mentah.

## 3. Tujuan dan Non-Tujuan

### Tujuan
1. G1: Dari 1 JPEG referensi, menghasilkan nilai slider yang membuat foto RAW user terlihat **mirip secara grading** (tone, mood warna, kontras, saturasi).
2. G2: Hasilnya **bisa diedit** sebagai slider standar Lightroom dan tercatat di History.
3. G3: Mudah dipakai: pilih referensi, klik, langsung jadi. Proses kurang dari 10 detik per foto.
4. G4: Bisa diterapkan ke banyak foto sekaligus (batch), dan hasilnya bisa disimpan sebagai **Develop Preset**.
5. G5: Semua proses berjalan **offline dan lokal**. Tidak ada foto yang diunggah.

### Non-Tujuan (di luar cakupan v1)
- Meniru **local adjustment** (masking, brush, radial, AI mask langit/subjek).
- Meniru crop, komposisi, retouch kulit, atau edit generatif.
- Mendukung Lightroom versi cloud/mobile (tidak ada SDK plugin untuk develop).
- Menghasilkan hasil yang **identik 100%**. Targetnya mirip, lalu user merapikan sendiri.

## 4. Target Pengguna

| Persona | Deskripsi | Kebutuhan utama |
|---|---|---|
| **Fotografer hobi** | Punya kamera, edit di Lightroom Classic, sering cari inspirasi di Pinterest | Cepat dapat look yang mirip tanpa paham semua slider |
| **Fotografer event/wedding** | Edit ratusan foto per sesi, kadang klien membawa referensi | Batch apply dan konsistensi antar foto |
| **Pelajar editing** | Ingin tahu cara membuat look tertentu | Melihat slider mana yang berubah dan berapa nilainya (fungsi edukasi) |

## 5. User Stories

| ID | Sebagai... | Saya ingin... | Supaya... | Prioritas |
|---|---|---|---|---|
| US-01 | User | memilih file JPEG referensi dari komputer | bisa memakai foto yang saya simpan dari internet | P0 |
| US-02 | User | klik satu tombol lalu foto RAW saya otomatis di-grading | tidak perlu menggeser slider manual | P0 |
| US-03 | User | mengatur **kekuatan** efek (0–100%) | hasilnya tidak berlebihan | P0 |
| US-04 | User | membatalkan hasilnya dengan sekali Ctrl+Z | aman bereksperimen | P0 |
| US-05 | User | memilih grup yang ditiru (Tone, WB, Color Grading, HSL, Efek) | hanya mengambil bagian yang saya suka | P1 |
| US-06 | User | menerapkan ke banyak foto yang saya pilih | menghemat waktu saat batch | P1 |
| US-07 | User | menyimpan hasilnya sebagai Develop Preset | bisa dipakai lagi nanti | P1 |
| US-08 | User | **melindungi warna kulit** | wajah tidak jadi hijau atau aneh | P1 |
| US-09 | User | melihat preview sebelum menerapkan | tidak perlu bolak-balik undo | P2 |
| US-10 | User | memilih foto referensi dari katalog Lightroom | tidak perlu mencari file | P2 |
| US-11 | User | melihat laporan slider yang diubah | belajar cara membuat look tersebut | P2 |
| US-12 | User | kalau JPEG referensi masih punya metadata edit Lightroom, settingannya langsung dipakai | hasilnya persis sama | P2 |

## 6. Alur Pengguna

```mermaid
flowchart TD
  A["Pilih 1 atau lebih foto RAW di Library/Develop"] --> B["Menu: File > Plug-in Extras > LookMatch"]
  B --> C["Dialog: pilih JPEG referensi"]
  C --> D["Atur opsi: kekuatan, grup slider, lindungi kulit"]
  D --> E["Klik Terapkan"]
  E --> F["Progress bar: analisis..."]
  F --> G["Slider diterapkan, History: LookMatch"]
  G --> H{"Puas?"}
  H -- Ya --> I["Opsional: Simpan sebagai Preset"]
  H -- Tidak --> J["Ctrl+Z atau ubah kekuatan, lalu ulangi"]
```

### Wireframe dialog (v1)
```
┌─ LookMatch ─────────────────────────────────────┐
│ Referensi: [ C:\...\pinterest_01.jpg ] [Browse] │
│ [thumbnail referensi]                           │
│                                                 │
│ Kekuatan     ──────────●────  80%               │
│                                                 │
│ Tiru:  [x] Tone & Kontras   [x] White Balance   │
│        [x] Color Grading    [x] HSL             │
│        [ ] Grain/Vignette                       │
│                                                 │
│ [x] Lindungi warna kulit                        │
│ [ ] Simpan juga sebagai Preset: [__________]    │
│                                                 │
│ Diterapkan ke: 12 foto terpilih                 │
│                        [Batal]  [Terapkan]      │
└─────────────────────────────────────────────────┘
```

## 7. Kebutuhan Fungsional

### 7.1 Input
- **FR-01:** Menerima referensi dalam format JPEG, PNG, dan WebP (minimal JPEG). Maksimal 50 MP, otomatis diperkecil saat dianalisis.
- **FR-02:** Target berupa foto apa pun di katalog (RAW, DNG, JPEG, HEIC, TIFF). Hasil terbaik di RAW.
- **FR-03:** Mendukung 1 sampai N foto target yang dipilih (batch).

### 7.2 Pengecekan Metadata (jalan pintas)
- **FR-04:** Sebelum analisis piksel, cek apakah referensi punya blok XMP `crs:` (settingan Camera Raw/Lightroom).
- **FR-05:** Kalau ada, tawarkan pilihan "Pakai settingan asli dari file". Pilihan ini diproses lewat jalur terpisah dan tidak melalui analisis piksel.

### 7.3 Analisis dan Estimasi Slider
- **FR-06:** Estimasi slider dari pasangan (referensi, preview target). Detail algoritmanya ada di §9.
- **FR-07:** Output berupa JSON berisi nama parameter SDK Lightroom dan nilainya (lihat §10).
- **FR-08:** Semua nilai di-*clamp* ke rentang aman (contoh: Exposure ±2 EV, HSL ±60) supaya tidak muncul hasil ekstrem.
- **FR-09:** Opsi **kekuatan** mengalikan selisih setiap slider dari baseline: `nilai = baseline + k × (estimasi − baseline)`.
- **FR-10:** Opsi **grup slider**: grup yang tidak dicentang tidak diubah sama sekali.
- **FR-11:** Opsi **lindungi kulit**: perubahan Hue, Saturation, dan Luminance pada Orange serta Red dibatasi, dan pergeseran warna dihitung tanpa piksel kulit.

### 7.4 Penerapan
- **FR-12:** Diterapkan lewat `photo:applyDevelopSettings()` di dalam `catalog:withWriteAccessDo`, dengan nama History "LookMatch: <nama referensi>".
- **FR-13:** Satu kali Ctrl+Z harus membatalkan seluruh perubahan pada foto tersebut.
- **FR-14 (P1):** Opsi membuat Develop Preset di folder "LookMatch" (`LrApplication.addDevelopPresetForPlugin`).
- **FR-15 (P2):** Mode **closed-loop**: setelah diterapkan, plugin meng-export ulang preview, membandingkannya lagi dengan referensi, lalu mengoreksi 1–2 kali untuk menutup selisih antara simulator dan render Adobe.

### 7.5 Laporan
- **FR-16 (P2):** Menampilkan daftar slider yang berubah beserta nilainya. Bisa disalin sebagai teks.

## 8. Arsitektur Teknis

```mermaid
flowchart LR
  subgraph LR["Lightroom Classic"]
    P["Plugin Lua (LookMatch.lrplugin)"]
  end
  subgraph Local["Komputer user"]
    X["Engine: lookmatch.exe (Python, dibundel PyInstaller)"]
    T["Folder temp"]
  end
  P -- "1. Export preview target 768px sRGB" --> T
  P -- "2. LrTasks.execute(engine, args)" --> X
  X -- "3. Baca ref + preview" --> T
  X -- "4. Tulis result.json" --> T
  P -- "5. Baca JSON, applyDevelopSettings" --> P
```

### Komponen
| Komponen | Teknologi | Tanggung jawab |
|---|---|---|
| **Plugin** | Lua + Lightroom Classic SDK | UI dialog, export preview (`LrExportSession`), memanggil engine, menerapkan slider, membuat preset |
| **Engine** | Python 3.11: NumPy, OpenCV, scikit-image, (P2) PyTorch/ONNX Runtime | Membaca metadata, analisis warna, estimasi slider, optimasi |
| **Distribusi engine** | PyInstaller (exe tunggal) | User tidak perlu memasang Python |
| **Komunikasi** | CLI + file JSON di folder temp | Sederhana dan tanpa port jaringan. HTTP lokal dipertimbangkan kalau butuh model yang tetap termuat di memori |

### Kontrak CLI engine
```
lookmatch.exe analyze --ref <ref.jpg> --target <preview.jpg>
              --baseline <baseline.json> --options <options.json>
              --out <result.json>
```
`result.json`:
```json
{
  "version": 1,
  "source": "pixel",
  "confidence": 0.78,
  "settings": { "Exposure2012": 0.15, "Contrast2012": -12, "...": "..." },
  "warnings": ["Referensi didominasi satu warna; estimasi HSL kurang akurat"]
}
```

### Baseline target
Supaya hasil konsisten, foto target dinetralkan dulu sebelum preview diambil. Ada dua pilihan:
- **Mode A (default):** pakai settingan foto yang sekarang sebagai baseline. Cocok kalau user sudah mengoreksi eksposur.
- **Mode B:** reset ke profil *Adobe Color*, lalu terapkan Auto Tone dan Auto WB sebagai baseline netral.

## 9. Spesifikasi Algoritma

### 9.1 Prinsip utama
Jangan menyalin **warna rata-rata** foto, karena itu dipengaruhi isi pemandangan. Yang disalin adalah **ciri grading yang bisa berpindah**: bentuk kurva tone, tint di area gelap dan terang, pergeseran hue per keluarga warna, serta tingkat saturasi dan kontras.

> **Insight kunci:** tint hasil grading paling jelas terlihat di **piksel yang hampir netral** (abu-abu, putih, hitam). Bayangan teal atau highlight hangat pada piksel netral hampir pasti hasil editan, bukan warna asli benda. Karena itu estimasi WB dan Color Grading memakai piksel berkroma rendah dengan bobot lebih tinggi.

### 9.2 Pipeline v1 (tanpa model terlatih)

| # | Langkah | Detail | Slider yang dihasilkan |
|---|---|---|---|
| 1 | **Pra-proses** | Perkecil kedua gambar ke sisi panjang 512px. Ubah sRGB ke CIELAB. Buang piksel clipping (L<1 atau L>99) | – |
| 2 | **Masker kulit** (opsional) | Deteksi rentang warna kulit di YCrCb, lalu dikeluarkan dari perhitungan warna | – |
| 3 | **Tone / luminance** | Histogram matching CDF L* dari target ke ref. Hasilkan kurva pemetaan, haluskan, lalu fit ke kurva monoton dengan 5–7 titik | `Exposure2012` (dari median), `Contrast2012` (dari IQR), `ToneCurvePV2012` (sisanya, termasuk *lifted blacks* dan *faded highlights*) |
| 4 | **WB global** | Selisih rata-rata a\*, b\* pada piksel kroma rendah di midtone | `Temperature`, `Tint` |
| 5 | **Color Grading per zona** | Bagi piksel ke zona Shadows (L<30), Midtones, dan Highlights (L>70). Hitung rata-rata a\*, b\* piksel kroma rendah per zona, ambil selisih ref − target, lalu ubah ke hue (sudut) dan saturasi (panjang vektor) | `ColorGradeShadowHue/Sat`, `ColorGradeMidtoneHue/Sat`, `ColorGradeHighlightHue/Sat`, `ColorGradeBlending`, `ColorGradeBalance` |
| 6 | **HSL per band** | Kelompokkan piksel ke 8 band hue Lightroom (Red, Orange, Yellow, Green, Aqua, Blue, Purple, Magenta). Untuk band yang **cukup ada di kedua foto** (≥2% piksel), bandingkan median hue, kroma, dan L. Band yang tidak ada di salah satu foto dibiarkan 0 | `HueAdjustment*`, `SaturationAdjustment*`, `LuminanceAdjustment*` |
| 7 | **Saturasi global** | Rasio persentil ke-50 dan ke-90 kroma. Selisih di persentil rendah diterjemahkan ke Vibrance, selisih menyeluruh ke Saturation | `Vibrance`, `Saturation` |
| 8 | **Efek** (opsional, P1) | Vignette dari rasio luminance tepi dan tengah. Grain dari energi frekuensi tinggi di area datar | `PostCropVignetteAmount`, `GrainAmount` |
| 9 | **Pasca-proses** | Kalikan dengan kekuatan, clamp, lalu hitung `confidence` dari jumlah piksel valid dan keragaman warna | – |

### 9.3 Pipeline v2: Optimasi "render dan bandingkan" (P2)
1. Buat **simulator diferensiabel** (PyTorch) dari subset operasi Lightroom: exposure, kurva, WB, HSL, dan color grading. Pendekatannya meniru, tidak harus sama persis dengan Adobe.
2. Hasil v1 dipakai sebagai titik awal. Optimasi vektor slider untuk meminimalkan **Sliced Wasserstein Distance** antara distribusi Lab hasil simulasi dan referensi (dihitung per zona luminance), ditambah regularisasi yang menarik nilai ke 0 supaya tidak overfit.
3. Lanjut dengan **closed-loop** (FR-15): terapkan di Lightroom, export ulang preview, ukur selisih, lalu koreksi.

### 9.4 Pipeline v3: Model terlatih (P3)
- Mulai dari **Deep Preset** (WACV 2022). Model ini menerima (konten, referensi) dan mengeluarkan nilai slider Lightroom.
- Uji model pretrained-nya dulu. Kalau parameternya tidak cocok dengan daftar di §10, fine-tune dengan dataset sintetis:
  - Ambil ±5.000 foto (MIT-Adobe FiveK, Flickr2K, dan foto sendiri).
  - Terapkan preset acak lewat Lightroom yang di-script dengan plugin ini, lalu simpan triplet (foto asli, hasil, slider).
  - Training: input (preview target, ref dengan **isi berbeda** tapi preset sama), output slider.
- Export ke **ONNX** supaya engine tetap ringan (tanpa PyTorch penuh) dan bisa jalan di CPU.

## 10. Parameter Lightroom yang Ditargetkan

| Grup | Parameter SDK | v1 | v2+ |
|---|---|---|---|
| Basic: Tone | `Exposure2012`, `Contrast2012`, `Highlights2012`, `Shadows2012`, `Whites2012`, `Blacks2012` | ✅ | ✅ |
| Basic: WB | `Temperature`, `Tint` (Kelvin untuk RAW, −100..100 untuk JPEG) | ✅ | ✅ |
| Presence | `Vibrance`, `Saturation` | ✅ | ✅ |
| Presence | `Clarity2012`, `Dehaze`, `Texture` | – | ✅ |
| Tone Curve | `ToneCurvePV2012` (+ `Red`/`Green`/`Blue` di v2) | ✅ | ✅ |
| HSL | `HueAdjustment*`, `SaturationAdjustment*`, `LuminanceAdjustment*` × 8 band | ✅ | ✅ |
| Color Grading | `ColorGrade{Shadow,Midtone,Highlight,Global}{Hue,Sat,Lum}`, `ColorGradeBlending`, `ColorGradeBalance` | ✅ | ✅ |
| Effects | `PostCropVignetteAmount`, `GrainAmount`, `GrainSize` | P1 | ✅ |
| Calibration | `RedHue`, `RedSaturation`, `GreenHue`, ..., `ShadowTint` | – | ✅ |

> Nama parameter harus diverifikasi terhadap `photo:getDevelopSettings()` di versi Lightroom user pada Fase 0, karena beberapa nama berubah antar *Process Version*.

## 11. Kebutuhan Non-Fungsional

| ID | Kategori | Kebutuhan |
|---|---|---|
| NFR-01 | Performa | ≤ 5 detik per foto (v1, CPU biasa). ≤ 10 detik dengan closed-loop. Batch 100 foto ≤ 5 menit (analisis referensi cukup sekali) |
| NFR-02 | Privasi | 100% offline. Tidak ada telemetri tanpa izin. File temp dihapus setelah selesai |
| NFR-03 | Kompatibilitas | Lightroom Classic 12+ (butuh Color Grading dan PV2012). Windows 10/11 di v1, macOS di Fase 4 |
| NFR-04 | Keamanan data | Tidak pernah menimpa file asli. Semua perubahan non-destruktif di katalog |
| NFR-05 | Keandalan | Kalau engine gagal: tampilkan pesan yang jelas dan jangan ubah foto apa pun |
| NFR-06 | Ukuran | Engine v1 ≤ 80 MB. v3 dengan ONNX ≤ 250 MB |
| NFR-07 | Instalasi | Cukup ekstrak folder `.lrplugin`, lalu tambahkan di File > Plug-in Manager |

## 12. Metrik Keberhasilan

### Evaluasi kualitas
- **Test set:** 30 pasangan (referensi internet × foto RAW sendiri), mencakup potret, lanskap, jalanan, malam, dan indoor.
- **Metrik objektif:** jarak distribusi warna Lab per zona (Sliced Wasserstein) antara hasil dan referensi, dibandingkan dengan baseline tanpa edit. **Target: turun ≥ 50%.**
- **Metrik subjektif:** skor 1–5 untuk "seberapa mirip mood-nya". **Target rata-rata ≥ 3,5 (v1) dan ≥ 4,0 (v3).**
- **Kulit:** di foto potret, tidak ada hasil yang kulitnya terlihat tidak natural (dicek manual). Target 0 kasus parah.

### Metrik penggunaan (kalau dirilis)
- Persentase hasil yang **tidak di-undo**: target ≥ 70%.
- Rata-rata jumlah slider yang diubah ulang oleh user setelah LookMatch: target ≤ 5.

## 13. Rencana Rilis dan Milestone

| Fase | Isi | Output | Estimasi |
|---|---|---|---|
| **0: Riset & setup** | Plugin "Hello World", baca dan tulis slider, verifikasi nama parameter, export preview | Plugin dasar jalan | 2–3 hari |
| **1: Prototipe engine** | Script Python CLI untuk pipeline v1 (§9.2), dengan output JSON dan gambar simulasi | Bisa diuji tanpa Lightroom | 1–2 minggu |
| **2: MVP plugin** | Integrasi Lua dan engine, dialog, kekuatan, undo, cek metadata | **v0.1**: P0 lengkap | 1 minggu |
| **3: Fitur P1** | Grup slider, batch, preset, lindungi kulit, efek | **v0.5** | 1–2 minggu |
| **4: Optimasi** | Simulator diferensiabel, closed-loop, preview, laporan | **v1.0** | 2–4 minggu |
| **5: Model AI** | Uji Deep Preset, dataset sintetis, fine-tune, ONNX | **v2.0** | 1–3 bulan |
| **6: Distribusi** | Build macOS, installer, dokumentasi, opsional rilis ke Adobe Exchange | Rilis publik | 1–2 minggu |

## 14. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Isi foto beda jauh sehingga warna pemandangan terbawa | Hasil salah warna | Bobotkan piksel netral, abaikan band HSL yang tidak ada di kedua foto, sediakan slider kekuatan |
| Simulator ≠ render Adobe | Hasil meleset | Closed-loop 1–2 iterasi dengan render asli Lightroom |
| Referensi memakai banyak local adjustment atau AI mask | Tidak bisa ditiru sepenuhnya | Jelaskan di UI bahwa hanya grading global yang ditiru. Tampilkan `confidence` |
| JPEG referensi terkompresi berat atau beresolusi kecil | Analisis kasar | Analisis cukup di 512px, beri peringatan kalau < 300px |
| Warna kulit rusak | Potret jelek | Lindungi kulit aktif secara default kalau terdeteksi wajah atau kulit |
| Nama parameter SDK berubah antar versi | Plugin error | Validasi di Fase 0, mapping berdasarkan versi, abaikan parameter yang tidak dikenal |
| Antivirus memblokir exe PyInstaller | Engine gagal jalan | Code signing di Fase 6, dokumentasi whitelist |
| Hak cipta foto referensi | Hukum | Plugin hanya mengekstrak statistik warna, tidak menyimpan atau membagikan foto referensi |

## 15. Pertanyaan Terbuka

1. Apakah Lightroom yang dipakai pasti **Lightroom Classic**? Versi berapa?
2. Target awalnya untuk **pakai sendiri** atau **dijual/dibagikan**? Ini memengaruhi prioritas Fase 6 dan lisensi model Deep Preset.
3. Perlu dukungan **beberapa referensi sekaligus** (rata-rata dari 3–5 foto bergaya sama) di v1?
4. Genre foto yang paling sering diedit (potret, lanskap, street)? Ini menentukan isi test set dan prioritas fitur lindungi kulit.
5. Mau ada fitur **ekspor LUT (.cube)** juga sebagai bonus?

## 16. Referensi

- Adobe Lightroom Classic SDK Guide & API Reference: `LrPhoto:applyDevelopSettings`, `LrDevelopController`, `LrExportSession`, `LrTasks.execute`
- Ho & Zhou, *Deep Preset: Blending and Retouching Photos with Color Style Transfer*, WACV 2022 (github.com/minhmanho/deep_preset)
- Reinhard et al., *Color Transfer between Images*, IEEE CG&A 2001
- Bychkovsky et al., *MIT-Adobe FiveK Dataset*, CVPR 2011
- JarvisArt (arXiv 2025) dan MonetGPT (SIGGRAPH 2025): agen AI yang mengoperasikan tool retouch prosedural
- Pembanding: Capture One Match Look, Evoto AI Color Match, Picture Instruments Master Match
