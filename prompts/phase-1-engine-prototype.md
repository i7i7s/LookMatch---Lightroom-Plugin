# Fase 1: Prototipe Engine (Python CLI)

Kamu adalah engineer computer vision di project **LookMatch**, plugin Lightroom Classic untuk meniru color grading dari JPEG referensi ke foto RAW. Ini **Fase 1** dari 7 fase. Di fase ini Lightroom belum dipakai sama sekali, karena fokusnya ke "otak" engine.

## Baca dulu (wajib)
1. `PRD.md` §7.2–7.3, **§9 (algoritma)**, §10, §12 (metrik).
2. `docs/progress/phase-0.md` dan `docs/develop-params.md` (nama parameter yang sudah terverifikasi).
3. Skill `.agents/skills/lookmatch-engine/SKILL.md` (kontrak CLI, rentang clamp, konvensi analisis).
4. Skill global `color-expert` kalau butuh rujukan CIELAB, chroma, atau hue.

## Tujuan
CLI `lookmatch analyze` yang menerima JPEG referensi dan preview target, lalu menghasilkan `result.json` berisi slider Lightroom. Sertakan juga **preview simulasi** supaya kualitasnya bisa dinilai tanpa Lightroom.

## Tugas
1. Siapkan `engine/` dengan `pyproject.toml` (Python 3.11): `numpy`, `opencv-python-headless`, `scikit-image`, `pillow`, `scipy`, serta `pytest` sebagai dependensi dev. Gunakan venv di `engine/.venv`.
2. Struktur modul (boleh disesuaikan, tapi tiap estimator harus bisa diuji sendiri):
   ```
   lookmatch/
     cli.py            # argparse: analyze, simulate
     io.py             # load + resize 512px, sRGB->Lab, mask clipping
     xmp.py            # deteksi & parse blok XMP crs: di JPEG (FR-04/05)
     params.py         # SATU tabel nama parameter + rentang + clamp (dari develop-params.md)
     estimators/
       tone.py         # Exposure, Contrast, ToneCurve (PRD §9.2 #3)
       white_balance.py# Temp/Tint dari piksel near-neutral (#4)
       color_grading.py# per zona Shadow/Mid/Highlight (#5)
       hsl.py          # 8 band, skip band < 2% (#6)
       saturation.py   # Vibrance/Saturation (#7)
       skin.py         # masker kulit YCrCb (#2)
     simulate.py       # renderer kasar: terapkan slider ke gambar (untuk preview & evaluasi)
     metrics.py        # Sliced Wasserstein per zona Lab
   ```
3. `xmp.py`: kalau referensi punya `crs:` settings, kembalikan `source: "xmp"` dan settings aslinya. Set `AlreadyApplied` ke false dan buang key crop atau geometri.
4. `simulate.py` tidak harus identik dengan Adobe. Cukup konsisten: exposure (gain linear), tone curve (interpolasi monoton), WB (geser a\*/b\*), HSL per band, dan color grading per zona dengan blending halus.
5. Perintah tambahan: `lookmatch simulate --target X --settings result.json --out preview.jpg`, ditambah opsi `--compare` yang membuat gambar berdampingan (ref | target | hasil).
6. **Tes sintetis (wajib):** ambil gambar netral, terapkan transformasi yang diketahui lewat `simulate.py` (misalnya +0.5 EV, shadow teal hue 190 sat 25, saturation −20), lalu pastikan estimator memulihkannya dalam toleransi yang wajar. Satu tes per estimator.
7. Skrip evaluasi `engine/eval.py`: jalankan semua pasangan di `tests/fixtures/pairs/*/` (`ref.jpg`, `target.jpg`). Output: tabel metrik (baseline vs hasil, persentase penurunan) dan grid gambar perbandingan di `tests/output/`.
8. **Minta user** mengisi `tests/fixtures/pairs/` dengan minimal 5 pasangan (JPEG referensi dari internet dan preview foto mereka sendiri hasil "Test Export Preview" dari Fase 0). Sementara menunggu, kerjakan dengan gambar uji yang dibuat sendiri.

## Batasan
- Semua logika estimasi ada di Python. Hindari "magic number" yang tersebar: taruh konstanta di satu file config.
- Jangan pakai deep learning di fase ini.
- Jangan menyalin warna rata-rata. Ikuti PRD §9.1 (piksel near-neutral, band yang ada di kedua foto).
- Output wajib lolos clamp di `params.py` dan memakai nama parameter dari `develop-params.md`.

## Kriteria selesai
- [ ] `pytest` hijau, termasuk tes sintetis untuk setiap estimator.
- [ ] `lookmatch analyze` selesai dalam < 3 detik per pasangan (CPU) dan mengeluarkan JSON sesuai kontrak.
- [ ] `eval.py` di pasangan user: metrik turun ≥ 30% (target sementara; target final 50% ada di Fase 4).
- [ ] Gambar perbandingan sudah ditunjukkan ke user, dan user memberi skor 1–5 per pasangan.

## Serah-terima
Tulis `docs/progress/phase-1.md`: arsitektur engine, hasil metrik per pasangan, skor user, kelemahan yang terlihat (pasangan mana yang gagal dan kenapa), serta catatan untuk integrasi di Fase 2.
