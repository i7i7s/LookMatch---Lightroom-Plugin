<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/lookmatch-logo.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/lookmatch-logo-light.svg">
    <img alt="Logo LookMatch" src="assets/branding/lookmatch-logo-light.svg" width="520">
  </picture>

  <h1>LookMatch</h1>

  <p><strong>Color grading berbasis foto referensi untuk Adobe Lightroom Classic. 100% offline, slider Develop yang tetap bisa diedit, dan undo sekali klik.</strong></p>

  <p>
    <a href="README.md">English</a> | <strong>Bahasa Indonesia</strong>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Versi-0.5.0-F97316?style=flat-square" alt="Versi 0.5.0">
    <img src="https://img.shields.io/badge/Lightroom%20Classic-12.0%2B-31A8FF?style=flat-square&logo=adobelightroomclassic&logoColor=white" alt="Adobe Lightroom Classic 12.0+">
    <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D4?style=flat-square&logo=windows&logoColor=white" alt="Windows 10/11">
    <img src="https://img.shields.io/badge/Lua-5.1-2C2D72?style=flat-square&logo=lua&logoColor=white" alt="Lua 5.1">
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/Privasi-100%25%20Offline-14B8A6?style=flat-square" alt="100% Offline">
    <img src="https://img.shields.io/badge/Lisensi-MIT-22C55E?style=flat-square" alt="Lisensi MIT">
  </p>

  <p>
    <a href="#panduan-instalasi">Instalasi</a> •
    <a href="#cara-penggunaan">Cara Penggunaan</a> •
    <a href="#cara-kerja">Cara Kerja</a> •
    <a href="#tech-stack">Tech Stack</a> •
    <a href="#roadmap">Roadmap</a> •
    <a href="#panduan-kontribusi">Kontribusi</a>
  </p>
</div>

---

## Ringkasan Proyek

**LookMatch** adalah plugin open-source untuk **Adobe Lightroom Classic** yang dipadukan dengan engine computer vision Python lokal. Cukup pilih satu foto referensi dengan color grading yang Anda sukai (baik file JPEG/PNG/WebP dari komputer maupun foto lain yang sudah diedit di katalog Lightroom), lalu LookMatch akan memperkirakan nilai slider Develop Lightroom asli untuk meniru tone, kontras, white balance, color grading, dan keseimbangan HSL ke foto RAW atau JPEG Anda.

Berbeda dari filter tertutup atau LUT 3D yang terkunci, LookMatch langsung menuliskan hasil ke **parameter Develop standar Lightroom Classic**. Setiap hasil tetap bisa Anda ubah lagi dengan bebas, bersifat non-destruktif, tercatat sebagai satu langkah di panel History, dan bisa dibatalkan hanya dengan satu kali `Ctrl+Z` (atau `Cmd+Z`). Seluruh proses berjalan lokal di komputer Anda tanpa unggah ke cloud.

> **Penafian:** LookMatch adalah proyek open-source independen dan tidak berafiliasi dengan, didukung oleh, atau disponsori oleh Adobe Inc. Adobe dan Lightroom Classic adalah merek dagang terdaftar milik Adobe Inc.

---

## Mengapa LookMatch?

Fotografer sering mengumpulkan inspirasi warna dari editorial, potongan film, atau portofolio di internet, tetapi harus menghabiskan 15 sampai 30 menit menggeser puluhan slider secara manual di Reference View Lightroom dengan cara coba-coba.

| Tantangan | Solusi dari LookMatch |
|---|---|
| **Foto referensi dari internet tidak punya metadata edit** | Menganalisis kurva luminance tingkat piksel, kromatisitas near-neutral, tint per zona, dan distribusi HSL per band di ruang warna CIELAB, serta otomatis mengecek metadata XMP `crs:` bawaan lebih dulu bila tersedia. |
| **Isi adegan foto berbeda dengan foto Anda** | Alih-alih menyalin warna rata-rata mentah (yang gagal saat meniru referensi pantai ke foto potret jalanan), LookMatch memberi bobot lebih pada piksel near-neutral untuk White Balance & Color Grading, dan hanya menyesuaikan band HSL yang muncul di kedua foto. |
| **LUT terkunci & aplikasi pihak ketiga memutus alur kerja** | Menghasilkan slider Develop asli Lightroom Classic dan file Develop Preset `.xmp` bersih langsung di dalam katalog Anda tanpa perlu pindah aplikasi. |
| **Color matching merusak warna kulit pada potret** | Deteksi kulit otomatis berbasis YCrCb melindungi wajah saat area kulit melebihi 3% frame, mengeluarkan piksel kulit dari estimasi WB/Color Grading, serta membatasi pergeseran HSL Orange/Red. |
| **Privasi & bebas biaya langganan** | Berjalan 100% offline di komputer lokal. Tanpa akun, tanpa telemetri, dan tidak ada foto yang dikirim ke mana pun. |

