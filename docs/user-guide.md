# Panduan Pengguna LookMatch (v1.5.0)

**LookMatch** adalah plugin **Adobe Lightroom Classic** (Windows & macOS) yang berjalan **100% offline** untuk melakukan *color grading* foto RAW/JPEG melalui dua mode dalam satu antarmuka ringkas:

1. **Preset Idol — Korea × JKT48:** **10 Preset Adaptif** bergaya *Korean Homma / K-pop fansite*, teater, konser panggung LED, festival outdoor, hingga *2-shot* & *candid matte*, lengkap dengan **Auto-Adaptasi Pencahayaan Target** dan **4 Efek Cepat Idol**.
2. **Dari Foto Referensi:** Meniru *color grading* dari foto referensi apa pun (JPEG, PNG, WebP, atau foto lain di katalog Anda) menggunakan **Pipeline CIELAB + Optimizer SWD Diferensiabel + Kalibrasi Closed-Loop** terhadap render asli Lightroom Classic.

Seluruh hasil ditulis sebagai **slider Lightroom standar** (bukan LUT terkunci), tercatat sebagai satu langkah di panel **History**, dan bisa dibatalkan dengan **satu kali `Ctrl+Z` / `Cmd+Z`**.

---

## 1. Persyaratan Sistem

- **Host:** Adobe Lightroom Classic **12.0 atau lebih baru** (terverifikasi pada Lightroom Classic `15.5` / Process Version `15.4`). *(Lightroom Cloud / Mobile tidak memiliki SDK plugin Develop.)*
- **OS:** Windows 10/11 (64-bit) atau macOS 12+ (Apple Silicon `arm64` & Intel `x86_64`).
- **Internet / Python:** **Tidak diperlukan** saat memasang paket rilis `.lrplugin` — engine mandiri sudah dibundel di dalam folder plugin (`~64 MB`).

---

## 2. Instalasi Cepat (3 Langkah)

