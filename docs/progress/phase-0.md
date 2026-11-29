# Laporan Serah-Terima — Fase 0: Riset & Setup

- **Tanggal:** 28 November 2026
- **Lingkungan Uji:** Adobe Lightroom Classic `15.5` (build `202607291506-b8869fa7`), Windows, `ProcessVersion = "15.4"`
- **Status:** Selesai (siap lanjut ke **Fase 1: Prototipe Engine**)

---

## 1. Apa yang Sudah Dibuat

- **Struktur Proyek & Git:**
  - `.gitignore` (mengabaikan file foto RAW/JPEG di `tests/fixtures/`, build PyInstaller, cache Python, file temp & dump).
  - Folder `plugin/LookMatch.lrdevplugin/`, `engine/`, `tests/fixtures/`, `docs/progress/`.
- **Plugin Lightroom Classic (`plugin/LookMatch.lrdevplugin/`):**
  - `Info.lua`: manifest SDK 12.0 (`com.lookmatch.plugin`) dengan 3 menu di `LrLibraryMenuItems` dan `LrExportMenuItems`.
  - `JSON.lua`: encoder JSON minimal murni Lua 5.1 tanpa dependensi eksternal.
  - `Logger.lua`: wrapper `LrLogger('LookMatch')` mode `logfile`.
  - `DumpSettings.lua`: membaca `photo:getDevelopSettings()`, `fileFormat`, `dimensions`, dan `LrApplication.versionString()`, lalu menulis ke `~/LookMatch/dump_<namafile>.json`.
  - `TestWrite.lua`: menguji `photo:applyDevelopSettings()` di dalam `catalog:withWriteAccessDo` dengan nama history `"LookMatch Test"`.
  - `TestExport.lua`: menguji export preview JPEG sRGB sisi panjang 768 px (kualitas 0.90) lewat `LrExportSession` ke `%TEMP%\LookMatch_Preview\`.
- **Dokumentasi:**
  - `docs/install-dev.md`: panduan pasang plugin di Lightroom Classic Windows & cara cek log.
  - `docs/develop-params.md`: katalog lengkap parameter SDK yang terverifikasi dari hasil dump nyata.
  - `.agents/skills/lookmatch-engine/SKILL.md`: diperbarui dengan temuan parameter nyata Fase 0.

---

## 2. Hasil Verifikasi di Lightroom Classic 15.5

| Pengujian | Status | Bukti / Catatan |
|---|---|---|
| Load plugin di Plug-in Manager | ✅ Lulus | Plugin aktif dan ketiga menu dapat dijalankan tanpa error. |
| Baca develop settings (`getDevelopSettings`) | ✅ Lulus | `dump_DSC00562.ARW.json` berhasil dibuat (`173` parameter, `fileFormat = "RAW"`, `6192 × 4128 px`). |
| Tulis slider (`applyDevelopSettings`) | ✅ Lulus | Nilai `Exposure2012 = 0.5`, `SplitToningShadowHue = 200`, `SplitToningShadowSaturation = 20` tercatat langsung di dump foto pasca-tulis. |
| Export preview 768px (`LrExportSession`) | ✅ Lulus | Menghasilkan `%TEMP%\LookMatch_Preview\DSC00562.jpg` berdimensi tepat **`768 × 512 px`** (`194.9 KB`). |
| Dump JPEG target di katalog | ⚠️ Ditunda | Pengguna belum memiliki foto JPEG di katalog saat uji (fokus utama alur kerja pengguna adalah RAW target dengan JPEG referensi dari disk eksternal). |

---

## 3. Temuan Parameter Kritis (Wajib Diketahui Fase 1)

1. **Color Grading Shadows, Highlights, dan Balance memakai nama `SplitToning*`:**
   - **Gunakan:** `SplitToningShadowHue`, `SplitToningShadowSaturation`, `SplitToningHighlightHue`, `SplitToningHighlightSaturation`, `SplitToningBalance`.
   - **JANGAN gunakan:** `ColorGradeShadowHue`, `ColorGradeShadowSat`, `ColorGradeHighlightHue`, `ColorGradeHighlightSat`, `ColorGradeBalance` — key tersebut diabaikan oleh `applyDevelopSettings()` di LrC 15.5.
   - **Gunakan `ColorGrade*` hanya untuk:** `ColorGradeShadowLum`, `ColorGradeHighlightLum`, `ColorGradeMidtoneHue/Sat/Lum`, `ColorGradeGlobalHue/Sat/Lum`, dan `ColorGradeBlending`.
   - *Usulan pembaruan PRD §10:* tabel parameter Color Grading di PRD perlu dicatat menggunakan key `SplitToning*` untuk Shadow/Highlight Hue/Sat dan Balance (tidak diubah diam-diam di PRD sesuai aturan).
2. **Ejaan HSL & Parametric Curve di LrC 15.5 bersih dari typo:**
   - Key resmi yang terverifikasi: `HueAdjustmentMagenta`, `LuminanceAdjustmentAqua`, `ParametricLights`.
   - Tetap simpan seluruh daftar key dalam satu modul mapping terpusat di engine Python (`engine/lookmatch/params.py` di Fase 1).
3. **Tone Curve PV2012:**
   - Format array datar 0..255 (`[0, 0, ..., 255, 255]`), selalu pasangkan dengan `ToneCurveName2012 = "Custom"` dan `EnableToneCurve = true`.
   - Jangan mengubah nested table `Look` / `Look.Parameters`.
4. **White Balance:**
   - RAW memakai `WhiteBalance`, `Temperature` (Kelvin), dan `Tint` (`-150..150`).
   - Untuk target non-RAW (JPEG/TIFF/PNG), siapkan cabang mapping terpisah (`IncrementalTemperature`/`IncrementalTint`, `-100..100`) dan verifikasi langsung saat uji target JPEG di Fase 2/3.
5. **Pengingat Undo/History:**
   - Di modul Develop, panel **History** berada di panel kiri (`F7`, klik kanan header panel kiri untuk mencentang `History` bila tersembunyi). Pastikan di Fase 2 seluruh penerapan `applyDevelopSettings` tetap dibungkus dalam satu `catalog:withWriteAccessDo` per foto agar `Ctrl+Z` membatalkan dalam satu langkah.

---

## 4. Kesiapan Masuk Fase 1 (Prototipe Engine)

Fase 1 dapat langsung dimulai tanpa perlu membuka Lightroom, fokus membangun paket Python `engine/lookmatch/` (CLI `analyze`, pipeline CIELAB v1 §9.2, validator parameter terhadap tabel terverifikasi `docs/develop-params.md`, unit test sintetis, dan preview simulasi).
