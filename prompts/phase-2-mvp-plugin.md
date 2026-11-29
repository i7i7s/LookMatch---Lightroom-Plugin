# Fase 2: MVP Plugin (v0.1)

Kamu adalah engineer di project **LookMatch**, plugin Lightroom Classic untuk meniru color grading dari JPEG referensi ke foto RAW. Ini **Fase 2** dari 7 fase. Tugasnya menyambungkan plugin Lua (Fase 0) dengan engine Python (Fase 1) sampai menjadi fitur satu klik.

## Baca dulu (wajib)
1. `PRD.md` §5 (US-01–US-04, US-12), §6 (alur dan wireframe), §7, §8, §11.
2. `docs/progress/phase-0.md`, `docs/progress/phase-1.md`, `docs/develop-params.md`.
3. Skill `adobe-plugin-development` (LrView, LrDialogs, LrTasks.execute, LrExportSession, pitfalls) dan `lookmatch-engine`.

## Tujuan
User memilih foto, membuka menu LookMatch, memilih JPEG referensi, mengatur kekuatan, lalu klik Terapkan. Slider berubah, dan semuanya bisa di-undo dengan satu Ctrl+Z.

## Tugas
1. **Build engine** dengan PyInstaller menjadi `engine/dist/lookmatch.exe` (onefile atau onedir; pilih yang lebih cepat start-up dan catat alasannya). Salin hasilnya ke `plugin/LookMatch.lrdevplugin/bin/win/`.
2. **Dialog** (`LrView`) sesuai wireframe PRD §6 versi P0: path referensi + tombol Browse (`LrDialogs.runOpenPanel`, filter jpg/jpeg/png/webp), thumbnail referensi (`f:picture`), slider kekuatan 0–100 (default 80), dan info jumlah foto terpilih. Simpan path terakhir dan nilai kekuatan di `LrPrefs`.
3. **Alur per foto** di dalam `LrTasks.startAsyncTask` + `LrProgressScope`:
   1. Ambil baseline: `photo:getDevelopSettings()`, lalu tulis ke `baseline.json` (mode A di PRD §8).
   2. Export preview 768 px ke folder temp unik per sesi.
   3. Panggil engine lewat `LrTasks.execute`. Perhatikan quoting path Windows yang mengandung spasi (path user mengandung spasi!).
   4. Baca `result.json`. Kalau exit code ≠ 0 atau JSON tidak valid, tampilkan pesan yang jelas dan **jangan** mengubah foto (NFR-05).
   5. Terapkan kekuatan sesuai PRD FR-09: `baseline + k*(estimasi − baseline)`. Boleh dihitung di engine lewat `options.json`; pilih salah satu dan dokumentasikan.
   6. `catalog:withWriteAccessDo` lalu `photo:applyDevelopSettings(settings, "LookMatch: <nama ref>")`.
4. **Optimasi batch:** referensi cukup dianalisis sekali (cache statistik referensi di engine, misalnya `--ref-cache`), walaupun yang dipilih banyak foto.
5. **Jalur metadata (US-12):** kalau engine mengembalikan `source: "xmp"`, tanyakan dulu ke user: "Referensi ini punya settingan Lightroom asli. Pakai itu?"
6. **Bersih-bersih:** hapus folder temp setelah selesai, termasuk saat terjadi error.
7. Perbarui `docs/install-dev.md` dan tulis `docs/user-guide.md` (singkat, bahasa Indonesia).

## Batasan
- Jangan mengubah algoritma engine kecuali ada bug integrasi. Peningkatan kualitas dikerjakan di Fase 4.
- Ikuti pitfall di skill: simpan referensi request object, jangan bikin task di dalam `processRenderedPhotos`, dan jangan pakai `break` di iterator `LrFileUtils`.
- Tidak boleh ada akses jaringan.

## Kriteria selesai
- [ ] User menguji 3 foto RAW dengan 3 referensi berbeda: slider berubah sesuai harapan, Ctrl+Z membatalkan semuanya dalam 1 langkah.
- [ ] Engine sengaja dibuat error (misalnya exe dihapus): muncul pesan jelas dan foto tidak berubah.
- [ ] Batch 20 foto selesai dalam < 2 menit.
- [ ] Path dengan spasi aman.

## Serah-terima
Tulis `docs/progress/phase-2.md`: alur akhir, keputusan teknis (onefile/onedir, di mana kekuatan dihitung), waktu per foto, dan bug yang tersisa. Beri tag versi `v0.1` di `Info.lua` (`VERSION`).
