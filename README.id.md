<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/lookmatch-logo.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/lookmatch-logo-light.svg">
    <img alt="Logo LookMatch" src="assets/branding/lookmatch-logo-light.svg" width="520">
  </picture>

  <h1>LookMatch</h1>

  <p><strong>Color grading berbasis foto referensi &amp; Idol Look Studio adaptif untuk Adobe Lightroom Classic. 100% offline, slider Develop tetap bisa diedit, dan undo sekali klik.</strong></p>

  <p>
    <a href="README.md">English</a> | <strong>Bahasa Indonesia</strong>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Versi-1.5.0-F97316?style=flat-square" alt="Versi 1.5.0">
    <img src="https://img.shields.io/badge/Lightroom%20Classic-12.0%2B-31A8FF?style=flat-square&logo=adobelightroomclassic&logoColor=white" alt="Adobe Lightroom Classic 12.0+">
    <img src="https://img.shields.io/badge/Platform-Windows%20%26%20macOS-0078D4?style=flat-square" alt="Windows & macOS">
    <img src="https://img.shields.io/badge/Ukuran%20Engine-64%20MB%20(Pure%20NumPy)-14B8A6?style=flat-square" alt="64 MB Pure NumPy">
    <img src="https://img.shields.io/badge/Privasi-100%25%20Offline-0D9488?style=flat-square" alt="100% Offline">
    <img src="https://img.shields.io/badge/Lisensi-MIT-22C55E?style=flat-square" alt="Lisensi MIT">
  </p>

  <p>
    <a href="#instalasi-3-langkah">Instalasi 3 Langkah</a> •
    <a href="#fitur-utama">Fitur</a> •
    <a href="#preview-sebelum--sesudah">Preview</a> •
    <a href="#cara-kerja">Cara Kerja</a> •
    <a href="#pertanyaan-yang-sering-diajukan-faq">FAQ</a> •
    <a href="docs/user-guide.md">Panduan Pengguna</a> •
    <a href="CHANGELOG.md">Changelog</a>
  </p>
</div>

---

## Ringkasan

**LookMatch** adalah plugin open-source untuk **Adobe Lightroom Classic** dengan engine lokal 100% offline (`~64 MB`, pure NumPy + Pillow — pengguna tidak perlu memasang Python). Tersedia dua mode utama dalam satu dialog ringkas:

1. **Preset Idol — Korea × JKT48 (`v1.5`):** **10 Preset Adaptif** bergaya *Korean Homma / fansite*, teater, konser panggung LED, pastel potret, hingga *daylight* & *candid matte*, lengkap dengan **Auto-Adaptasi Pencahayaan Target** dan **4 Efek Cepat Idol**.
2. **Dari Foto Referensi:** Pilih foto referensi JPEG/PNG/WebP (atau foto lain di katalog Lightroom) lalu LookMatch memperkirakan slider Develop Lightroom lewat **Pipeline CIELAB + Optimizer SWD Diferensiabel + Kalibrasi Closed-Loop** terhadap render asli Lightroom Classic.

Seluruh hasil berupa **slider Develop standar Lightroom Classic** (bukan LUT 3D terkunci), tercatat sebagai satu langkah di panel **History**, dan dapat dibatalkan dengan sekali `Ctrl+Z` / `Cmd+Z`.

> **Penafian:** LookMatch adalah proyek open-source independen dan tidak berafiliasi dengan, didukung oleh, atau disponsori oleh Adobe Inc. Adobe dan Lightroom Classic adalah merek dagang terdaftar milik Adobe Inc.

---

## Instalasi 3 Langkah

Pengguna paket rilis `.lrplugin` **tidak perlu** memasang Python.

