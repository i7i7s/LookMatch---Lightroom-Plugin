# Panduan Pengguna LookMatch (v0.5)

LookMatch adalah plugin **Adobe Lightroom Classic** untuk meniru *color grading* dari sebuah foto referensi (JPEG, PNG, WebP, atau foto lain di katalog Anda) ke satu atau banyak foto RAW/JPEG secara otomatis dan **100% offline**.

Semua hasil berupa **slider Lightroom standar** (bukan LUT terkunci), sehingga tetap bisa Anda rapikan lagi atau dibatalkan dalam **satu kali `Ctrl+Z`**.

---

## 1. Instalasi Plugin

1. Buka **Adobe Lightroom Classic** (versi 12 atau lebih baru, Windows 10/11).
2. Pilih menu **File > Plug-in Manager...** (`Ctrl + Alt + Shift + ,`).
3. Klik tombol **Add** di pojok kiri bawah.
4. Pilih folder `LookMatch.lrdevplugin` (atau `LookMatch.lrplugin`), lalu klik **Select Folder**.
5. Pastikan status **LookMatch** berwarna hijau (**Installed and running**) dengan versi **0.5**, lalu klik **Done**.

---

## 2. Cara Menggunakan LookMatch

1. Di modul **Library** (Grid / Filmstrip) atau **Develop**, pilih **1 atau lebih foto** yang ingin diberi color grading (paling optimal pada foto **RAW / DNG**).
2. Buka menu:
   - **File > Plug-in Extras > LookMatch...**, atau
   - **Library > Plug-in Extras > LookMatch...**
3. Di tab **Utama** pada dialog **LookMatch v0.5**:
   - **Referensi:** klik **Browse...** untuk memilih file `.jpg`, `.jpeg`, `.png`, atau `.webp`. Thumbnail foto referensi tampil di kotak preview *(untuk format WebP, preview dialog tidak tampil tetapi analisis warna tetap berjalan normal)*.
   - **Referensi dari Katalog (opsional):** jika Anda memilih **minimal 2 foto**, Anda dapat mencentang **"Pakai foto terpilih pertama sebagai referensi"** untuk meniru color grading foto pertama yang dipilih ke foto-foto lainnya tanpa mencari file di disk.
   - **Kekuatan (0–100%):** atur seberapa kuat grading diterapkan (default **80%**). Nilai lebih kecil mencampurkan hasil lebih halus ke settingan baseline foto Anda.
   - **Tiru Grup Slider:** pilih bagian grading yang ingin disalin:
     - **Tone & Kontras** — Exposure, Contrast, Highlights, Shadows, Whites, Blacks, dan Tone Curve.
     - **White Balance** — Temperature & Tint (atau Incremental untuk JPEG).
     - **Color Grading** — Shadows, Midtones, Highlights, Blending, dan Balance.
     - **HSL & Saturasi** — 8 band warna HSL (Hue, Saturation, Luminance) serta Vibrance & Saturation.
     - **Grain/Vignette** *(default tidak dicentang)* — Post-Crop Vignette dan Film Grain.
     - Grup yang **tidak dicentang** tidak akan dikirim ke Lightroom sehingga nilai slider grup tersebut tetap seperti semula.
   - **Lindungi warna kulit:** aktif secara default (**otomatis menyala bila proporsi piksel kulit > 3%**). Saat aktif, piksel kulit dikeluarkan dari perhitungan White Balance & Color Grading, dan pergeseran HSL Orange/Red dibatasi maksimal **±15** agar warna wajah tetap natural.
   - **Simpan juga sebagai Preset:** centang lalu isi nama preset untuk menyimpan hasil slider LookMatch sebagai **Develop Preset (`.xmp`)** di folder **"LookMatch"**.
4. Klik **Terapkan**.

> **Tips:** LookMatch otomatis mengingat preferensi terakhir Anda (file referensi, Kekuatan, pilihan grup slider, mode kulit, dan opsi lanjutan).

---

## 3. Opsi di Tab "Lanjutan"

Buka tab **Lanjutan** di bagian atas dialog jika ingin mengatur:

- **Mode deteksi kulit:**
  - *Otomatis (Disarankan)* — aktif otomatis bila foto memiliki > 3% piksel kulit (potret), dan tidak membatasi Orange/Red pada foto lanskap/sunset tanpa wajah.
  - *Selalu aktif* — memaksa batas warna kulit pada semua foto.
  - *Nonaktif* — mematikan perlindungan kulit sepenuhnya untuk efek artistik ekstrem.
