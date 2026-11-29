# Laporan Serah-Terima — Fase 6: Distribusi & Rilis Publik (`v1.5.0`)

- **Tanggal:** 29 November 2026
- **Versi Rilis:** **`v1.5.0`** (`Info.lua`: `major = 1, minor = 5, revision = 0, display = "1.5.0"`, `engine/pyproject.toml`: `1.5.0`)
- **Model Rilis & Lisensi (Keputusan User):** **Gratis Publik — Open-Source MIT** via **GitHub Releases** (unsigned open-source build + panduan Windows Defender & macOS Gatekeeper + hook CI code signing/notarization opsional untuk masa depan).
- **Status:** Implementasi, packaging `.lrplugin`, verifikasi otomatis, pemindaian Windows Defender, uji ekstrak instalasi bersih, dan CI lintas-platform **selesai ✅**.

---

## 1. Ringkasan Capaian Fase 6

1. **Packaging Produksi `LookMatch.lrplugin` ([tools/package_release.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/tools/package_release.py)):**
   - Mengubah `plugin/LookMatch.lrdevplugin` menjadi paket rilis bersih **`LookMatch.lrplugin`**.
   - Membuang seluruh file dev & menu dev (`DumpSettings.lua`, `TestWrite.lua`, `TestExport.lua`, serta 3 entri `LookMatch Dev:*` dari `Info.lua`).
   - Menyertakan 9 file Lua produksi, `placeholder.png`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, dan folder `bin/win/` (atau `bin/mac/`).
   - Mendukung opsi `--compile-lua` (opsional memakai `luac`; default mempertahankan source Lua MIT agar kompatibel lintas-arsitektur Lua 5.1 Windows/macOS).
   - Menulis `INSTALL.txt` (panduan 3 langkah + catatan Defender/Gatekeeper) di akar arsip ZIP, serta menghitung checksum **SHA-256** (`.sha256`).
2. **Dukungan macOS (`arm64` + `x86_64`) & CI GitHub Actions:**
   - [engine/build_exe.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/engine/build_exe.py) diperbarui menjadi lintas-platform (`sys.executable -m PyInstaller`), mendukung `--target-arch arm64|x86_64|universal2` dan `--mac-subdir`.
   - [Engine.lua](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/plugin/LookMatch.lrdevplugin/Engine.lua) memilih binary otomatis berdasarkan `WIN_ENV`/`MAC_ENV` dan `LrSystemInfo.architecture()` (`bin/mac/arm64/lookmatch`, `bin/mac/x86_64/lookmatch`, atau `bin/mac/lookmatch` universal2), otomatis menjalankan `chmod +x` satu kali per sesi di macOS, serta menampilkan petunjuk `xattr -dr com.apple.quarantine` bila Gatekeeper memblokir eksekusi.
   - `tools/package_release.py` menjaga bit izin POSIX `0o755` di dalam arsip ZIP macOS (terverifikasi lewat pengujian otomatis).
   - Workflow CI/CD dibuat di:
     - [.github/workflows/ci.yml](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/.github/workflows/ci.yml): menjalankan `pytest` (69 test) di `windows-latest` & `macos-latest` + audit statis sandbox Lua.
     - [.github/workflows/release.yml](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/.github/workflows/release.yml): mem-build & smoke-test binary Windows (`windows-latest`), macOS Apple Silicon (`macos-14`), dan macOS Intel (`macos-15-intel`), merakit paket gabungan `LookMatch-vX.Y.Z-mac.zip` + `SHA256SUMS.txt`, menyertakan hook opsional Windows `signtool` & Apple `codesign`, dan memublikasikan GitHub Release otomatis saat tag `v*.*.*` di-push.
3. **Panel Plug-in Manager (`LrPluginInfoProvider`) & CLI `version`:**
   - Menambahkan subcommand `lookmatch version [--json] [--out <path>]` dan flag `--version` di [engine/lookmatch/cli.py](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/engine/lookmatch/cli.py) + `Engine.testEngine()` di [Engine.lua](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/plugin/LookMatch.lrdevplugin/Engine.lua).
   - Membuat [PluginInfoProvider.lua](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/plugin/LookMatch.lrdevplugin/PluginInfoProvider.lua) dan mendaftarkannya di `Info.lua` (`LrPluginInfoProvider`, `LrPluginInfoUrl`): menampilkan versi (`v1.5.0`), OS & arsitektur, path binary, tombol **Tes Engine** (menampilkan `"Engine OK, v1.5.0 (...)"` secara asinkron tanpa memblokir UI), tombol **Buka Folder Log** (`LrShell.revealInShell`), serta tautan **Panduan Pengguna** & **GitHub / Rilis**.
