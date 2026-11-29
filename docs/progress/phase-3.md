# Laporan Serah-Terima — Fase 3: Fitur P1 (`v0.5`)

- **Tanggal:** 28 November 2026
- **Versi Plugin (`Info.lua`):** `0.5` (`major = 0, minor = 5, revision = 0, build = "v0.5"`, `engine/pyproject.toml`: `0.5.0`)
- **Target Lingkungan:** Adobe Lightroom Classic 12+ (diverifikasi terhadap spesifikasi SDK `15.5`, Windows)
- **Status:** Implementasi & verifikasi otomatis selesai ✅ — siap untuk **uji manual di Lightroom Classic** sebelum lanjut ke **Fase 4: Optimasi (v1.0)**.

---

## 1. Apa yang Sudah Dibuat

### A. Engine Python (`engine/lookmatch/`)
1. **Satu Sumber Kebenaran Pemetaan Grup Slider (`params.py`, FR-10):**
   - Menambahkan `UI_GROUP_MAP` dan `get_ui_group_keys()` untuk 5 grup UI (`tone`, `wb`, `color_grading`, `hsl` mencakup Vibrance/Saturation, dan `effects`).
   - `finalize_settings()` kini memfilter grup yang nonaktif baik pada jalur **`pixel`** maupun **`xmp`**, sehingga key milik grup yang tidak dicentang **tidak pernah** masuk ke `result.json` maupun `applyDevelopSettings()`.
   - `result.json` menyertakan `meta.group_keys` agar Lua dapat melakukan filter defensif tanpa menduplikasi daftar parameter.
2. **Perlindungan Kulit Otomatis > 3% (`config.py`, `estimators/skin.py`, `pipeline.py`, FR-11):**
   - `AnalysisOptions.skin_protect` kini mendukung `"auto"` (default baru), `True` (`"on"`), dan `False` (`"off"`).
   - Pada mode `"auto"`, engine menghitung proporsi piksel kulit target di YCrCb (`detect_skin_mask`): bila `fraction > 0.03` (> 3%), perlindungan kulit otomatis **ON** (mengeluarkan piksel kulit dari estimasi WB & Color Grading serta membatasi HSL Orange & Red ke `±15`). Bila `≤ 3%` (lanskap/arsitektur), Orange/Red tetap leluasa.
   - `result.json` melaporkan `meta.skin_fraction` dan `meta.skin_protect_applied`.
