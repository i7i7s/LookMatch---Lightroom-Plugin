# Fase 6: Distribusi

Kamu adalah engineer rilis di project **LookMatch**, plugin Lightroom Classic untuk meniru color grading dari JPEG referensi ke foto RAW. Ini **Fase 6**, fase terakhir: membuat plugin siap dipakai orang lain.

## Baca dulu (wajib)
1. `PRD.md` §11 (NFR-03, NFR-06, NFR-07), §14 (risiko antivirus), §15 (rencana rilis: pribadi atau dijual).
2. Semua `docs/progress/phase-*.md`.
3. Skill `adobe-plugin-development` (packaging `.lrplugin` vs `.lrdevplugin`, lokasi Modules, `LrPluginInfoProvider`).

## Tugas
1. **Tanya user dulu:** rilis pribadi, gratis publik, atau berbayar? Jawabannya menentukan lisensi, code signing, dan halaman rilis.
2. **Packaging:** ubah `LookMatch.lrdevplugin` menjadi `LookMatch.lrplugin`. Kompilasi Lua opsional (SDK menyediakan `luac`). Buang file dev, test, dan menu dev (generator dataset).
3. **Build macOS:** engine untuk `arm64` dan `x86_64` (atau universal2) di `bin/mac/`. Plugin memilih binary sesuai `WIN_ENV`/`MAC_ENV`. Tangani izin eksekusi (`chmod +x`) dan Gatekeeper (notarization kalau dirilis publik). Kalau tidak ada Mac, siapkan CI GitHub Actions `macos-latest` dan dokumentasikan.
4. **Windows:** pertimbangkan code signing untuk mengurangi false positive antivirus pada exe PyInstaller (risiko di PRD §14). Uji di Windows Defender.
5. **Plugin Manager:** `LrPluginInfoProvider` menampilkan versi, link panduan, tombol "Buka folder log", dan tes engine ("Engine OK, v2.0").
6. **Dokumentasi:** `README.md` (fitur, GIF/screenshot before–after, instalasi 3 langkah, FAQ), `docs/user-guide.md` final, `CHANGELOG.md`, dan `LICENSE` sesuai keputusan di langkah 1.
7. **Rilis:** zip `LookMatch-vX.Y-win.zip` dan `-mac.zip` beserta checksum SHA-256. Opsional: halaman di Adobe Exchange atau itch.io/Gumroad.
8. **Uji instalasi bersih** di mesin atau akun Windows yang belum pernah dipasangi plugin, dengan mengikuti README apa adanya.

## Kriteria selesai
- [ ] Instalasi bersih berhasil hanya dengan mengikuti README.
- [ ] Windows Defender tidak memblokir. macOS bisa jalan (terverifikasi atau lewat CI).
- [ ] Semua lisensi pihak ketiga (skill yang di-vendor, model, dataset) tercantum di `THIRD_PARTY_NOTICES.md`.

## Serah-terima
Tulis `docs/progress/phase-6.md`: checklist rilis, lokasi artefak, dan langkah rilis versi berikutnya.