4. **Dokumentasi Rilis & Kepatuhan Lisensi:**
   - [THIRD_PARTY_NOTICES.md](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/THIRD_PARTY_NOTICES.md): mencantumkan seluruh komponen runtime (Python PSF 2.0, NumPy/OpenBLAS BSD-3-Clause, Pillow MIT-CMU, PyInstaller GPLv2 + Bootloader Exception), skill & stub yang di-vendor (`adobe-plugin-development`, `raw-photo-lightroom-preset`, `lightroom-sdk-types`, semuanya MIT), dependensi dev, serta penegasan eksklusi model/dataset riset non-komersial (`Deep Preset`, `MIT-Adobe FiveK`).
   - [README.md](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/README.md) & [README.id.md](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/README.id.md): diperbarui ke `v1.5.0` dengan instalasi 3 langkah, gambar preview before–after ([assets/screenshots/before-after-demo.jpg](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/assets/screenshots/before-after-demo.jpg)), catatan Windows Defender & macOS Gatekeeper, dan FAQ lengkap.
   - [docs/user-guide.md](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/docs/user-guide.md) & [CHANGELOG.md](file:///c:/Users/Daffa%20Alwafi/Music/mau%20coba%20buat%20plugin/CHANGELOG.md): difinalisasi untuk `v1.5.0` (termasuk catatan lengkap `v1.0.0` dan `v1.5.0`).

---

## 2. Lokasi Artefak Rilis & Verifikasi

| Artefak / Pemeriksaan | Lokasi / Hasil | Ukuran / Bukti |
|---|---|---|
| **Arsip Rilis Windows** | `dist/release/LookMatch-v1.5.0-win.zip` | **`27.0 MB`** (terkompresi) / **`64.5 MB`** (`LookMatch.lrplugin` terpasang, lulus **NFR-06 $\le 80\text{ MB}$**) |
| **Checksum SHA-256 Windows** | `dist/release/LookMatch-v1.5.0-win.zip.sha256` | `85280a28bf4130844d4000b64918ec7016410ba8455b4e272c1cd4058de9a487` |
| **Arsip Rilis macOS (CI)** | Dihasilkan otomatis oleh `.github/workflows/release.yml` pada tag `v1.5.0` (`LookMatch-v1.5.0-mac.zip`, `-mac-arm64.zip`, `-mac-x86_64.zip`, `SHA256SUMS.txt`) | Packaging & bit POSIX `0o755` terverifikasi lokal via `package_release.py` |
| **Unit & Integration Test** | `pytest engine/tests -v` | ✅ **69 / 69 lulus** (`51.63 s`) termasuk tes `lookmatch version --out` |
| **Audit Statis Lua Produksi** | 9 file Lua di `LookMatch.lrplugin` | ✅ **9 / 9 lulus** (0 file dev, 0 menu dev, 0 `collectgarbage`/`LrSocket`/`LrHttp.get`/`LrHttp.post`) |
| **Pemindaian Windows Defender** | `MpCmdRun.exe -Scan -ScanType 3` pada ZIP & `lookmatch.exe` | ✅ **`found no threats` (`EXIT=0`)** pada kedua target |
| **Uji Ekstrak Bersih (Path Berspasi)** | Ekstrak `LookMatch-v1.5.0-win.zip` ke `%TEMP%\LookMatch Clean Install Test\` + jalankan `version` & `apply-preset` via `cmd.exe /c` | ✅ Lulus penuh (`v1.5.0`, `10 Preset Idol`, `42 sliders`) |

---

## 3. Checklist Rilis `v1.5.0`

- [x] Keputusan model rilis & lisensi dikonfirmasi dengan user (**Gratis Publik, MIT License, GitHub Releases**).
- [x] Packaging `LookMatch.lrplugin` bebas file dev, test, dan menu `LookMatch Dev:*`.
- [x] Engine Windows `onedir` (`64.3 MB`) memenuhi **NFR-06 ($\le 80\text{ MB}$)** dan lulus 69/69 `pytest`.
- [x] Pemindaian **Windows Defender** (`MpCmdRun.exe`): **0 ancaman** pada `lookmatch.exe` dan `LookMatch-v1.5.0-win.zip`.
- [x] `LrPluginInfoProvider` (`PluginInfoProvider.lua`) terpasang dengan versi, tombol **Tes Engine**, **Buka Folder Log**, dan link panduan.
- [x] Dukungan macOS (`arm64`/`x86_64`, `chmod +x`, petunjuk Gatekeeper) + CI GitHub Actions (`ci.yml` & `release.yml`) siap.
- [x] Dokumentasi final lengkap: `README.md`, `README.id.md`, `docs/user-guide.md`, `CHANGELOG.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, dan `assets/screenshots/before-after-demo.jpg`.
- [ ] **Uji manual instalasi bersih di Lightroom Classic (langkah terakhir user):**
  1. Ekstrak `dist/release/LookMatch-v1.5.0-win.zip` ke folder baru (mis. `Documents\Lightroom Plugins\LookMatch.lrplugin`), nonaktifkan/hapus sementara `LookMatch.lrdevplugin` di Plug-in Manager.
  2. Ikuti **3 langkah di `README.md`** apa adanya: *File > Plug-in Manager > Add* → pilih `LookMatch.lrplugin` → klik **Tes Engine** (pastikan muncul `Engine OK, v1.5.0`) → klik **Buka Folder Log** → jalankan **LookMatch...** pada 1 foto RAW.
- [ ] **Publikasi GitHub Release `v1.5.0`** (setelah commit & push): jalankan `git tag v1.5.0 && git push origin v1.5.0` agar GitHub Actions otomatis mem-build paket Windows + macOS (`arm64` & `x86_64`) dan menerbitkan halaman Release beserta `SHA256SUMS.txt`.

---

## 4. Langkah Rilis Versi Berikutnya (SOP Rilis `vX.Y.Z`)

Setiap kali merilis pembaruan LookMatch di masa mendatang:

1. **Perbarui nomor versi** di 4 lokasi (sinkron):
   - `engine/lookmatch/__init__.py` (`__version__`)
   - `engine/pyproject.toml` (`version`)
   - `plugin/LookMatch.lrdevplugin/Info.lua` (`VERSION`)
   - `plugin/LookMatch.lrdevplugin/PluginInfoProvider.lua` (`PLUGIN_VERSION_STR`)
2. **Perbarui `CHANGELOG.md`** (tambahkan bagian `[X.Y.Z] - YYYY-MM-DD`), serta `README.md` / `README.id.md` / `docs/user-guide.md` bila ada fitur baru, dan cek `THIRD_PARTY_NOTICES.md` bila menambah dependensi/skill baru.
3. **Jalankan verifikasi lokal:**
   ```powershell
   engine\.venv\Scripts\pytest.exe engine\tests -v
   engine\.venv\Scripts\python.exe engine\build_exe.py --mode onedir
   engine\.venv\Scripts\python.exe tools\package_release.py --platform win
   ```
4. **Uji Windows Defender & instalasi bersih** dari `dist/release/LookMatch-vX.Y.Z-win.zip` di Lightroom Classic (klik **Tes Engine** di Plug-in Manager).
5. **Commit, tag, dan push untuk memicu CI lintas-platform (Windows + macOS):**
   ```powershell
   git add -A
   git commit -m "chore(release): prepare vX.Y.Z"
   git push origin main
   git tag -a vX.Y.Z -m "LookMatch vX.Y.Z"
   git push origin vX.Y.Z
   ```
6. **Pantau GitHub Actions (`Release LookMatch`)**: pastikan job `build-windows`, `build-macos (arm64)`, `build-macos (x86_64)`, dan `publish-release` semuanya hijau, lalu tinjau halaman GitHub Release dan uji tautan unduhan.
7. *(Opsional di masa depan bila sudah memiliki sertifikat code signing)*: tambahkan GitHub Repository Secrets `WINDOWS_CERT_PFX_BASE64` + `WINDOWS_CERT_PASSWORD` (untuk `signtool.exe`) dan `APPLE_DEVELOPER_ID_CERT_P12` + `APPLE_DEVELOPER_ID_CERT_PASSWORD` + `APPLE_SIGNING_IDENTITY` (untuk `codesign` macOS) — workflow `.github/workflows/release.yml` akan otomatis menandatangani binary tanpa perlu mengubah script build.