---

## Fitur Utama

- **Estimasi Referensi ke Slider (Pipeline CIELAB):** Memperkirakan Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Tone Curve (`ToneCurvePV2012`), White Balance (`Temperature`/`Tint` untuk RAW atau `IncrementalTemperature`/`IncrementalTint` untuk non-RAW), Color Grading 3 zona (Shadows/Midtones/Highlights + Blending/Balance), 8 band HSL (Hue, Saturation, Luminance), Vibrance, Saturation, serta Post-Crop Vignette & Film Grain opsional.
- **Slider Asli yang Bisa Diedit & Undo 1 Langkah:** Menerapkan perubahan lewat `photo:applyDevelopSettings()` dalam satu transaksi `catalog:withWriteAccessDo`, tercatat di History sebagai `LookMatch: <nama referensi>`. Tekan `Ctrl+Z` sekali untuk membatalkan semuanya dengan bersih.
- **Kontrol Kekuatan (`0–100%`):** Mengatur seberapa kuat hasil grading dicampurkan ke baseline foto saat ini (`final = baseline + k × (estimasi − baseline)`), dengan nilai bawaan `80%`.
- **Pemilihan Grup Slider:** Pilih kombinasi bebas dari 5 grup (**Tone & Kontras**, **White Balance**, **Color Grading**, **HSL & Saturasi**, **Grain/Vignette**). Grup yang tidak dicentang tidak disentuh sama sekali, baik di sisi engine Python maupun plugin Lua.
- **Perlindungan Warna Kulit Otomatis:** Masker kulit YCrCb bawaan (`Otomatis > 3%`, `Selalu aktif`, atau `Nonaktif`) menjaga warna kulit potret tetap natural meskipun referensi memiliki tint kuat.
- **Referensi dari Katalog Lightroom:** Pilih 2 foto atau lebih di Lightroom Classic, lalu gunakan foto pertama yang dipilih sebagai referensi untuk foto lainnya tanpa perlu mencari file di disk.
- **Jalan Pintas Metadata XMP Bawaan:** Mendeteksi metadata Lightroom/Camera Raw (`crs:`) di dalam foto referensi dan menanyakan apakah Anda ingin memakai settingan asli tersebut atau tetap menjalankan analisis piksel.
- **Batch Processing dengan Cache Referensi & Batal Aman:** Proses puluhan foto sekaligus dalam satu sesi. Statistik referensi di-cache (`.npz`) setelah foto pertama, error per foto diisolasi agar satu file bermasalah tidak menghentikan batch, dan tombol batal langsung membersihkan seluruh file sementara.
- **Ekspor Develop Preset `.xmp` Bersih:** Simpan hasil look sebagai file Develop Preset `.xmp` tervalidasi Camera Raw PV `15.4` di grup preset **LookMatch**, yang hanya berisi slider warna/tone hasil LookMatch (tanpa crop, profil kamera, lens corrections, atau local mask).
- **CLI Mandiri & Simulator:** Developer dan pengguna lanjutan dapat menjalankan `lookmatch analyze`, `lookmatch simulate`, dan `lookmatch export-preset` langsung dari terminal.

---

## Cara Kerja

LookMatch memisahkan tugas antara **plugin Lua 5.1 di Lightroom Classic** dan **engine computer vision Python** yang dibundel mandiri lewat PyInstaller. Keduanya berkomunikasi lewat folder sesi sementara dan file JSON, tanpa server lokal, tanpa port jaringan, dan tanpa koneksi internet.

```mermaid
flowchart LR
  subgraph LR["Adobe Lightroom Classic (Plugin Lua 5.1)"]
    UI["Dialog.lua<br/>(Referensi, Kekuatan, Grup,<br/>Lindungi Kulit, Preset)"]
    CTRL["LookMatch.lua<br/>(Loop Batch, Progress, Undo)"]
    EXP["LrExportSession<br/>(Preview sRGB 768px)"]
    APPLY["applyDevelopSettings()<br/>+ Preset.lua (.xmp)"]
  end

  subgraph TEMP["Folder Sesi Sementara (Otomatis Dihapus)"]
    FILES["preview.jpg • baseline.json<br/>options.json • ref_cache.npz<br/>result.json"]
  end

  subgraph ENG["LookMatch Engine (Python 3.11 / PyInstaller)"]
    XMP["1. Cek XMP crs:"]
    CV["2. Pipeline CIELAB + YCrCb<br/>(Masker Kulit → Tone → WB →<br/>Color Grading → Sat → HSL → Efek)"]
    CLAMP["3. Blending Kekuatan,<br/>Safe Clamping & Filter Grup"]
  end

  UI --> CTRL
  CTRL --> EXP --> FILES
  CTRL -- "LrTasks.execute()" --> XMP
  FILES --> XMP
  XMP -- "Tanpa XMP / Mode Piksel" --> CV --> CLAMP
  XMP -- "Pakai XMP Bawaan" --> CLAMP
  CLAMP --> FILES --> APPLY
```