### Langkah 1 — Unduh & Ekstrak
1. Unduh arsip rilis sesuai sistem operasi Anda dari halaman [GitHub Releases](https://github.com/i7i7s/LookMatch---Lightroom-Plugin/releases):
   - Windows: `LookMatch-v1.5.0-win.zip`
   - macOS: `LookMatch-v1.5.0-mac.zip` *(mendukung Apple Silicon & Intel)* atau paket per-arsitektur (`-mac-arm64.zip` / `-mac-x86_64.zip`).
2. *(Opsional keamanan)* Verifikasi checksum SHA-256 terhadap file `.sha256` / `SHA256SUMS.txt`:
   - **Windows PowerShell:** `Get-FileHash LookMatch-v1.5.0-win.zip -Algorithm SHA256`
   - **macOS Terminal:** `shasum -a 256 LookMatch-v1.5.0-mac.zip`
3. Ekstrak folder **`LookMatch.lrplugin`** ke lokasi permanen di disk (jangan jalankan langsung dari dalam file ZIP), misalnya:
   - Windows: `Documents\Lightroom Plugins\LookMatch.lrplugin`
   - macOS: `~/Documents/Lightroom Plugins/LookMatch.lrplugin`

> **Opsi Auto-Load (Folder `Modules`):** Jika ingin plugin otomatis aktif tanpa perlu klik *Add*, salin `LookMatch.lrplugin` ke:
> - Windows: `%APPDATA%\Adobe\Lightroom\Modules\`
> - macOS: `~/Library/Application Support/Adobe/Lightroom/Modules/`
> *(Catatan: plugin di folder `Modules` tidak bisa dihapus lewat tombol Remove di Plug-in Manager, hanya bisa dinonaktifkan atau dihapus langsung dari folder tersebut.)*

### Langkah 2 — Tambahkan ke Lightroom Classic
1. Buka **Adobe Lightroom Classic**.
2. Buka **File > Plug-in Manager...** (`Ctrl + Alt + Shift + ,` di Windows / `Cmd + Opt + Shift + ,` di macOS).
3. Klik **Add** di pojok kiri bawah, pilih folder **`LookMatch.lrplugin`**, lalu klik **Select Folder** / **Add Plug-in**.

### Langkah 3 — Verifikasi dengan "Tes Engine"
1. Di panel **LookMatch — Informasi + Diagnostik Engine** pada Plug-in Manager, pastikan status plugin berwarna hijau (**Installed and running**) dengan versi **`1.5.0`**.
2. Klik tombol **Tes Engine**. Jika instalasi sehat, status akan menampilkan:
   `Engine OK, v1.5.0 (Windows AMD64, 10 Preset Idol)` *(atau platform macOS Anda)*.
3. Klik **Done**. Menu **File > Plug-in Extras > LookMatch...** dan **Library > Plug-in Extras > LookMatch...** siap digunakan!

### Catatan Keamanan OS (Build Open-Source Unsigned)
- **Windows Defender / Antivirus:** Executable PyInstaller tanpa sertifikat komersial kadang memicu *false positive*. Jika tombol **Tes Engine** gagal atau muncul pesan *"Executable engine tidak ditemukan"*, buka **Windows Security > Virus & threat protection > Protection history**, pulihkan file jika dikarantina, lalu tambahkan folder `LookMatch.lrplugin\bin\win` ke **Exclusions**.
- **macOS Gatekeeper:** Jika macOS memblokir eksekusi pertama karena aplikasi open-source ini belum dinotarisasi Apple, buka **Terminal** dan hapus atribut karantina pada folder plugin:
  ```bash
  xattr -dr com.apple.quarantine "/path/ke/LookMatch.lrplugin"
  ```
  *(Plugin juga otomatis menjalankan `chmod +x` pada binary engine saat pertama kali dipanggil.)*

---

## 3. Mode 1 — Preset Idol (Korea × JKT48)

1. Pilih **1 atau banyak foto** (paling optimal pada RAW/DNG) di modul **Library** atau **Develop**.
2. Buka **File > Plug-in Extras > LookMatch...** (atau **Library > Plug-in Extras > LookMatch...**).
3. Klik tab **`Preset Idol (Korea x JKT48)`** di bagian atas dialog.
4. Pilih **Kategori** lalu pilih salah satu dari **10 Look Idol** lewat dropdown **Preset Idol** — atau klik tombol **`<`** / **`>`** di sebelah kanan dropdown untuk berpindah cepat lintas preset:
   - **Low-Light & Panggung:**
     - **01. Seoul Stage Clean (Icy Crisp LED Rescue)** — bersih crisp ala music show Korea, putih dingin jernih, redam spill LED, selamatkan highlight spotlight.
     - **02. Theater Soft Glow (Moody Dark Teal Stage)** — moody sinematik panggung gelap, bayangan emerald-teal dalam, highlight gading hangat, wajah lembut bercahaya.
     - **03. Neon Stage Pop (Cyber Concert Punch)** — kontras tajam & warna neon/lightstick meledak hidup (cyan-violet-magenta) dengan vignette konser.
   - **Korean Homma Pastel:**
     - **04. Homma Porcelain Dream (High-Key Milky White)** — high-key milky white khas fansite Korea: sangat cerah lembut, diffusion glow kuat (`Clarity -26`, `Texture -10`), kulit glass-skin porselen.
     - **05. Peach Blossom Airy (Sakura Warm Pink Glow)** — nuansa sakura peach-pink hangat romantis, highlight merah muda lembut untuk fansign/potret.
     - **06. Lavender Milk (Fairy Cool Lilac Pastel)** — pastel dingin ungu-lilac fairy khas editorial Korea dengan bayangan periwinkle lembut sambil menjaga kulit rosy bersih.
   - **Daylight & Event:**
     - **07. Airport Clean Natural (Japanese Summer Soda)** — segar jernih ala MV musim panas Jepang & bandara Korea, biru-aqua sparkling, hijau jadi mint pastel.
     - **08. Golden Hour Festival (Amber Sunset Cinema)** — hangat keemasan ala film sunset dengan highlight amber-emas kaya & shadow teal-slate sinematik.
     - **09. 2-Shot / Direct Flash Clean (Editorial Y2K Flash)** — gaya editorial Y2K direct-flash bersih, redam kilap/kemerahan flash keras, tone perak-dingin sleek.
     - **10. Backstage Candid Matte (Kodak Film Warm Matte)** — gaya film analog hangat dokumenter, menetralkan neon hijau mall/van dengan matte faded klasik & grain film.
5. Biarkan **Auto-Adaptasi Cahaya** tercentang agar LookMatch menyelamatkan foto low-light, spotlight clip, dan spill LED secara otomatis tanpa meratakan mood khas tiap preset.
6. Centang **Auto-Preview** (atau klik **Perbarui Preview**) untuk melihat perbandingan **Sebelum | Sesudah** secara langsung setiap kali Anda mengganti preset.

---

## 4. Mode 2 — Dari Foto Referensi (Optimizer SWD + Closed-Loop)

1. Klik tab **`Foto Referensi`** di bagian atas dialog.
2. Klik **Browse...** untuk memilih file `.jpg`, `.jpeg`, `.png`, atau `.webp` — atau centang **"Pakai foto terpilih pertama sebagai referensi"** jika memilih minimal 2 foto di katalog.
3. Klik **Perbarui Preview** untuk melihat strip **`Referensi | Sebelum | Sesudah`** beserta skor *Confidence* dan penurunan jarak warna (SWD).
4. **Closed-Loop Lightroom:** aktif secara default pada tab Foto Referensi (maksimal 2 iterasi) untuk mengekspor ulang hasil render Lightroom Classic dan mengoreksi selisih antara simulator dan Adobe Camera Raw.
5. **Jalan Pintas XMP:** jika foto referensi masih menyimpan metadata edit Lightroom (`crs:`), LookMatch menanyakan apakah Anda ingin memakai settingan asli tersebut atau tetap menganalisis piksel.

---

## 5. Efek Cepat Idol (Berlaku di Kedua Mode)

Panel **Efek Cepat Idol** memungkinkan Anda memadukan 4 modifier secara instan di atas Preset Idol maupun Foto Referensi (dan langsung terlihat di Preview):

| Modifier | Pilihan | Efek Utama |
|---|---|---|
| **Dreamy Glow** | `Off` / `Halus` / `Kuat` | Melembutkan tekstur kulit ala *diffusion filter* (`Clarity2012 -12..-26`, `Texture -4..-10`). |
| **Porcelain Skin** | `Off` / `Natural` / `Homma` | Kombinasi *Calibration* (`RedSaturation` negatif, `BlueHue` negatif, `BlueSaturation` positif) + `Orange Luminance` cerah merata. |
| **LED Rescue** | `Off` / `Otomatis` / `Paksa Aktif` | Pemulihan highlight spotlight + `Dehaze +6` + redam spill LED + grain halus penyamar noise ISO tinggi *(pada mode Otomatis, hanya menyala saat foto terdeteksi low-light atau memiliki cast LED)*. |
| **Matte Fade** | `Off` / `Halus` / `Kuat` | Mengangkat titik hitam (*black lift*) pada Tone Curve (`y(0)=12` atau `22`) untuk nuansa filmic/pastel. |

Seluruh modifier diproses **sebelum** penskalaan **Kekuatan (0–100%)**, penyaringan **Grup Slider**, dan batas aman kulit, serta tetap bisa dibatalkan dengan **1× `Ctrl+Z` / `Cmd+Z`**.

---

## 6. Grup Slider, Idol Skin Guard & Tab "Lanjutan"

### 5 Grup Slider
- **Tone + Presence:** Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Tone Curve (Master + RGB Red/Green/Blue), Clarity, Texture, Dehaze.
- **White Balance:** Temperature & Tint (atau Incremental WB untuk JPEG/non-RAW).
- **Color Grading + Calib:** Shadows/Midtones/Highlights Color Grading + Camera Calibration (`ShadowTint`, `Red/Green/Blue Hue & Saturation`).
- **HSL + Saturasi:** 8 band warna HSL + Vibrance & Saturation.
- **Grain / Vignette:** Post-Crop Vignette & Film Grain.

### Perlindungan Kulit Asimetris (*Idol Skin Guard*)
- Aktif otomatis saat foto memiliki **> 3% piksel kulit**.
- Menjaga **Hue Orange/Red tetap ketat `±15`** agar kulit tidak pernah berubah hijau/lebam, sambil mengizinkan **`LuminanceAdjustmentOrange` hingga `+30`** dan **`SaturationAdjustmentOrange` negatif hingga `-20`** untuk kulit cerah porselen.

### Opsi di Tab "Lanjutan"
- **Optimizer SWD & Closed-Loop (Mode Referensi):** atur apakah Optimizer SWD dan Closed-Loop (0/1/2 iterasi) aktif.
- **Tangkap `Clarity2012` & kurva RGB (`v2+`) di Mode Referensi:** aktif secara default agar gaya *dreamy pastel* dari referensi internet ikut tertangkap.
- **Mode deteksi kulit & Idol Skin Guard:** pilih `Otomatis (>3%)`, `Selalu aktif`, atau `Nonaktif`, serta toggle batas asimetris.
- **Metadata XMP Referensi:** pilih `Tanya` atau `Selalu analisis piksel`.
- **Tips AI Denoise Lightroom (ISO Tinggi):** untuk foto teater/konser ISO 3200–12800 yang sangat ber-noise, jalankan **Detail > Denoise...** bawaan Lightroom Classic secara terpisah agar batch LookMatch tetap cepat.

---

## 7. Laporan Slider, Develop Preset (`.xmp`) & Diagnostik Log

- **Laporan Slider & Deteksi Scene:** menampilkan daftar lengkap slider berubah (termasuk `Presence`, `Tone Curve RGB`, dan `Calibration`), hasil deteksi pencahayaan target, *Confidence*, metrik closed-loop, serta tombol **Salin ke Clipboard**.
- **Simpan juga sebagai Preset (`.xmp`):** menyimpan hasil sebagai file `.xmp` Camera Raw PV `15.4` tervalidasi di grup **`LookMatch`** (`%APPDATA%\Adobe\CameraRaw\Settings\LookMatch\` di Windows atau `~/Library/Application Support/Adobe/CameraRaw/Settings/LookMatch/` di macOS), tanpa menyentuh Crop, Camera Profile, Lens Corrections, atau Local Masks.
- **Buka Folder Log (Diagnostik):** jika mengalami kendala, buka **File > Plug-in Manager... > LookMatch** lalu klik tombol **Buka Folder Log** untuk langsung membuka `LookMatch.log`.

---

## 8. Pemecahan Masalah

| Masalah | Penyebab Umum & Solusi |
|---|---|
| **"Executable engine tidak ditemukan"** atau **Tes Engine gagal** | Pastikan folder `LookMatch.lrplugin` sudah diekstrak penuh (bukan di dalam ZIP). Di Windows, cek karantina Windows Defender untuk `bin\win\lookmatch.exe`. Di macOS, jalankan `xattr -dr com.apple.quarantine "/path/ke/LookMatch.lrplugin"`. Tidak ada foto yang diubah saat error terjadi. |
| **Preset `.xmp` baru belum terlihat di panel Presets** | Restart Lightroom Classic agar folder `CameraRaw/Settings/LookMatch/` dimuat ulang. |
| **Hasil terlalu kuat / ingin lebih natural** | Turunkan slider **Kekuatan** ke `60–75%`, cek lewat **Perbarui Preview**, atau tekan `Ctrl+Z` (`Cmd+Z`) lalu ulangi. |
| **Foto panggung ISO 12800 masih tampak noise** | Jalankan **Detail > Denoise...** (AI Denoise bawaan Lightroom Classic) pada foto RAW aktif, lalu terapkan Preset Idol LookMatch. |
| **Warna kulit potret pada bidikan jarak jauh tergeser** | Ubah Mode Deteksi Kulit di tab **Lanjutan** dari `Otomatis (>3%)` ke **Selalu aktif**. |
| **Foto terkunci proses AI Lightroom** | Tunggu proses AI Denoise / Enhance selesai di latar belakang, lalu jalankan ulang LookMatch. |
