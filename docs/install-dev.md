# Panduan Instalasi & Debugging LookMatch (Developer — Windows)

Dokumen ini menjelaskan cara membangun binary engine Python (`lookmatch.exe`), memuat plugin pengembangan `LookMatch.lrdevplugin` ke **Adobe Lightroom Classic** di Windows, serta lokasi log dan file output uji.

---

## 1. Membangun Binary Engine (`lookmatch.exe`)

Plugin Lua memanggil executable engine dari `plugin\LookMatch.lrdevplugin\bin\win\lookmatch.exe`.

1. Pastikan virtualenv Python 3.11 (`engine\.venv`) sudah memiliki PyInstaller:
   ```powershell
   uv pip install --python engine\.venv\Scripts\python.exe pyinstaller
   ```
2. Jalankan script build (otomatis membangun mode `onedir` ke `engine\dist\lookmatch\` dan menyalinnya ke `plugin\LookMatch.lrdevplugin\bin\win\`):
   ```powershell
   & "engine\.venv\Scripts\python.exe" engine\build_exe.py
   ```
   *(Opsional: tambahkan `--mode onefile` jika ingin menguji build file tunggal.)*
3. Verifikasi cepat CLI dari binary hasil build:
   ```powershell
   & "plugin\LookMatch.lrdevplugin\bin\win\lookmatch.exe" --help
   ```
4. Menjalankan seluruh unit test engine:
   ```powershell
   & "engine\.venv\Scripts\pytest.exe" engine\tests -v
   ```

> **Catatan Windows Defender / Antivirus:** Binary hasil PyInstaller yang belum ditandatangani (code-signing dijadwalkan di Fase 6) kadang dipindai atau dikarantina antivirus. Jika muncul pesan *"Executable engine LookMatch tidak ditemukan"*, tambahkan pengecualian (*exclusion*) untuk folder `plugin\LookMatch.lrdevplugin\bin\win\`.

---

## 2. Memasang Plugin di Lightroom Classic

1. Buka **Adobe Lightroom Classic** (v12+, diuji di `15.5`).
2. Buka menu **File > Plug-in Manager...** (atau tekan `Ctrl + Alt + Shift + ,`).
3. Klik tombol **Add** di pojok kiri bawah jendela Plug-in Manager.
4. Arahkan ke folder proyek ini, lalu pilih folder:
   ```text
   <path-ke-repo>\plugin\LookMatch.lrdevplugin
   ```
5. Klik **Select Folder**.
6. Pastikan **LookMatch** muncul di daftar kiri dengan status hijau (**Installed and running**) dan versi **0.5**.
7. *(Tips pengembangan)* Di seksi **Plug-in Author Tools**, klik **Reload Plug-in** setiap kali ada perubahan kode Lua tanpa perlu me-restart Lightroom.
8. Klik **Done**.

---

## 3. Lokasi Menu LookMatch

Menu tersedia di **Library > Plug-in Extras >** dan **File > Plug-in Extras >**:

- **`LookMatch...`** — Menu utama (dialog pilih referensi, slider kekuatan, analisis & apply ke 1 atau banyak foto).
- **`LookMatch Dev: Dump Develop Settings`** — Utility debug Fase 0 untuk dump `photo:getDevelopSettings()` ke `%USERPROFILE%\LookMatch\dump_<namafile>.json`.
- **`LookMatch Dev: Test Write`** — Utility debug Fase 0 untuk uji tulis slider dasar + History.
- **`LookMatch Dev: Test Export Preview`** — Utility debug Fase 0 untuk uji export preview 768 px ke `%TEMP%\LookMatch_Preview\`.

---

## 4. Lokasi Folder Temp & Log di Windows

### A. Folder Temp Per Sesi
Saat **LookMatch...** berjalan, plugin membuat folder sementara unik per sesi di:
```text
%TEMP%\LookMatch_Session_<YYYYMMDD_HHMMSS>_<acak>\
```
Isinya (`ref_cache.npz`, preview JPEG 768 px, `baseline.json`, `options.json`, `result.json`, `stderr.log`) **otomatis dihapus** setelah sesi selesai, dibatalkan, maupun saat terjadi error.

### B. File Log (`LrLogger`)
Plugin menggunakan `LrLogger('LookMatch')` mode `logfile`. Lokasi log di Windows:
```text
%LOCALAPPDATA%\Adobe\Lightroom\Logs\LrClassicLogs\LookMatch.log
```
*(Fallback pada sebagian instalasi lawas: `%USERPROFILE%\Documents\LrClassicLogs\LookMatch.log`.)*

Untuk memantau log secara *real-time* lewat PowerShell:
```powershell
Get-Content "$env:LOCALAPPDATA\Adobe\Lightroom\Logs\LrClassicLogs\LookMatch.log" -Wait -Tail 40
```

---

## 5. Uji Error Handling (NFR-05)

Untuk memverifikasi bahwa plugin aman saat engine gagal:
1. Ganti nama sementara `plugin\LookMatch.lrdevplugin\bin\win\lookmatch.exe` menjadi `lookmatch.exe.bak`.
2. Pilih 1 foto di Lightroom, jalankan **LookMatch...**, pilih referensi, lalu klik **Terapkan**.
3. Pastikan muncul dialog error yang jelas (*"Engine Tidak Ditemukan"*) dan slider foto **tidak berubah sama sekali**.
4. Kembalikan nama `lookmatch.exe.bak` ke `lookmatch.exe`.