### Pipeline Computer Vision (Engine v0.5)

1. **Pra-proses:** Memperkecil preview referensi dan target ke sisi panjang `512 px`, mengubah sRGB ke CIELAB, dan membuang piksel clipping (`L* < 1` atau `L* > 99`).
2. **Masker Kulit:** Mendeteksi area kulit di ruang YCrCb dengan penjaga kroma RGB (`R - B >= 18`). Pada mode `auto`, perlindungan otomatis aktif ketika proporsi kulit target melebihi `3%`.
3. **Tone & Kontras:** Melakukan histogram matching CDF L\* yang dihaluskan untuk memperkirakan `Exposure2012`, `Contrast2012`, `Highlights2012`, `Shadows2012`, `Whites2012`, `Blacks2012`, dan kurva residual monoton 5 sampai 7 titik pada `ToneCurvePV2012`.
4. **White Balance Global:** Membandingkan piksel midtone near-neutral berbobot kroma (`a*`, `b*`) untuk memperkirakan `Temperature` / `Tint` (RAW) atau `IncrementalTemperature` / `IncrementalTint` (non-RAW).
5. **Color Grading 3 Zona:** Membagi piksel ke Shadows (`L* < 30`), Midtones (`30–70`), dan Highlights (`L* > 70`) untuk menghitung vektor hue dan saturasi roda Color Grading Lightroom.
6. **Saturasi & Vibrance Global:** Membandingkan persentil kroma untuk memisahkan pengangkatan warna lembut (`Vibrance`) dari pergeseran saturasi menyeluruh (`Saturation`).
7. **HSL per Band (8 Band):** Mengukur selisih median Hue, Saturation, dan Luminance pada Red, Orange, Yellow, Green, Aqua, Blue, Purple, dan Magenta, lalu hanya mengubah band yang cukup hadir (`>= 2%`) di kedua foto.
8. **Efek Opsional:** Memperkirakan `PostCropVignetteAmount` (rasio luminance sudut ke pusat dengan peredaman simetri kuadran) dan `GrainAmount` (estimator MAD Laplacian Immerkaer 3×3 pada area datar).
9. **Pasca-proses:** Menerapkan skala kekuatan, batas aman SDK, batas warna kulit Orange/Red (`±15`), dan filter grup sebelum menulis `result.json`.

---

## Tangkapan Layar / Demo

<div align="center">
  <img src="assets/branding/social-preview.png" alt="Gambaran Visual LookMatch" width="100%">
</div>

> **Catatan Screenshot Lightroom Langsung:** Gambar di atas menggambarkan arsitektur dan alur slider LookMatch. Tangkapan layar perbandingan *before/after* serta dialog plugin asli di Lightroom Classic dapat ditambahkan ke folder `assets/screenshots/` saat rilis publik dikemas.
>
> Anda juga dapat membuat strip perbandingan `Referensi | Target | Hasil LookMatch` secara lokal lewat simulator bawaan:
> ```powershell
> lookmatch simulate --ref path/to/ref.jpg --target path/to/target.jpg --settings result.json --compare --out compare.jpg
> ```

---

## Tech Stack

