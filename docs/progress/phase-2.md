# Laporan Serah-Terima — Fase 2: MVP Plugin (`v0.1`)

- **Tanggal:** 28 November 2026
- **Versi Plugin (`Info.lua`):** `0.1` (`major = 0, minor = 1, revision = 0, build = "v0.1"`)
- **Target Lingkungan:** Adobe Lightroom Classic 12+ (diuji & diverifikasi SDK `15.5`, Windows)
- **Status:** Selesai ✅ — implementasi, verifikasi otomatis, dan uji langsung di Lightroom Classic berhasil (siap lanjut ke **Fase 3: Fitur P1**).

---

## 1. Apa yang Sudah Dibuat

### A. Plugin Lightroom Classic (`plugin/LookMatch.lrdevplugin/`)
- **`Info.lua`:** Diberi tag versi **`v0.1`**, menambahkan menu utama **`LookMatch...`** di `LrLibraryMenuItems` dan `LrExportMenuItems` (sementara 3 menu debug Fase 0 tetap dipertahankan dengan prefix `LookMatch Dev:`).
- **`JSON.lua`:** Menambahkan **`JSON.decode()`** murni Lua 5.1 (mendukung objek, array, string dengan escape & `\uXXXX` + surrogate pair, angka/eksponen ketat, boolean, `null`, serta UTF-8 BOM) tanpa dependensi eksternal.
- **`Engine.lua`:** Bridge ke `bin/win/lookmatch.exe` via `LrTasks.execute`, lengkap dengan quoting Windows `cmd.exe /c` aman untuk path berspasi, penangkapan `stderr.log`, validasi exit code & struktur `result.json`, serta sanitasi key non-slider (`AlreadyApplied`) sebelum dikirim ke `photo:applyDevelopSettings()`.
- **`Dialog.lua`:** Dialog modal `LrView` sesuai wireframe PRD §6 versi P0:
  - Field path referensi + tombol **Browse...** (`LrDialogs.runOpenPanel` filter `jpg`, `jpeg`, `png`, `webp`).
  - Thumbnail preview referensi (`f:picture` dengan `placeholder.png` sebagai fallback aman agar `f:picture` tidak pernah menerima path `nil`/rusak, plus penanganan khusus WebP).
  - Slider **Kekuatan** `0–100%` (default `80%`, `integral = true`) dengan tampilan persentase *live*.
  - Info jumlah foto terpilih (`Diterapkan ke: N foto terpilih`, otomatis melewati video).
  - Persistensi `lastRefPath` dan `strength` lewat `LrPrefs.prefsForPlugin()`.
- **`LookMatch.lua`:** Orkestrator utama di dalam `LrTasks.startAsyncTask` + `LrFunctionContext.callWithContext` + `LrProgressScope`.
- **`placeholder.png`:** Gambar placeholder 4×4 px untuk menjaga kestabilan kontrol `f:picture`.
- **`bin/win/`:** Binary engine PyInstaller `onedir` (`lookmatch.exe` + `_internal/`) hasil salin dari `engine/dist/lookmatch/`.

### B. Engine Python (`engine/`)
- **`engine/lookmatch/cache.py`:** Modul cache referensi `--ref-cache <path.npz>` (menyimpan array 512 px `rgb`, `lab`, `valid_mask`, `skin_mask`, dimensi asli, dan hasil scan XMP `crs:` beserta fingerprint file `path + size + mtime_ns` secara atomik).
- **`engine/lookmatch/pipeline.py` & `cli.py`:** Integrasi `--ref-cache` tanpa mengubah algoritma estimasi apa pun (output terverifikasi **bit-identik** dengan mode tanpa cache).
- **`engine/pyinstaller_entry.py` & `engine/build_exe.py`:** Entrypoint dan script build PyInstaller otomatis (termasuk pemangkasan `opencv_videoio_ffmpeg*.dll` dan sinkronisasi ke `plugin/LookMatch.lrdevplugin/bin/win/`).
- **`engine/tests/test_ref_cache.py`:** Unit test untuk `--ref-cache` dan pemulihan saat file cache rusak.

### C. Dokumentasi
- **`docs/install-dev.md`:** Diperbarui dengan cara build `lookmatch.exe`, catatan Windows Defender, struktur menu v0.1, lokasi folder temp sesi, dan langkah uji error NFR-05.
- **`docs/user-guide.md`:** Panduan pengguna singkat berbahasa Indonesia.

---

## 2. Alur Akhir End-to-End

