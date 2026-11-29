# Fase 0: Riset & Setup

Kamu adalah engineer yang membangun **LookMatch**, plugin Lightroom Classic untuk meniru color grading dari JPEG referensi ke foto RAW. Ini **Fase 0** dari 7 fase.

## Baca dulu (wajib)
1. `PRD.md`, terutama §1, §8 (arsitektur), §10 (parameter), §13 (milestone).
2. Skill `.agents/skills/adobe-plugin-development/SKILL.md`. Bagian LrC di `lrc-sdk.md` §1 (Info.lua) dan §7 (develop parameters) dibaca sesuai kebutuhan.
3. Skill `.agents/skills/lookmatch-engine/SKILL.md`.

## Tujuan fase ini
Membuktikan bahwa kita bisa (a) memuat plugin, (b) **membaca** semua develop settings sebuah foto, (c) **menulis** slider ke foto, dan (d) **meng-export preview** kecil ke folder temp. Selain itu, membuat daftar nama parameter yang **terverifikasi** di Lightroom milik user.

## Tugas
1. Buat struktur folder sesuai `prompts/README.md`, plus `.gitignore` (abaikan `tests/fixtures/*.jpg|*.dng|*.nef|*.cr3|*.arw`, `engine/dist/`, `__pycache__/`, folder temp).
2. Buat `plugin/LookMatch.lrdevplugin/` dengan isi:
   - `Info.lua`: `LrSdkVersion = 12.0`, `LrSdkMinimumVersion = 12.0`, `LrToolkitIdentifier = "com.lookmatch.plugin"`, menu di `LrLibraryMenuItems` dan `LrExportMenuItems`.
   - Menu **"LookMatch: Dump Develop Settings"**: untuk foto terpilih, panggil `photo:getDevelopSettings()` lalu tulis ke `~/LookMatch/dump_<namafile>.json`. Tulis JSON secara manual karena Lua 5.1 tidak punya json: buat `JSON.lua` minimal sendiri, tanpa dependensi. Sertakan juga `photo:getRawMetadata("fileFormat")` dan versi Lightroom (`LrApplication.versionString()`).
   - Menu **"LookMatch: Test Write"**: terapkan `{ Exposure2012 = 0.5, ColorGradeShadowHue = 200, ColorGradeShadowSat = 20 }` lewat `photo:applyDevelopSettings()` di dalam `catalog:withWriteAccessDo`, dengan nama history "LookMatch Test".
   - Menu **"LookMatch: Test Export Preview"**: export foto terpilih lewat `LrExportSession` ke JPEG sRGB, sisi panjang 768 px, kualitas 90, di folder temp (`LrPathUtils.getStandardFilePath("temp")`). Tampilkan path hasilnya di dialog.
   - Logging lewat `LrLogger` ke logfile.
3. Tulis `docs/install-dev.md`: cara menambahkan plugin lewat File > Plug-in Manager > Add, dan lokasi log di Windows.
4. **Minta user** menjalankan ketiga menu pada (a) 1 file RAW dan (b) 1 file JPEG, lalu mengirimkan file `dump_*.json` dan hasil uji. **Tunggu sampai user membalas.**
5. Dari hasil dump, buat `docs/develop-params.md`: tabel nama parameter yang benar-benar ada, nilai default, dan catatan. Wajib dicek:
   - Nama untuk WB di RAW vs JPEG (`Temperature` vs `IncrementalTemperature`?)
   - Format `ToneCurvePV2012` dan apakah perlu `ToneCurveName2012`
   - Nama typo resmi (`HueAdjustmentMagenha`, `LuminanceAdjustmentAque`?)
   - Semua key Color Grading
   - `ProcessVersion`
6. Perbarui bagian "Verify against..." di `.agents/skills/lookmatch-engine/SKILL.md` dengan temuan nyata.

## Batasan
- Lua 5.1 saja. Tidak ada library eksternal.
- Jangan pakai `LrDevelopController` untuk batch. Gunakan `applyDevelopSettings` (lihat skill).
- Jangan menulis apa pun ke foto selain di menu "Test Write".

## Kriteria selesai
- [ ] Plugin muncul di Plug-in Manager tanpa error.
- [ ] Dump JSON RAW dan JPEG sudah diterima dari user.
- [ ] Test Write mengubah slider dan bisa di-undo 1 langkah (dikonfirmasi user).
- [ ] Test Export menghasilkan JPEG 768 px (dikonfirmasi user).
- [ ] `docs/develop-params.md` selesai dan skill `lookmatch-engine` sudah diperbarui.

## Serah-terima
Tulis `docs/progress/phase-0.md` berisi: yang sudah dibuat, hasil verifikasi parameter, masalah yang ditemukan, dan hal yang harus diketahui Fase 1. Akhiri dengan ringkasan singkat ke user.
