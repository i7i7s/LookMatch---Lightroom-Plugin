# Fase 5: Model AI (v2.0)

Kamu adalah ML engineer di project **LookMatch**, plugin Lightroom Classic untuk meniru color grading dari JPEG referensi ke foto RAW. Ini **Fase 5** dari 7 fase. Pendekatan klasik sudah mentok. Tugas fase ini menguji apakah model terlatih memberi hasil lebih baik, dengan keputusan **go/no-go berbasis data**.

## Baca dulu (wajib)
1. `PRD.md` **§9.4**, §11 (NFR-06: ≤ 250 MB dengan ONNX), §12, §14.
2. `docs/progress/phase-4.md` (pasangan yang gagal dan rekomendasi).
3. Repo **Deep Preset**: https://github.com/minhmanho/deep_preset. Baca README, lisensi, dan daftar parameter yang diprediksi.

## Tugas
### 5A: Evaluasi model siap pakai (lakukan dulu, jangan langsung training)
1. Cek **lisensi** Deep Preset. Kalau tidak boleh dipakai komersial dan user berencana menjual plugin, laporkan ke user sebelum lanjut.
2. Jalankan model pretrained (di Colab kalau tidak ada GPU lokal) pada semua pasangan uji. Petakan output parameternya ke nama di `docs/develop-params.md`. Catat parameter yang tidak cocok atau tidak tersedia.
3. Bandingkan dengan v1.0 (Fase 4) memakai `eval.py` dan skor user. **Go/no-go:** lanjut ke 5B hanya kalau ada peningkatan berarti pada pasangan yang gagal.

### 5B: Fine-tune / training sendiri (kalau go)
4. **Dataset sintetis:** buat skrip di plugin (menu dev) yang menerapkan preset acak, dengan rentang sesuai clamp, ke N foto lalu meng-export hasilnya. Simpan triplet (preview asli, preview hasil, slider JSON). Sumber foto: foto user sendiri, MIT-Adobe FiveK, dan Flickr2K (cek lisensi masing-masing).
5. **Pasangan latih:** input = (target A tanpa edit, referensi B dengan isi berbeda tapi preset sama), label = slider preset. Ini yang mengajari model memisahkan gaya dari isi.
6. Training (PyTorch, di Colab atau GPU), lalu validasi pada foto yang tidak pernah dilihat model, termasuk referensi internet asli.
7. **Gabungkan:** prediksi model menjadi inisialisasi optimizer Fase 4, lalu closed-loop. Model menggantikan estimator v1, tidak menggantikan seluruh pipeline.
8. **Export ke ONNX.** Engine memakai `onnxruntime` (CPU) dan tidak membundel PyTorch. Ukur ukuran file dan waktu inferensi.
9. Fallback: kalau model gagal dimuat, gunakan estimator v1.

## Batasan
- Jangan pernah memakai foto user untuk training tanpa izin eksplisit.
- Inferensi harus offline, di CPU, dan ≤ 2 detik per foto.

## Kriteria selesai
- [ ] Laporan 5A (lisensi, tabel perbandingan, keputusan go/no-go) sudah disetujui user.
- [ ] (Kalau go) skor user rata-rata ≥ 4,0, metrik lebih baik daripada v1.0, engine ≤ 250 MB.

## Serah-terima
Tulis `docs/progress/phase-5.md` (keputusan, metrik, cara reproduksi training, lokasi model, lisensi). Kalau go, naikkan versi ke `v2.0`.