- **Metadata XMP Referensi:**
  - *Tanya jika ada settingan asli (Default)* — jika JPEG referensi masih menyimpan metadata edit Lightroom (`crs:`), LookMatch akan menanyakan apakah Anda ingin memakai settingan asli atau tetap menganalisis piksel.
  - *Abaikan XMP, selalu analisis piksel* — langsung menganalisis piksel tanpa dialog konfirmasi XMP.

---

## 4. Menyimpan & Menggunakan Develop Preset

Saat **"Simpan juga sebagai Preset"** dicentang:

- LookMatch membuat file preset `.xmp` tervalidasi di folder **LookMatch** (`%APPDATA%\Adobe\CameraRaw\Settings\LookMatch\` di Windows atau folder presets katalog jika opsi *Store presets with this catalog* aktif).
- Preset **hanya berisi slider hasil LookMatch** dari grup yang Anda centang — **tanpa** crop, profil kamera, lens corrections, sharpening, atau local mask.
- Jika nama preset sudah dipakai sebelumnya, LookMatch otomatis memberi nomor urut `(2)`, `(3)`, dst. agar tidak menimpa preset lama Anda.
- Preset akan tampil di panel **Presets** di modul Develop dalam grup **LookMatch**. *(Jika preset baru belum langsung muncul di daftar, cukup restart Lightroom Classic atau klik `+ > Import Presets...`.)*

---

## 5. Batch & Pembatalan Aman

- Anda dapat memilih puluhan foto sekaligus (misalnya 20–50 foto) dan menjalankannya dalam satu sesi. Referensi hanya dianalisis sekali dan di-cache untuk foto ke-2 sampai terakhir.
- Progress bar di pojok kiri atas menampilkan status tiap foto (`Foto 12/50: IMG_0012.ARW — analisis warna...`).
- Klik tombol **X** pada progress bar kapan saja untuk membatalkan batch dengan aman; foto yang sedang diproses dihentikan tanpa merusak katalog, dan folder temp langsung dibersihkan.
- Jika 1 foto gagal (misalnya file offline/rusak), foto tersebut dilewati tanpa menghentikan foto lain, dan di akhir muncul ringkasan lengkap (contoh: **`18 berhasil, 2 gagal: ...`**).

---

## 6. Membatalkan & Menyempurnakan Hasil

- **1× Undo:** Tekan **`Ctrl + Z`** untuk membatalkan seluruh perubahan LookMatch pada foto dalam satu langkah.
- **History:** Di panel kiri modul Develop (`F7`), perubahan tercatat sebagai **`LookMatch: <nama referensi>`**.
- **Baseline:** LookMatch memakai settingan foto Anda saat ini sebagai dasar (*Mode A*). Jika foto terlalu gelap/terang, rapikan eksposur dasar dulu sebelum menjalankan LookMatch.

---

## 7. Pemecahan Masalah Singkat

| Masalah | Penyebab Umum & Solusi |
|---|---|
| Muncul pesan **"Engine Tidak Ditemukan"** | Pastikan folder `bin/win/lookmatch.exe` ada di dalam folder plugin, dan tidak dihapus/dikarantina oleh Windows Defender / antivirus. Tidak ada foto yang diubah saat error terjadi. |
| Preset baru belum muncul di panel Presets | Restart Lightroom Classic agar folder `CameraRaw\Settings\LookMatch\` dimuat ulang, atau impor file `.xmp` dari path yang ditampilkan pada ringkasan akhir. |
| Tidak ada foto yang berubah setelah error | Ini perilaku aman (NFR-05): jika analisis gagal, foto tidak disentuh. Cek file log di `%LOCALAPPDATA%\Adobe\Lightroom\Logs\LrClassicLogs\LookMatch.log`. |
| Hasil terasa terlalu kuat / kurang kuat | Tekan `Ctrl+Z`, jalankan **LookMatch...** lagi, lalu ubah slider **Kekuatan** atau matikan grup slider yang tidak diinginkan. |
| Warna kulit masih terlalu terpengaruh | Pastikan **Lindungi warna kulit** dicentang; untuk potret jarak jauh (< 3% area wajah), pilih mode **Selalu aktif** di tab **Lanjutan**. |
| Foto sedang terkunci AI | Tunggu proses AI Denoise / Enhance Lightroom di background selesai, lalu jalankan ulang. |
