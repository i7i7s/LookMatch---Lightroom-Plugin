# Prompt per Fase: LookMatch

Setiap file di folder ini adalah prompt siap pakai untuk agent AI (Antigravity, Claude Code, dll.). Satu fase = satu sesi chat baru.

| File | Fase | Hasil akhir | Butuh kamu? |
|---|---|---|---|
| [phase-0-setup.md](phase-0-setup.md) | Riset & setup | Plugin dasar jalan, nama slider terverifikasi | ✅ Jalankan plugin di Lightroom, kirim file dump |
| [phase-1-engine-prototype.md](phase-1-engine-prototype.md) | Prototipe engine | CLI Python yang menghasilkan slider dan preview simulasi | ✅ Siapkan foto uji, nilai hasilnya |
| [phase-2-mvp-plugin.md](phase-2-mvp-plugin.md) | MVP plugin | v0.1: plugin dan engine terhubung, satu klik langsung jadi | ✅ Uji di Lightroom |
| [phase-3-p1-features.md](phase-3-p1-features.md) | Fitur P1 | v0.5: batch, preset, grup slider, lindungi kulit | ✅ Uji di Lightroom |
| [phase-4-optimization.md](phase-4-optimization.md) | Optimasi | v1.0: simulator, closed-loop, laporan | ✅ Uji kualitas |
| [phase-5-ai-model.md](phase-5-ai-model.md) | Model AI *(jalur utama PRD)* | v2.0: Deep Preset / model sendiri via ONNX | ✅ GPU / Colab, keputusan go/no-go |
| [phase-5b-idol-presets.md](phase-5b-idol-presets.md) | **Fase 5 Cadangan:** Idol Look Studio *(jika AI no-go)* | v1.5: 10 Preset Adaptif Korea × JKT48 (low-light, homma pastel, 2-shot), parameter `v2+`, & efek cepat | ✅ Uji visual foto idol di Lightroom |
| [phase-6-distribution.md](phase-6-distribution.md) | Distribusi | Installer, build macOS, dokumentasi | ✅ Keputusan rilis |

## Cara pakai
1. Buka **chat baru** untuk setiap fase supaya konteksnya bersih.
2. Copy isi file fase, paste ke agent, lalu kirim.
3. Di akhir fase, agent wajib menulis `docs/progress/phase-N.md` (catatan serah-terima). Fase berikutnya membaca catatan ini.
4. **Jangan lompat fase.** Tiap fase punya "Kriteria selesai" yang harus lolos dulu.
5. Kalau agent bertanya atau butuh kamu menjalankan sesuatu di Lightroom, lakukan lalu balas dengan hasilnya.

## Aturan bersama (sudah tertulis di tiap prompt)
- Sumber kebenaran: `PRD.md`, kemudian skill di `.agents/skills/`, kemudian `docs/progress/`.
- Struktur folder:
  ```
  plugin/LookMatch.lrdevplugin/   # Lua (Lightroom Classic)
  engine/lookmatch/               # paket Python
  engine/tests/                   # pytest
  tests/fixtures/                 # foto uji (ref + target), TIDAK di-commit kalau besar
  docs/progress/                  # catatan serah-terima per fase
  ```
- Kalau PRD harus berubah, agent mengusulkan perubahannya dan **tidak** mengubah PRD diam-diam.