3. **Estimator Efek: Vignette & Grain (`estimators/effects.py`, PRD §9.2 #8):**
   - **`PostCropVignetteAmount`:** menghitung rasio luminance tepi/sudut terhadap pusat pada 4 kuadran sudut (TL/TR/BL/BR) dengan peredaman konsistensi sudut agar komposisi asimetris (langit terang + tanah gelap) tidak salah dianggap vignette radial.
   - **`GrainAmount`:** menghitung energi frekuensi tinggi menggunakan estimator MAD Laplacian Immerkaer 3×3 secara eksklusif pada area datar non-clipping (gradien rendah setelah Gaussian smoothing), sehingga kebal terhadap gradien mulus dan tekstur detail.
   - Terintegrasi di `pipeline.py` (Step 8) hanya saat grup `effects` dicentang, dengan clamp aman `PostCropVignetteAmount ∈ [-40, 40]` dan `GrainAmount ∈ [0, 40]`.
4. **Generator Develop Preset `.xmp` Aman (`preset.py` + CLI `export-preset`, FR-14):**
   - Subcommand baru: `lookmatch export-preset --settings <result.json> --name "<nama>" --group "LookMatch" --out "<path.xmp>"`.
   - Mengikuti seluruh pola validasi dari skill `raw-photo-lightroom-preset`:
     - Memvalidasi setiap key terhadap `PARAM_SPECS` (hanya slider hasil LookMatch; membuang crop, `CameraProfile`, `Profile`, `Look`, lens corrections, sharpening, dan key asing).
     - Memvalidasi rentang SDK dan kurva `ToneCurvePV2012` monoton `0..255` dalam format `<rdf:Seq>`.
     - Menulis `crs:Cluster="LookMatch"`, `<crs:Group>LookMatch</crs:Group>`, `<crs:Name>`, `crs:UUID`, dan `crs:ProcessVersion="15.4"`.
     - Guard keamanan penuh: wajib ekstensi `.xmp`, menolak symlink, menolak path sidecar foto (RAW/JPEG), menolak overwrite diam-diam tanpa `--force`, dan menulis secara atomik (`NamedTemporaryFile` + `fsync` + `os.replace`).

### B. Plugin Lightroom Classic (`plugin/LookMatch.lrdevplugin/`)
1. **`Info.lua`:** Versi dinaikkan ke **`v0.5`** (`0.5`).
2. **`Dialog.lua` (Ringkas dengan Tab `Utama` & `Lanjutan`):**
   - Memakai `f:tab_view` agar dialog tetap kompak (tanpa ruang kosong sisa `visible = false` di LrView):
     - **Tab Utama:** input file Referensi + Browse, opsi **Referensi dari Katalog (US-10)** (`Pakai foto terpilih pertama sebagai referensi`), preview kompak `260×135`, slider **Kekuatan**, 5 checkbox **Tiru Grup Slider** (`Tone & Kontras`, `White Balance`, `Color Grading`, `HSL & Saturasi`, `Grain/Vignette` default OFF), checkbox **Lindungi warna kulit** (default ON mode otomatis > 3%), serta checkbox **Simpan juga sebagai Preset** + nama preset (terisi otomatis dari nama referensi).
     - **Tab Lanjutan:** pilihan mode deteksi kulit (`Otomatis > 3%` / `Selalu aktif` / `Nonaktif`), perilaku metadata XMP (`Tanya` / `Selalu analisis piksel`), dan informasi lokasi preset.
   - Validasi live pada tombol **Terapkan** (nonaktif jika referensi belum valid, semua 5 grup dimatikan, atau Simpan Preset dicentang tanpa nama).
   - Seluruh opsi disimpan sebagai top-level keys di `LrPrefs`.
3. **`Engine.lua`:** Menambahkan `Engine.exportPreset()` + filter defensif di `Engine.sanitizeSettingsForApply()` menggunakan `result.meta.group_keys` dari engine (tidak ada duplikasi daftar parameter di Lua).
4. **`Preset.lua` (baru):** Menentukan direktori folder Develop Presets **`LookMatch`** secara otomatis lewat `LrApplication.developPresetFolders()` (mendukung opsi *"Store presets with this catalog"*) dengan fallback ke `%APPDATA%\Adobe\CameraRaw\Settings\LookMatch\` (Windows) / `~/Library/Application Support/Adobe/CameraRaw/Settings/LookMatch/` (macOS), memilih nama file unik `(2)`, `(3)` jika bentrok, dan menulis `.xmp` lewat `Engine.exportPreset()`.
5. **`LookMatch.lua` (Batch Matang + Katalog Ref + Preset):**
   - Mendukung **Referensi dari Katalog (US-10)**: saat dicentang (≥ 2 foto terpilih), foto pertama diekspor preview 768 px sebagai referensi, lalu diterapkan ke foto ke-2 sampai terakhir.
   - **Batch matang:** progress per foto (`Foto i/N: <nama> — tahap...`), pengecekan `progress:isCanceled()` di 4 titik tiap foto (termasuk pada `session:renditions{ progressScope = progress, stopIfCanceled = true }`), isolasi error tiap foto dalam `LrTasks.pcall` agar 1 foto gagal tidak menghentikan foto lain, pembersihan subfolder temp per foto segera, serta ringkasan akhir terstruktur (`"18 berhasil, 2 gagal: ..."` atau ringkasan pembatalan).
   - Menyimpan Develop Preset `.xmp` sekali dari hasil foto pertama yang berhasil diterapkan bila user mencentang opsi Preset.
6. **`bin/win/lookmatch.exe`:** Dibangun ulang via PyInstaller (`onedir`, `207.9 MB`) dan disalin ke folder plugin.

### C. Dokumentasi
- **`docs/user-guide.md`:** Diperbarui lengkap untuk `v0.5` (grup slider, lindungi kulit otomatis, Grain/Vignette, simpan preset `.xmp` di folder LookMatch, batch + batal, referensi dari katalog, dan tab Lanjutan).

---

## 2. Keputusan Teknis Penting

### 1. Kenapa Preset Menggunakan File `.xmp` (Bukan `LrApplication.addDevelopPresetForPlugin`)
Berdasarkan verifikasi SDK Lightroom Classic (`lrc-sdk.md` §7 *Plugin Develop Presets*):
- `LrApplication.addDevelopPresetForPlugin(_PLUGIN, name, settings)` menyimpan preset di folder internal tersembunyi **"Plugin Develop Presets"** — preset tersebut **tidak pernah muncul di panel Presets** Lightroom Classic dan tidak bisa diambil lewat `developPresetByUuid`.
- Untuk memenuhi kriteria FR-14 (*"muncul di panel Presets di folder LookMatch, dan saat diterapkan ke foto lain hasilnya sama"*), LookMatch menulis file `.xmp` Camera Raw PV `15.4` tervalidasi ke folder user presets `CameraRaw/Settings/LookMatch/` melalui engine `export-preset`.

### 2. Pemetaan Grup Tunggal Tanpa Duplikasi
- Seluruh definisi parameter ↔ grup hanya ada di `engine/lookmatch/params.py` (`PARAM_SPECS` + `UI_GROUP_MAP`).
- Engine memfilter grup sebelum menulis `result.json` **dan** menyertakan `meta.group_keys`, sehingga `Engine.lua` dapat memvalidasi ulang secara defensif tanpa memelihara salinan daftar 60+ nama parameter di Lua.

### 3. Dialog Ringkas via `f:tab_view`
- Di `LrView`, properti `visible = false` tetap menyisakan ruang layout kosong. Karena itu opsi sekunder (mode deteksi kulit rinci, kebijakan XMP, info preset) diletakkan di tab **Lanjutan** pada `f:tab_view`, menjaga tab **Utama** tetap ringkas sesuai wireframe PRD §6.

---

## 3. Hasil Verifikasi Otomatis

| Pengujian | Level Validasi | Hasil | Rincian |
|---|---|---|---|
| Unit test engine (`pytest engine/tests -v`) | Generator / Unit | ✅ **46 / 46 lulus** (`15.77 s`) | +20 test baru: `test_effects.py` (5), `test_groups_and_preset.py` (12), perluasan `test_skin.py` (+3: auto >3%, potret vs ref bertint hijau, eksklusi kulit dari WB/CG) |
| Build PyInstaller (`build_exe.py --mode onedir`) | Binary | ✅ **Lulus** (`207.9 MB`) | Tersinkron ke `plugin/LookMatch.lrdevplugin/bin/win/` |
| Audit statis seluruh file Lua | Statis | ✅ **10 / 10 file lulus** | Block/bracket seimbang, tanpa `collectgarbage`/`LrHttp`/`LrSocket`, versi `Info.lua = v0.5` |
| E2E `lookmatch.exe analyze` via `cmd.exe /c` (path berspasi) | E2E Binary | ✅ **Lulus** | `skin_protect="auto"` aktif pada potret (`skin_protect=True`), grup `wb=False` nol key WB, `PostCropVignetteAmount=-27`, `GrainAmount=25`, `|HueAdjustmentOrange| <= 15` |
| E2E `lookmatch.exe export-preset` via `cmd.exe /c` | Parser & Generator | ✅ **Lulus** | XML valid (`ET.fromstring`), `Cluster/Group="LookMatch"`, tanpa `Crop*`/`CameraProfile`/`Temperature` (WB off), roundtrip penuh lewat `parse_xmp_crs_settings` |

---

## 4. Checklist Uji Manual di Lightroom Classic (Perlu Verifikasi User)

Karena verifikasi visual & integrasi runtime Lightroom Classic memerlukan sesi Lightroom Classic aktif, berikut 4 skenario uji untuk menutup seluruh kriteria selesai Fase 3:

- [ ] **Reload plugin ke `v0.5`:** Di *File > Plug-in Manager*, klik **Reload Plug-in** dan pastikan versi menampilkan **`0.5`**.
- [ ] **Uji FR-10 (Grup Slider):** Gunakan `LookMatch Dev: Dump Develop Settings` sebelum & sesudah menjalankan LookMatch dengan salah satu grup dimatikan (mis. matikan **White Balance** atau **Tone & Kontras**). Pastikan slider pada grup yang dimatikan persis sama dengan baseline.
- [ ] **Uji FR-11 (Lindungi Kulit — 3 Potret):** Uji pada 3 foto potret dengan referensi bergaya kuat (termasuk referensi bertint hijau/dingin). Pastikan warna kulit tetap natural dan `Hue/Sat/Lum Orange/Red` tidak melebihi `±15`.
- [ ] **Uji FR-14 (Simpan sebagai Preset):** Centang *Simpan juga sebagai Preset*, jalankan LookMatch, lalu cek panel **Presets > LookMatch** *(restart Lightroom Classic bila folder baru belum otomatis termuat)*. Terapkan preset tersebut ke foto lain dan pastikan hasilnya konsisten tanpa mengubah crop/profil/lensa.
- [ ] **Uji Batch 50 Foto + Pembatalan:** Pilih ~50 foto, jalankan LookMatch, lalu klik tombol **X** pada progress bar di tengah proses (mis. foto ke-10). Pastikan proses berhenti bersih, muncul ringkasan jumlah berhasil/tersisa, dan folder `%TEMP%\LookMatch_Session_*` terhapus.
- [ ] *(Opsional US-10)* Pilih 2+ foto, centang **"Pakai foto terpilih pertama sebagai referensi"**, dan pastikan look foto pertama ditransfer ke foto lainnya.

---

## 5. Kesiapan Masuk Fase 4 (Optimasi & v1.0)

Seluruh fitur P1 sudah terpasang di kontrak engine ↔ plugin. Catatan & temuan uji nyata dari pengguna untuk **Fase 4**:
1. **Simulator diferensiabel & closed-loop (FR-15):** Dapat memanfaatkan infrastruktur `exportPreview768` + `applyDevelopSettings` yang sudah terisolasi bersih di `LookMatch.lua`, sekaligus memperbaiki ketidakcocokan antara estimasi relatif dan slider baseline non-nol (`Tone`/`Whites`/`ToneCurve`).
2. **Parameter "Nuansa" yang krusial untuk gaya *dreamy/pastel portrait* (temuan uji Foto 1–5):**
   - **Presence (`Clarity2012`, `Texture`, `Dehaze`):** Referensi memakai `Clarity = -42` untuk nuansa lembut/dreamy. Di v0.5 belum masuk `PARAM_SPECS` (target v2+ di PRD §10) sehingga terabaikan baik di analisis piksel maupun XMP.
   - **RGB Channel Curves (`ToneCurvePV2012Red/Green/Blue`) & *Lifted Blacks*:** Referensi memakai kurva per-channel R/G/B serta *matte black lift* tinggi (`y(0) ≈ 45–50`), sedangkan v1 baru mengestimasi master curve dengan batas konservatif `TONE_CURVE_MAX_BLACK_LIFT = 24` dan syarat `p_lo_t < 20`.
   - **Batas Kulit Asimetris (FR-11 refinement):** Pada potret *bright pastel*, `LuminanceAdjustmentOrange` sering diangkat (`+30..+35`). Di Fase 4 sebaiknya pisahkan batas lindungi kulit: **Hue Orange/Red tetap ketat `±15`**, sedangkan **Luminance Orange positif** dapat sedikit lebih longgar agar kulit cerah tetap tercapai tanpa menggeser rona warna kulit.
3. **Performa batch & ukuran bundel (NFR-01 / NFR-06):** Ukuran `onedir` saat ini `207.9 MB` (masih di atas target 80 MB karena `cv2`/`scipy`/`skimage`), dan tiap foto masih memicu cold-start proses baru. Di Fase 4/6, menambahkan mode `analyze-batch` atau memangkas dependensi berat akan mempercepat batch 50–100 foto secara drastis sekaligus menurunkan ukuran bundel.