```mermaid
flowchart TD
  A["Pilih 1..N foto di Library/Develop"] --> B["Menu: File / Library > Plug-in Extras > LookMatch..."]
  B --> C["Dialog P0: pilih referensi + atur kekuatan (LrPrefs)"]
  C --> D["Cek lookmatch.exe + guard AI LrC 15.5"]
  D --> E["Buat folder temp unik per sesi + daftarkan cleanupHandler"]
  E --> F["Loop per foto (LrProgressScope, bisa Cancel)"]
  F --> G["1. Baca baseline: getDevelopSettings() + fileFormat -> baseline.json"]
  G --> H["2. Export preview 768px sRGB JPEG via LrExportSession"]
  H --> I["3. Jalankan lookmatch.exe analyze (--ref-cache + options.json)"]
  I --> J{"Exit code == 0 & JSON valid?"}
  J -- Tidak --> K["Log stderr, foto TIDAK diubah (NFR-05)"]
  J -- Ya --> L{"source == 'xmp' & belum ditanya?"}
  L -- Ya --> M["Tanya user: Pakai Settingan Asli / Analisis Piksel / Batal"]
  M -- "Analisis Piksel" --> N["Ulangi engine dengan use_xmp=false"]
  M -- "Pakai Asli" --> O["Terapkan slider"]
  L -- Tidak --> O
  N --> O
  O["4. catalog:withWriteAccessDo -> photo:applyDevelopSettings('LookMatch: <ref>')"]
  O --> P["5. Hapus subfolder temp foto, lanjut foto berikutnya"]
  P --> Q["Cleanup handler hapus folder temp sesi (selalu jalan walau error)"]
```

---

## 3. Keputusan Teknis

### 1. PyInstaller `onedir` vs `onefile` → **Dipilih `onedir`**
Dilakukan benchmark langsung pada mesin target Windows untuk membandingkan waktu start-up dan durasi batch:

| Mode | Ukuran Bundel | Start-up `--help` | Rata-rata / Foto (warm) | Batch 20 Foto | Kesimpulan |
|---|---:|---:|---:|---:|---|
| **`onefile`** | 92.39 MB | 6.29 s | 7.33 s/foto | ~147 s *(proyeksi, > 2 menit)* | ❌ Terlalu lambat karena mengekstrak seluruh DLL ke `%TEMP%\_MEI*` di setiap pemanggilan foto |
| **`onedir` (dipilih)** | **207.81 MB** *(setelah buang FFmpeg 29.1 MB)* | ~2.5 s (warm) | **3.13 s/foto** | **62.73 s (~1 menit)** | ✅ **2.4× lebih cepat**, memenuhi NFR-01 (`≤ 5 s/foto`) & target batch 20 foto `< 2 menit`, tanpa ekstraksi temp berulang |

Hasil build disimpan di `engine/dist/lookmatch/` dan disalin ke `plugin/LookMatch.lrdevplugin/bin/win/` sehingga `plugin/LookMatch.lrdevplugin/bin/win/lookmatch.exe` dapat langsung dipanggil.

### 2. Di Mana Kekuatan (`FR-09`) Dihitung → **Di Engine lewat `options.json`**
- Plugin mengirim `strength` (`0.0..1.0`) melalui `options.json` beserta `baseline.json` (Mode A: settingan foto saat ini).
- Engine (`engine/lookmatch/params.py:finalize_settings`) menerapkan `baseline + k × (estimasi − baseline)` sekaligus menangani kasus khusus yang tidak akurat jika diinterpolasi linear mentah di Lua:
  - **Color Grading wheels:** interpolasi vektor polar/Kartesian agar sudut hue tidak melenceng menuju merah (`0°`) ketika `strength < 100%`.
  - **`ToneCurvePV2012`:** interpolasi titik kurva terhadap kurva baseline (bukan hanya linear `[0,0,255,255]`).
  - **Safe clamping:** dilakukan konsisten di satu sumber kebenaran (`PARAM_SPECS`) sesudah scaling.

### 3. Quoting Path Windows Berspasi di `LrTasks.execute`
- Pada Windows, `LrTasks.execute(cmd)` meneruskan string ke `cmd.exe /c <cmd>`. Jika string diawali dan diakhiri `"`, `cmd.exe` membuang kutip pertama dan terakhir sehingga path berspasi (`C:\Users\<user>\Projects\LookMatch Plugin\...`) pecah.
- `Engine.buildAnalyzeCommand` membungkus seluruh perintah dengan satu pasang kutip terluar:
  `""<exe>" analyze --ref "<ref>" --target "<tgt>" --baseline "<base>" --options "<opt>" --ref-cache "<cache>" --out "<out>" 2>"<stderr>""`
- Terverifikasi lolos 100% pada `cmd.exe /c` dengan spasi di **semua** path argumen.

### 4. Undo 1 Langkah & Guard AI LrC 15.5
- Seluruh perubahan slider untuk tiap foto (termasuk `photo:updateAISettings()` bila foto memakai AI Mask/Enhance) dijalankan di dalam **satu** blok `catalog:withWriteAccessDo("LookMatch: <nama ref>", ...)` dan `photo:applyDevelopSettings(settings, "LookMatch: <nama ref>")` sehingga **1× `Ctrl+Z`** membatalkan semuanya.
- Seluruh panggilan SDK yang berpotensi *yield* dibungkus dengan `LrTasks.pcall` (bukan `pcall` biasa) agar tidak pernah memicu error *yield across C-call boundary*.

---

## 4. Hasil Verifikasi Otomatis & Performa

