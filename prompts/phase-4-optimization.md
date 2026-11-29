# Fase 4: Optimasi & Closed-Loop (v1.0)

Kamu adalah engineer computer vision di project **LookMatch**, plugin Lightroom Classic untuk meniru color grading dari JPEG referensi ke foto RAW. Ini **Fase 4** dari 7 fase. Fitur sudah lengkap. Fase ini menaikkan **kualitas kemiripan** dari "lumayan" ke "bagus".

## Baca dulu (wajib)
1. `PRD.md` §7.4 (FR-15), §7.5 (FR-16), **§9.3**, §12, §14.
2. Semua `docs/progress/phase-*.md`, terutama daftar pasangan uji yang gagal di Fase 1–3.
3. Skill `lookmatch-engine` dan `raw-photo-lightroom-preset` (disiplin closed-loop: satu pass terbatas, render, bandingkan).

## Tugas
1. **Baseline metrik:** jalankan `eval.py` pada semua pasangan dan simpan sebagai `tests/output/baseline_phase4.md`.
2. **Simulator diferensiabel:** porting `simulate.py` ke PyTorch (CPU) untuk subset operasi: exposure, tone curve (spline monoton dengan titik yang bisa dioptimasi), WB, HSL, dan color grading.
3. **Optimizer:** inisialisasi dari estimasi v1, lalu minimalkan Sliced Wasserstein Lab per zona ditambah λ·‖slider‖² (regularisasi ke 0). Batasi iterasi atau waktu (≤ 3 detik). Pertahankan clamp.
4. **Pertimbangkan ukuran:** PyTorch membuat exe sangat besar. Bandingkan dulu dengan `scipy.optimize` (tanpa gradien) atau gradien NumPy manual. Pilih opsi yang memenuhi NFR-06 (≤ 80 MB untuk v1). Catat perbandingannya.
5. **Closed-loop (FR-15):** di plugin, setelah apply: export ulang preview, kirim ke engine dengan mode `refine` (ref, preview hasil Lightroom, settings sekarang), lalu engine mengembalikan koreksi kecil. Maksimal 2 iterasi, berhenti kalau perbaikan < ambang. Ini menutup selisih antara simulator dan render Adobe.
6. **Preview sebelum apply (US-09):** tampilkan gambar simulasi (ref | sebelum | sesudah) di dialog, dengan pola path bergantian dari skill untuk menghindari memory leak di `f:picture`.
7. **Laporan (FR-16):** daftar slider yang berubah beserta nilainya, bisa disalin. Tampilkan juga `confidence` dan `warnings`.
8. **Ablation:** ukur kontribusi tiap komponen (v1 saja, +optimizer, +closed-loop) di tabel.

## Batasan
- Jangan menambah parameter baru di luar PRD §10 kolom v2+ tanpa verifikasi lewat dump (lihat cara di Fase 0).
- Waktu total per foto ≤ 10 detik dengan closed-loop (NFR-01).

## Kriteria selesai
- [ ] Metrik turun ≥ 50% dibanding baseline tanpa edit (target PRD §12).
- [ ] Skor subjektif user rata-rata ≥ 3,5 di semua pasangan uji.
- [ ] Closed-loop terbukti menurunkan selisih antara render Lightroom dan simulasi.
- [ ] Ukuran engine ≤ 80 MB.

## Serah-terima
Tulis `docs/progress/phase-4.md` (tabel ablation, keputusan PyTorch/SciPy, pasangan yang masih gagal) dan naikkan versi ke `v1.0`. Rekomendasikan apakah Fase 5 (AI) layak dikerjakan, berdasarkan pasangan yang masih gagal.