### Langkah 1 — Unduh & Ekstrak
Unduh arsip rilis terbaru dari [GitHub Releases](https://github.com/i7i7s/LookMatch---Lightroom-Plugin/releases):
- **Windows (64-bit):** `LookMatch-v1.5.0-win.zip`
- **macOS (Apple Silicon + Intel):** `LookMatch-v1.5.0-mac.zip` *(atau per-arsitektur `-mac-arm64.zip` / `-mac-x86_64.zip`)*

Ekstrak folder **`LookMatch.lrplugin`** ke lokasi permanen di komputer (jangan jalankan langsung dari dalam file ZIP), misalnya:
- Windows: `Documents\Lightroom Plugins\LookMatch.lrplugin`
- macOS: `~/Documents/Lightroom Plugins/LookMatch.lrplugin`

*(Verifikasi SHA-256 opsional: `Get-FileHash LookMatch-v1.5.0-win.zip -Algorithm SHA256` di PowerShell Windows, atau `shasum -a 256 LookMatch-v1.5.0-mac.zip` di Terminal macOS.)*

### Langkah 2 — Tambahkan ke Lightroom Classic
1. Buka **Adobe Lightroom Classic** (versi 12.0 atau lebih baru).
2. Buka **File > Plug-in Manager...** (`Ctrl + Alt + Shift + ,` / `Cmd + Opt + Shift + ,`).
3. Klik **Add**, pilih folder **`LookMatch.lrplugin`** hasil ekstrak, lalu klik **Select Folder** / **Add Plug-in**.

*(Opsi auto-load tanpa klik Add: salin `LookMatch.lrplugin` ke `%APPDATA%\Adobe\Lightroom\Modules\` di Windows atau `~/Library/Application Support/Adobe/Lightroom/Modules/` di macOS.)*

### Langkah 3 — Verifikasi dengan "Tes Engine"
1. Pastikan **LookMatch** berstatus hijau (**Installed and running**) dengan versi **`1.5.0`**.
2. Klik tombol **Tes Engine** di Plug-in Manager — status akan menampilkan `Engine OK, v1.5.0 (...)`.
3. Klik **Done**, lalu buka plugin lewat **File > Plug-in Extras > LookMatch...** (atau **Library > Plug-in Extras > LookMatch...**).

> **Catatan Windows Defender / Antivirus:** Executable PyInstaller tanpa sertifikat komersial kadang memicu *false positive*. Jika **Tes Engine** melaporkan binary tidak ditemukan, buka **Windows Security > Virus & threat protection > Protection history**, pulihkan file jika dikarantina, dan tambahkan `LookMatch.lrplugin\bin\win` ke daftar Exclusions.
>
> **Catatan macOS Gatekeeper:** Karena rilis open-source ini belum dinotarisasi Apple, bila macOS memblokir eksekusi pertama, jalankan di Terminal:
> ```bash
> xattr -dr com.apple.quarantine "/path/ke/LookMatch.lrplugin"
> ```
> *(Plugin juga otomatis memastikan izin `chmod +x` pada binary macOS saat dijalankan.)*

---

## Preview Sebelum & Sesudah

<div align="center">
  <img src="assets/screenshots/before-after-demo.jpg" alt="Perbandingan Sebelum dan Sesudah LookMatch pada 5 Look" width="100%">
  <p><em>Perbandingan before/after prosedural yang dirender langsung oleh engine LookMatch v1.5.0 (Baseline RAW asli vs 5 Preset Adaptif dengan Idol Skin Guard aktif).</em></p>
</div>

<div align="center">
  <img src="assets/branding/social-preview.png" alt="Gambaran Alur Kerja LookMatch" width="100%">
</div>

---

## Fitur Utama

- **Dialog 3-Tab Native:** Pindah cepat antara **Preset Idol (Korea × JKT48)** (10 look terkurasi + tombol `<` / `>` + Auto-Preview), **Foto Referensi** (JPEG/PNG/WebP dari disk atau foto katalog), dan **Lanjutan**.
- **Optimizer SWD Diferensiabel + Kalibrasi Closed-Loop (`FR-15`):** Menyempurnakan estimasi awal lewat gradien analitik pure-NumPy (`~0.6 dtk`) dan opsional mengekspor ulang render asli Lightroom Classic (maks. 2 iterasi) untuk menutup selisih warna dengan proteksi *overshoot revert*.
- **Cakupan Penuh Parameter Terverifikasi PV `15.4`:** Basic Tone, White Balance (Kelvin RAW / Incremental JPEG), Presence (`Clarity2012`, `Texture`, `Dehaze`), Tone Curve Master + RGB (`Red/Green/Blue`), Color Grading 3 zona, Camera Calibration (`ShadowTint`, R/G/B), 8 band HSL, Vibrance/Saturation, Vignette & Grain.
- **Auto-Adaptasi Pencahayaan Target & 4 Efek Cepat Idol:** Mendeteksi foto low-light, highlight clip, dan spill LED panggung; kombinasikan **Dreamy Glow**, **Porcelain Skin**, **LED Rescue**, dan **Matte Fade** di kedua mode.
- **Idol Skin Guard Asimetris:** Otomatis aktif bila area kulit `> 3%`, menjaga Hue Orange/Red ketat `±15` sementara membuka `LuminanceAdjustmentOrange` hingga `+30` untuk kulit cerah porselen.
- **Preview Simulasi Langsung (`US-09`) & Laporan Slider (`FR-16`):** Lihat strip perbandingan sebelum diterapkan, serta salin daftar slider berubah & hasil deteksi scene ke clipboard 1-klik.
- **5 Grup Slider, Kekuatan `0–100%`, Batch Aman & 1× Undo:** Proses puluhan foto dengan cache `.npz`, batal aman kapan saja, dan kembalikan foto bersih dengan `Ctrl+Z` / `Cmd+Z`.
- **Ekspor Develop Preset `.xmp` Bersih (`FR-14`):** Simpan ke grup **LookMatch** tanpa menyentuh Crop, Camera Profile, Lens Corrections, atau Local Masks.
- **Diagnostik di Plug-in Manager:** Tersedia tombol **Tes Engine**, **Buka Folder Log**, serta tautan panduan langsung di *File > Plug-in Manager*.

---

## Cara Kerja

LookMatch memisahkan **plugin Lua 5.1** dan **engine Python mandiri (`~64 MB`, pure NumPy + Pillow)** yang berkomunikasi lewat file JSON sementara per sesi (otomatis terhapus setelah selesai) tanpa server lokal atau koneksi internet.

Baca panduan lengkap langkah demi langkah di [`docs/user-guide.md`](docs/user-guide.md).

---

## Build dari Source Code (Developer)

```powershell
git clone https://github.com/i7i7s/LookMatch---Lightroom-Plugin.git
cd LookMatch---Lightroom-Plugin
python -m venv engine\.venv
engine\.venv\Scripts\pip install -e "engine[dev,build]"
engine\.venv\Scripts\pytest.exe engine\tests -v
engine\.venv\Scripts\python.exe engine\build_exe.py
engine\.venv\Scripts\python.exe tools\package_release.py --platform win
```

Lihat [`docs/install-dev.md`](docs/install-dev.md) untuk detail pengembangan dan CI macOS.

---

## Pertanyaan yang Sering Diajukan (FAQ)

**Apakah LookMatch mengunggah foto saya atau membutuhkan internet?**
Tidak. Seluruh analisis warna, optimasi, adaptasi scene, dan ekspor preset berjalan 100% lokal. File sementara langsung dihapus setelah sesi selesai.

**Apakah bisa digunakan di Adobe Lightroom (Cloud / Desktop) atau Lightroom Mobile?**
Tidak. Adobe hanya menyediakan Lua Develop Plugin SDK pada **Adobe Lightroom Classic**. Namun file preset `.xmp` hasil ekspor LookMatch tetap bisa disinkronkan ke Lightroom Cloud/Mobile.

**Mengapa Windows Defender atau macOS Gatekeeper kadang memberi peringatan?**
LookMatch adalah proyek open-source gratis berlisensi MIT tanpa sertifikat code signing berbayar. Binary PyInstaller kadang memicu *false positive* heuristik di Windows atau karantina Gatekeeper di macOS. Anda dapat memeriksa checksum SHA-256, meninjau seluruh kode sumber, atau mem-build sendiri dari source dalam 2 menit.

**Apakah LookMatch bekerja untuk foto target JPEG, atau hanya RAW?**
Bekerja untuk RAW, DNG, JPEG, TIFF, dan HEIC (non-RAW otomatis memakai `IncrementalTemperature`/`IncrementalTint`). File RAW/DNG tetap memberikan hasil paling optimal.

---

## Roadmap

- [x] **Fase 0–3:** Riset SDK, engine CIELAB, MVP plugin, grup slider, lindungi kulit, batch & ekspor `.xmp` (`v0.1`–`v0.5`).
- [x] **Fase 4 (`v1.0`):** Simulator diferensiabel pure-NumPy, Optimizer SWD, Closed-Loop Lightroom, Preview US-09, Laporan FR-16, diet bundel 69% (`64.3 MB`).
- [x] **Fase 5B (`v1.5`):** Idol Look Studio (10 Preset Adaptif Korea × JKT48, Auto-Adaptasi Scene, 4 Efek Cepat, parameter `v2+`, Idol Skin Guard).
- [x] **Fase 6 (`v1.5.0`):** Packaging `.lrplugin` bersih, Plug-in Manager diagnostics, CI GitHub Actions Windows + macOS (`arm64`/`x86_64`), arsip rilis + SHA-256, dan `THIRD_PARTY_NOTICES.md`.

---

## Lisensi & Pemberitahuan Pihak Ketiga

- LookMatch berlisensi **MIT License** — lihat [`LICENSE`](LICENSE).
- Seluruh daftar lisensi komponen runtime, skill yang di-vendor, type stubs, dan riset yang dikecualikan tercantum di [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Penulis

**Daffa Alwafi** ([@i7i7s](https://github.com/i7i7s)) — [Repositori GitHub](https://github.com/i7i7s/LookMatch---Lightroom-Plugin) • [Laporan Bug & Fitur](https://github.com/i7i7s/LookMatch---Lightroom-Plugin/issues)
