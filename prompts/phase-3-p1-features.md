# Fase 3: Fitur P1 (v0.5)

Kamu adalah engineer di project **LookMatch**, plugin Lightroom Classic untuk meniru color grading dari JPEG referensi ke foto RAW. Ini **Fase 3** dari 7 fase. MVP sudah jalan, sekarang kita tambahkan kontrol untuk user.

## Baca dulu (wajib)
1. `PRD.md` §5 (US-05–US-08), §7.3 (FR-10, FR-11), §7.4 (FR-14), §9.2 langkah #2 dan #8.
2. `docs/progress/phase-2.md` dan fase-fase sebelumnya.
3. Skill `adobe-plugin-development` (develop presets: `LrApplication.addDevelopPresetForPlugin`, `lrc-sdk.md`), `raw-photo-lightroom-preset` (validasi key preset dan `scripts/generate_xmp_preset.py`), dan `lookmatch-engine`.

## Tugas
1. **Grup slider (FR-10):** checkbox Tone & Kontras, White Balance, Color Grading, HSL, Grain/Vignette. Grup yang tidak dicentang **tidak dikirim** ke `applyDevelopSettings`, jadi nilainya tetap seperti di baseline. Pemetaan grup ke key ada di satu tabel (`params.py` dan cerminannya di Lua, atau dikirim lewat JSON dari engine supaya tidak dobel).
2. **Lindungi kulit (FR-11):** aktifkan masker kulit di engine. Clamp Orange/Red HSL ±15, dan keluarkan piksel kulit dari estimasi WB dan color grading. Default **ON** kalau proporsi piksel kulit > 3%. Tambahkan tes: foto potret dengan referensi bertint hijau tidak boleh menghasilkan hue Orange bergeser lebih dari batas.
3. **Efek (PRD §9.2 #8):** estimasi vignette (rasio luminance tepi/tengah) dan grain (energi frekuensi tinggi di area datar), dengan tes sintetis.
4. **Simpan sebagai Preset (FR-14):** buat develop preset di folder "LookMatch" dengan nama dari user. Isinya hanya key hasil LookMatch, tanpa crop, profil, atau lens. Cek dulu apakah `addDevelopPresetForPlugin` cukup. Kalau perlu file `.xmp`, pakai pola validasi dari skill `raw-photo-lightroom-preset`.
5. **Batch yang matang:** progress per foto, tombol batal (`LrProgressScope:isCanceled()`), ringkasan di akhir ("18 berhasil, 2 gagal: ..."). Foto yang gagal tidak menghentikan foto lain.
6. **Referensi dari katalog (US-10, opsional kalau sempat):** opsi "pakai foto terpilih pertama sebagai referensi".
7. Perbarui `docs/user-guide.md`.

## Batasan
- Belum ada closed-loop atau optimasi (itu Fase 4).
- Dialog tetap ringkas. Kalau opsi terlalu banyak, kelompokkan ke bagian "Lanjutan" yang bisa disembunyikan.

## Kriteria selesai
- [ ] Setiap grup bisa dimatikan, dan slider grup itu terbukti tidak berubah (cek lewat dump sebelum/sesudah).
- [ ] Tes kulit lolos. User menguji 3 potret dan tidak ada kulit yang aneh.
- [ ] Preset tersimpan, muncul di panel Presets, dan saat diterapkan ke foto lain hasilnya sama.
- [ ] Batch 50 foto dengan pembatalan di tengah berjalan aman.

## Serah-terima
Tulis `docs/progress/phase-3.md` dan naikkan versi ke `v0.5`.