### Bahasa Pemrograman
![Lua 5.1](https://img.shields.io/badge/Lua-5.1-2C2D72?style=flat-square&logo=lua&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)

### Framework & Library
![NumPy](https://img.shields.io/badge/NumPy-%E2%89%A51.26-013243?style=flat-square&logo=numpy&logoColor=white)
![Pillow](https://img.shields.io/badge/Pillow-%E2%89%A510.2-3776AB?style=flat-square)
![SciPy](https://img.shields.io/badge/SciPy-%E2%89%A51.12%20(dev)-8CAAE6?style=flat-square&logo=scipy&logoColor=white)

- **Inti Engine Python:** `numpy` (perhitungan ruang warna CIELAB/YCrCb & CDF matching), `Pillow` (pemuatan gambar, orientasi EXIF, resize, strip perbandingan), pustaka standar Python (`argparse`, `json`, `xml.etree.ElementTree`, `dataclasses`, `pathlib`, `tempfile`, `uuid`).
- **Inti Plugin Lua:** Murni Lua 5.1 tanpa dependensi eksternal, termasuk encoder/decoder `JSON.lua` yang aman untuk sandbox Lightroom.

### Adobe Lightroom SDK / API
![Lightroom Classic SDK](https://img.shields.io/badge/Lightroom%20Classic%20SDK-12.0%2B%20(PV%2015.4)-31A8FF?style=flat-square&logo=adobelightroomclassic&logoColor=white)

- Menggunakan `LrApplication`, `LrBinding`, `LrCatalog`, `LrDate`, `LrDialogs`, `LrExportSession`, `LrFileUtils`, `LrFunctionContext`, `LrLogger`, `LrPathUtils`, `LrPrefs`, `LrProgressScope`, `LrTasks`, dan `LrView`.
- Menghasilkan file Develop Preset `.xmp` tervalidasi Camera Raw Process Version `15.4`.

### Alat Pengembangan
![pytest](https://img.shields.io/badge/pytest-%E2%89%A58.0-0A9EDC?style=flat-square&logo=pytest&logoColor=white)
![LuaLS](https://img.shields.io/badge/LuaLS-Type%20Checked-2C2D72?style=flat-square&logo=lua&logoColor=white)

- `pytest` untuk unit test dan contract test engine (`46` pengujian otomatis pada 11 modul test).
- `LuaLS` (`lua-language-server`) yang dikonfigurasi lewat [`.luarc.json`](.luarc.json) dengan type stubs [`lightroom-sdk-types`](tools/lightroom-sdk-types/) untuk 59 modul SDK Lightroom Classic.

### Alat Build & Pengemasan
![PyInstaller](https://img.shields.io/badge/PyInstaller-%E2%89%A56.0-FFCC00?style=flat-square&logoColor=black)
![setuptools](https://img.shields.io/badge/setuptools-%E2%89%A568.0-3776AB?style=flat-square)

- `setuptools` & `wheel` (`engine/pyproject.toml`) untuk manajemen paket Python.
- `PyInstaller` (`engine/build_exe.py`) untuk mengompilasi `lookmatch.exe` mandiri (`onedir` atau `onefile`) agar pengguna akhir tidak perlu memasang Python.

### Dependensi Eksternal
- **Adobe Lightroom Classic 12.0+** (terverifikasi pada `15.5` dengan Process Version `15.4`).
- Tidak memerlukan API cloud, koneksi internet, maupun database eksternal.

---

## Persyaratan Sistem

| Kebutuhan | Minimum / Didukung | Catatan |
|---|---|---|
| **Aplikasi Host** | Adobe Lightroom Classic **12.0+** | Terverifikasi pada Lightroom Classic `15.5` (PV `15.4`). Lightroom Cloud / Mobile tidak didukung karena tidak memiliki SDK plugin Develop. |
| **Sistem Operasi** | **Windows 10 / 11 (64-bit)** | Target build utama (`bin/win/lookmatch.exe`). Path Lua untuk macOS sudah disiapkan, sedangkan build binary macOS resmi dijadwalkan pada Fase 6. |
| **Python (Hanya Build dari Source)** | **Python 3.11+** | Hanya dibutuhkan jika membangun engine dari source code atau menjalankan CLI langsung. Tidak diperlukan saat memakai paket rilis jadi. |
| **Format Referensi Didukung** | `.jpg`, `.jpeg`, `.png`, `.webp` (maks. 50 MP) | WebP tetap dapat dianalisis warnanya, namun thumbnail preview pada dialog Lightroom hanya menampilkan JPEG/PNG. |
| **Foto Target Didukung** | RAW, DNG, JPEG, TIFF, HEIC | Bekerja pada seluruh foto di katalog, dengan hasil paling optimal pada file **RAW / DNG**. |

---

## Panduan Instalasi

### Persiapan Sebelum Instalasi

1. Pastikan **Adobe Lightroom Classic** (versi 12.0 atau lebih baru) sudah terpasang.
2. Jika memasang langsung dari source code, pasang **Python 3.11+** (dan opsional [`uv`](https://docs.astral.sh/uv/) untuk pembuatan virtual environment yang lebih cepat).

---

### Opsi A: Windows (Build & Pasang dari Source Code)

1. **Clone repository:**
   ```powershell
   git clone https://github.com/i7i7s/LookMatch---Lightroom-Plugin.git
   cd LookMatch---Lightroom-Plugin
   ```

2. **Buat virtual environment Python dan pasang dependensi:**
   ```powershell
   python -m venv engine\.venv
   engine\.venv\Scripts\pip install -e "engine[dev,build]"
   ```
   *(Atau memakai `uv`: `uv venv engine\.venv --python 3.11 && uv pip install --python engine\.venv\Scripts\python.exe -e "engine[dev,build]"`)*

3. **Build executable engine mandiri (`lookmatch.exe`):**
   ```powershell
   engine\.venv\Scripts\python.exe engine\build_exe.py
   ```
   Perintah ini membangun bundel PyInstaller mode `onedir` dan otomatis menyalinnya ke `plugin\LookMatch.lrdevplugin\bin\win\`.

4. **Verifikasi binary engine hasil build:**
   ```powershell
   plugin\LookMatch.lrdevplugin\bin\win\lookmatch.exe --help
   ```

5. **Tambahkan plugin ke Adobe Lightroom Classic:**
   - Buka **Adobe Lightroom Classic**.
   - Buka menu **File > Plug-in Manager...** (pintasan: `Ctrl + Alt + Shift + ,`).
   - Klik tombol **Add** di pojok kiri bawah.
   - Pilih folder `plugin\LookMatch.lrdevplugin`, lalu klik **Select Folder**.

6. **Aktifkan dan pastikan berhasil berjalan:**
   - Pastikan **LookMatch** muncul di daftar sebelah kiri dengan indikator hijau (**Installed and running**) dan versi **`0.5`**.
   - Klik **Done**.
   - Pastikan menu **File > Plug-in Extras > LookMatch...** dan **Library > Plug-in Extras > LookMatch...** sudah muncul.

> **Catatan Windows Defender / Antivirus:** Executable PyInstaller yang belum ditandatangani (unsigned) kadang ditandai atau dikarantina antivirus. Jika muncul pesan *"Engine Tidak Ditemukan"*, tambahkan pengecualian (exclusion) untuk folder `plugin\LookMatch.lrdevplugin\bin\win\`.

---

### Opsi B: Paket Rilis Siap Pakai (Saat Tersedia)

1. Unduh dan ekstrak arsip zip `LookMatch.lrplugin` terbaru ke folder permanen (misalnya `Documents\Lightroom Plugins\LookMatch.lrplugin`).
2. Buka **Adobe Lightroom Classic** > **File > Plug-in Manager...** > **Add**.
3. Pilih folder `LookMatch.lrplugin` hasil ekstrak, pastikan status hijau **Installed and running**, lalu klik **Done**.

---

### Catatan untuk macOS

Bridge Lua pada LookMatch (`Engine.lua` dan `Preset.lua`) sudah mendukung resolusi path macOS (`bin/mac/lookmatch` dan `~/Library/Application Support/Adobe/CameraRaw/Settings/LookMatch/`), sementara build binary macOS resmi dan code signing dijadwalkan pada **Fase 6**. Developer di macOS dapat menjalankan engine Python langsung lewat CLI (`pip install -e engine`) atau memaketkan `engine/pyinstaller_entry.py` dengan PyInstaller ke `plugin/LookMatch.lrdevplugin/bin/mac/lookmatch`.

---

## Mulai Cepat (Getting Started)

1. Buka katalog di **Adobe Lightroom Classic** dan pilih satu foto RAW dengan eksposur yang cukup baik.
2. Simpan satu foto referensi JPEG/PNG dengan color grading yang Anda sukai ke komputer.
3. Buka **File > Plug-in Extras > LookMatch...**, klik **Browse...** untuk memilih foto referensi, biarkan kekuatan bawaan **80%** dan **Lindungi warna kulit** aktif, lalu klik **Terapkan**.
4. Buka modul **Develop** (`D`) untuk melihat slider yang diubah LookMatch, atau tekan `Ctrl+Z` untuk membandingkan sebelum dan sesudah secara instan.

*(Uji cepat opsional lewat CLI tanpa Lightroom Classic:)*
```powershell
engine\.venv\Scripts\python.exe -m lookmatch.cli analyze ^
  --ref path\to\reference.jpg ^
  --target path\to\target_preview.jpg ^
  --out result.json
```

---

## Cara Penggunaan

### Langkah 1: Persiapan
- Di modul **Library** (Grid/Filmstrip) atau **Develop**, pilih **1 atau lebih foto** yang ingin diberi color grading (disarankan RAW/DNG).
- Jika foto target terlalu gelap atau terlalu terang, rapikan eksposur dasarnya lebih dulu karena LookMatch memakai settingan foto saat ini sebagai baseline (**Mode A**).

### Langkah 2: Membuka Plugin
- Jalankan LookMatch dari salah satu menu berikut:
  - **File > Plug-in Extras > LookMatch...**
  - **Library > Plug-in Extras > LookMatch...**

### Langkah 3: Memilih Fitur & Opsi
Pada tab **Utama**:
- **Referensi:** Klik **Browse...** untuk memilih file `.jpg`, `.jpeg`, `.png`, atau `.webp`.
  - *Referensi dari Katalog (opsional):* Jika Anda memilih **2 foto atau lebih**, centang **"Pakai foto terpilih pertama sebagai referensi"** untuk meniru look foto pertama ke foto-foto lainnya.
- **Kekuatan (`0–100%`):** Mengatur seberapa kuat hasil grading diterapkan terhadap baseline foto Anda (bawaan: **80%**).
- **Tiru Grup Slider:** Pilih grup panel Develop yang ingin disalin:
  - **Tone & Kontras**: Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Tone Curve.
  - **White Balance**: Temperature & Tint (atau Incremental WB untuk JPEG/non-RAW).
  - **Color Grading**: Shadows, Midtones, Highlights, Blending, Balance.
  - **HSL & Saturasi**: 8 band HSL + Vibrance & Saturation.
  - **Grain/Vignette** *(bawaan nonaktif)*: Post-Crop Vignette & Film Grain.
- **Lindungi warna kulit:** Aktif secara bawaan (`Otomatis > 3%` area kulit).
- **Simpan juga sebagai Preset:** Centang lalu isi nama preset jika ingin menyimpan file `.xmp` bersih ke folder preset **LookMatch**.

### Langkah 4: Menjalankan Proses
- Klik **Terapkan**.
- Jika JPEG referensi menyimpan metadata edit Lightroom (`crs:`), LookMatch akan menanyakan apakah Anda ingin memakai settingan asli tersebut atau tetap menganalisis piksel.
- Pantau progres di pojok kiri atas Lightroom (`Foto i/N`). Anda dapat menekan tombol **X** kapan saja untuk membatalkan batch secara aman tanpa merusak katalog atau menyisakan file sementara.

### Langkah 5: Melihat & Menyempurnakan Hasil
- Buka modul **Develop** (`D`) untuk menyempurnakan slider satu per satu sesuai selera.
- Cek panel **History** (`F7`) untuk melihat entri tunggal `LookMatch: <nama referensi>`.
- Tekan **`Ctrl+Z`** sekali untuk membatalkan seluruh perubahan LookMatch pada foto aktif.
- Jika opsi simpan preset aktif, buka panel **Presets > LookMatch** *(restart Lightroom Classic sekali jika folder preset baru belum langsung muncul)*.

---

## Konfigurasi

### Preferensi Plugin (Dialog & `LrPrefs`)
LookMatch otomatis mengingat pilihan terakhir Anda antar sesi melalui `LrPrefs`:
- Path file referensi & opsi referensi katalog
- Persentase Kekuatan (`0–100`)
- Pilihan 5 grup slider (`tone`, `wb`, `color_grading`, `hsl`, `effects`)
- **Tab Lanjutan:**
  - **Mode Deteksi Kulit:** `Otomatis (> 3%)` *(disarankan)*, `Selalu aktif`, atau `Nonaktif`
  - **Metadata XMP Referensi:** `Tanya jika ada settingan asli` *(bawaan)* atau `Abaikan XMP, selalu analisis piksel`

### Konfigurasi Engine (`options.json` & `config.py`)
Saat menjalankan CLI (`lookmatch analyze --options options.json`), Anda dapat memberikan file JSON seperti berikut:

```json
{
  "strength": 0.8,
  "skin_protect": "auto",
  "use_xmp": true,
  "is_raw": true,
  "groups": {
    "tone": true,
    "wb": true,
    "color_grading": true,
    "hsl": true,
    "effects": false
  }
}
```

Seluruh konstanta algoritma (batas zona luminance, bobot kroma near-neutral, rentang masker kulit, peredaman kurva, dan batas aman slider) dipusatkan di [`engine/lookmatch/config.py`](engine/lookmatch/config.py) dan [`engine/lookmatch/params.py`](engine/lookmatch/params.py).

---

## Struktur Proyek

```text
LookMatch---Lightroom-Plugin/
├── assets/
│   └── branding/                  # Logo SVG/PNG, ikon, versi monokrom & social preview 1280×640
├── docs/
│   ├── develop-params.md          # Referensi parameter Lightroom Classic 15.5 (PV 15.4) terverifikasi
│   ├── install-dev.md             # Panduan build, reload & debugging developer
│   ├── user-guide.md              # Panduan pengguna (Bahasa Indonesia, v0.5)
│   └── progress/                  # Laporan serah-terima Fase 0 sampai 3
├── engine/
│   ├── lookmatch/
│   │   ├── estimators/            # Estimator CV modular (tone, wb, color_grading, hsl, saturation, skin, effects)
│   │   ├── cache.py               # Cache statistik referensi .npz untuk batch cepat
│   │   ├── cli.py                 # Entrypoint CLI (analyze, simulate, export-preset)
│   │   ├── config.py              # Konstanta & threshold algoritma terpusat
│   │   ├── io.py                  # Pemuatan gambar & konversi sRGB/CIELAB/HSV/YCrCb
│   │   ├── metrics.py             # Metrik Sliced Wasserstein Distance (SWD) per zona
│   │   ├── params.py              # Sumber kebenaran tunggal parameter SDK Lightroom & clamping
│   │   ├── pipeline.py            # Orkestrator pipeline analisis end-to-end
│   │   ├── preset.py              # Generator Develop Preset .xmp Camera Raw PV 15.4 tervalidasi
│   │   ├── simulate.py            # Simulator preview & pembuat strip perbandingan
│   │   └── xmp.py                 # Parser metadata XMP crs: bawaan
│   ├── tests/                     # 11 modul test pytest (46 unit & contract test)
│   ├── build_exe.py               # Script build PyInstaller & sinkronisasi bin/ plugin
│   ├── eval.py                    # Runner evaluasi batch SWD (pasangan nyata & sintetis)
│   ├── pyinstaller_entry.py       # Wrapper entrypoint PyInstaller
│   └── pyproject.toml             # Metadata paket Python & dependensi
├── plugin/
│   └── LookMatch.lrdevplugin/
│       ├── Info.lua               # Manifest plugin Lightroom Classic (SDK 12.0+, v0.5)
│       ├── LookMatch.lua          # Alur utama, loop batch, progress, undo & pembersihan temp
│       ├── Dialog.lua             # Antarmuka LrView bertab (Utama & Lanjutan)
│       ├── Engine.lua             # Bridge CLI, quoting Windows/POSIX & filter grup defensif
│       ├── Preset.lua             # Resolusi folder preset & ekspor .xmp unik
│       ├── JSON.lua               # Encoder/decoder JSON murni Lua 5.1
│       ├── Logger.lua             # Helper log file LrLogger
│       ├── DumpSettings.lua       # Utility dev: dump photo:getDevelopSettings()
│       ├── TestWrite.lua          # Utility dev: uji tulis slider + History
│       └── TestExport.lua         # Utility dev: uji export preview 768px
├── tools/
│   └── lightroom-sdk-types/       # Type stubs LuaLS untuk 59 modul SDK Adobe Lightroom Classic
├── .github/                       # Template Issue & Pull Request
├── .luarc.json                    # Konfigurasi LuaLS (Lua 5.1 + SDK stubs)
├── PRD.md                         # Dokumen spesifikasi produk & algoritma
├── README.md                      # Dokumentasi utama (Bahasa Inggris)
├── README.id.md                   # Dokumentasi Bahasa Indonesia
├── CHANGELOG.md                   # Riwayat versi
├── CONTRIBUTING.md                # Panduan kontributor
├── CODE_OF_CONDUCT.md             # Kode etik komunitas
├── SECURITY.md                    # Kebijakan keamanan & privasi
└── LICENSE                        # Lisensi MIT
```

---

## Pemecahan Masalah (Troubleshooting)

| Masalah | Penyebab & Solusi |
|---|---|
| **"Engine Tidak Ditemukan"** | Pastikan `plugin\LookMatch.lrdevplugin\bin\win\lookmatch.exe` ada (jalankan `build_exe.py` bila build dari source) dan tidak dikarantina Windows Defender / antivirus. Tidak ada foto yang diubah saat error ini terjadi. |
| **Preset `.xmp` baru belum langsung muncul** | Lightroom Classic membaca daftar folder preset saat aplikasi dibuka. Restart Lightroom Classic agar `CameraRaw\Settings\LookMatch\` dimuat ulang, atau impor file `.xmp` secara manual dari path yang tampil di ringkasan. |
| **Tidak ada slider yang berubah setelah error** | Ini perilaku pengamanan yang disengaja: bila analisis gagal, LookMatch berhenti tanpa menyentuh foto Anda. Periksa log di `%LOCALAPPDATA%\Adobe\Lightroom\Logs\LrClassicLogs\LookMatch.log`. |
| **Hasil terlalu kuat atau terlalu lembut** | Tekan `Ctrl+Z`, buka kembali **LookMatch...**, lalu sesuaikan slider **Kekuatan** atau matikan grup slider yang tidak diinginkan. |
| **Warna kulit potret masih tergeser** | Pastikan **Lindungi warna kulit** dicentang. Untuk potret jarak jauh dengan area wajah `< 3%`, ubah Mode Deteksi Kulit ke **Selalu aktif** di tab **Lanjutan**. |
| **Foto terkunci proses AI Lightroom** | Tunggu proses AI Denoise / Enhance Lightroom selesai di latar belakang, lalu jalankan ulang LookMatch. |

Untuk memantau log plugin secara langsung di Windows PowerShell:
```powershell
Get-Content "$env:LOCALAPPDATA\Adobe\Lightroom\Logs\LrClassicLogs\LookMatch.log" -Wait -Tail 40
```

---

## Pertanyaan yang Sering Diajukan (FAQ)

**Apakah LookMatch mengunggah foto saya atau membutuhkan internet?**
Tidak. Analisis gambar, estimasi slider, dan ekspor preset semuanya berjalan 100% lokal di komputer Anda. File preview sementara disimpan di folder temp unik per sesi dan langsung dihapus setelah sesi selesai atau dibatalkan.

**Apakah bisa digunakan di Adobe Lightroom (Cloud / Desktop) atau Lightroom Mobile?**
Tidak. Adobe hanya menyediakan Lua Develop Plugin SDK pada **Adobe Lightroom Classic**. Namun, file preset `.xmp` yang diekspor LookMatch tetap bisa diimpor ke Lightroom Cloud/Mobile lewat fitur sinkronisasi preset standar Adobe.

**Mengapa hasilnya berupa slider Lightroom, bukan LUT `.cube`?**
Slider jauh lebih transparan dan fleksibel di panel Develop Lightroom. Anda bisa melihat bagaimana suatu look dibentuk, menyesuaikan slider mana pun secara terpisah, menjaga warna kulit secara native, dan membatalkannya dalam satu langkah.

**Apakah LookMatch bekerja untuk foto target JPEG, atau hanya RAW?**
Bisa untuk RAW, DNG, JPEG, TIFF, dan HEIC. Untuk foto non-RAW, LookMatch otomatis beralih menggunakan `IncrementalTemperature` dan `IncrementalTint`. File RAW/DNG tetap memberikan ruang edit tone dan warna terbaik.

**Apakah LookMatch produk resmi Adobe?**
Bukan. LookMatch adalah proyek open-source independen yang dibangun di atas Adobe Lightroom Classic SDK publik.

---

## Roadmap

- [x] **Fase 0 (Riset & Setup SDK):** Verifikasi nama parameter Lightroom Classic SDK 12.0+ / 15.5 (PV 15.4), baca/tulis slider, dan export preview 768 px.
- [x] **Fase 1 (Prototipe Engine Python):** Implementasi pipeline computer vision CIELAB 9 tahap, CLI (`analyze`, `simulate`), dan alat evaluasi SWD.
- [x] **Fase 2 (Plugin MVP, `v0.1`):** Integrasi Lua dengan engine PyInstaller, UI dialog, kontrol kekuatan, undo 1 langkah, dan deteksi metadata XMP.
- [x] **Fase 3 (Fitur Utama Fotografer, `v0.5`, Saat Ini):** Pilihan grup slider, perlindungan kulit YCrCb otomatis (`> 3%`), estimasi Vignette/Grain, batch processing dengan cache referensi & batal aman, mode referensi katalog, dan ekspor Develop Preset `.xmp` tervalidasi.
- [ ] **Fase 4 (Optimasi, `v1.0`):** Penyempurnaan simulator diferensiabel, koreksi closed-loop berbasis render Lightroom, dukungan Presence (`Clarity2012`/`Texture`/`Dehaze`) & kurva channel RGB, ukuran bundel lebih ramping (`<= 80 MB`), serta lokalisasi antarmuka bahasa Inggris.
- [ ] **Fase 5 (Model AI Terlatih, `v2.0`):** Eksplorasi inferensi CPU Deep Preset / ONNX untuk gaya warna kompleks dengan tetap 100% offline.
- [ ] **Fase 6 (Distribusi):** Build Windows & macOS bertanda tangan digital, rilis paket `.lrplugin` siap pakai, dan alur rilis CI otomatis.

---

## Panduan Kontribusi

Kontribusi dari developer maupun fotografer sangat terbuka, baik untuk menyempurnakan algoritma estimasi warna, menambah dukungan build macOS, melokalisasi dialog Lua, melaporkan kasus tepi (*edge case*), maupun menyumbang pasangan uji.

Silakan baca [`CONTRIBUTING.md`](CONTRIBUTING.md) dan [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) sebelum membuka Pull Request.

Verifikasi unit test cepat:
```powershell
engine\.venv\Scripts\pytest.exe engine\tests -v
```

---

## Lisensi

Proyek ini dirilis di bawah **MIT License**. Lihat file [`LICENSE`](LICENSE) untuk detail lengkap.

Type stubs pihak ketiga di `tools/lightroom-sdk-types/` tetap mengikuti lisensi aslinya (lihat [`tools/lightroom-sdk-types/LICENSE`](tools/lightroom-sdk-types/LICENSE)).

---

## Kredit dan Apresiasi

- **Adobe Lightroom Classic SDK** yang menyediakan kerangka ekstensi Lua (`LrPhoto`, `LrExportSession`, `LrView`).
- **[`lightroom-sdk-types`](tools/lightroom-sdk-types/README.md)** untuk definisi tipe LuaLS pada 59 modul SDK Lightroom Classic.
- **NumPy**, **Pillow**, **PyInstaller**, dan **pytest** yang menopang engine offline dan test suite.
- **Riset Color Transfer & Grading** yang menginspirasi rancangan pipeline, termasuk Reinhard et al. (*Color Transfer between Images*, IEEE CG&A 2001) dan Ho & Zhou (*Deep Preset*, WACV 2022).

---

## Penulis / Developer

**Daffa Alwafi** ([@i7i7s](https://github.com/i7i7s))

- Repository: [github.com/i7i7s/LookMatch---Lightroom-Plugin](https://github.com/i7i7s/LookMatch---Lightroom-Plugin)
- Laporan Bug & Permintaan Fitur: [GitHub Issues](https://github.com/i7i7s/LookMatch---Lightroom-Plugin/issues)