| Pengujian | Hasil | Rincian |
|---|---|---|
| Unit test engine (`pytest engine/tests -v`) | ✅ **26 / 26 lulus** | Termasuk 2 test baru `--ref-cache` & recovery cache korup (`8.73 s`) |
| Pemeriksaan statis seluruh 9 file Lua | ✅ **9 / 9 lulus** | Balance block/bracket/paren, tanpa `LrHttp`/`LrSocket`, tanpa `collectgarbage`, tanpa `break` di iterator `LrFileUtils` |
| E2E binary `plugin/.../bin/win/lookmatch.exe` | ✅ **Lulus** | Path berspasi penuh lewat `cmd.exe /c` |
| Waktu per foto (engine, 768 px target) | ✅ **3.13 s / foto** | Foto pertama `3.132 s`, rata-rata foto 2–20 `3.135 s` (memenuhi NFR-01 `≤ 5 s/foto`) |
| Batch 20 foto (`--ref-cache`) | ✅ **62.73 detik** | Jauh di bawah batas `< 2 menit` (estimasi + LrC export preview 768 px ~0.5–1.0 s/foto → total ~75–85 detik) |
| Kesamaan output `--ref-cache` vs tanpa cache | ✅ **Bit-identik** | `result_cached == result_uncached` |
| Jalur XMP (`US-12`) + fallback `use_xmp=false` | ✅ **Lulus** | Mengembalikan `source: "xmp"`, strip `CropTop`, lalu beralih ke `source: "pixel"` pada cache yang sama |
| Kekuatan `0%` (`FR-09`) | ✅ **Lulus** | `Exposure2012` tetap tepat di nilai baseline (`0.1`) |
| Error handling (`NFR-05`, ref hilang) | ✅ **Lulus** | Exit code `2`, `stderr.log` terisi pesan jelas, `result.json` tidak dibuat |

---

## 5. Bug / Keterbatasan Tersisa & Catatan Jujur

1. **Ukuran bundel `onedir` (207.8 MB) masih di atas target NFR-06 (`≤ 80 MB`):**
   - Penyebab utama: `cv2.pyd` (`71.3 MB`), `scipy` + `scipy.libs` (`67.0 MB`), `numpy` + `numpy.libs` (`25.9 MB`), dan `PIL` (`12.4 MB`).
   - Sesuai batasan Fase 2 (*jangan mengubah algoritma engine*), dependensi Fase 1 tidak dirombak di sini. Di **Fase 4 / Fase 6**, mengganti beberapa fungsi tipis dari `cv2`/`scipy`/`skimage` (`rgb2lab`, `gaussian_filter1d`, `PchipInterpolator`, `morphologyEx`) dengan NumPy + Pillow murni dapat memangkas ukuran ke **~35–45 MB** (memenuhi NFR-06) sekaligus menurunkan cold-start per proses dari ~2.5 s ke < 0.7 s.
2. **Overhead start-up proses per foto (~2.5 s) masih mendominasi batch:**
   - Karena `LrTasks.execute` memanggil proses OS baru untuk tiap foto, `scipy` + `cv2` di-import ulang di setiap foto sehingga waktu per foto ~3.13 s meskipun analisisnya sendiri hanya ~0.6–0.8 s. Meski batch 20 foto sudah lulus jauh di bawah 2 menit (~62.7 s engine + ~15 s export Lightroom), di **Fase 3** (fitur Batch P1) kita bisa menambahkan mode `lookmatch analyze-batch --manifest batch.json` agar 20–100 foto dianalisis dalam **1 proses Python saja** (~15–20 detik untuk 20 foto!).
3. **Preview thumbnail format WebP di dialog (`Dialog.lua`):**
   - `f:picture` di Lightroom Classic tidak merender `.webp` secara native. Untuk `.webp`, dialog menampilkan keterangan informatif sementara analisis warna tetap berjalan normal di engine (Pillow mendukung WebP).
4. **Uji target JPEG non-RAW di katalog Lightroom Classic:**
   - Cabang `IncrementalTemperature`/`IncrementalTint` sudah terpasang di engine & Lua, namun verifikasi langsung pada foto JPEG di katalog tetap perlu dilakukan saat uji pengguna di Lightroom Classic.
5. **Verifikasi langsung di Lightroom Classic:**
   - ✅ Bug UI thread di `Dialog.lua` (`LrTasks.pcall(LrPhotoInfo.fileAttributes, ...)` di dalam callback Browse/observer yang mencegah `Terapkan` aktif) ditemukan saat uji pertama dan langsung diperbaiki dengan `pcall(LrFileUtils.fileAttributes, ...)`.
   - ✅ Uji end-to-end di Lightroom Classic berjalan lancar: dialog, preview referensi, eksekusi engine, dan penerapan slider bekerja; user menilai akurasi awal sudah ~65% / bagus untuk v0.1.
   - *(Opsional sebelum Fase 3 bila belum sempat dicoba)*: uji 1× `Ctrl+Z`, uji rename sementara `lookmatch.exe` (NFR-05), dan uji batch 20 foto langsung di katalog.
