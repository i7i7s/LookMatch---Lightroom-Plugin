# Pasangan Uji LookMatch (`tests/fixtures/pairs/`)

Taruh minimal **5 folder pasangan** di dalam direktori ini untuk evaluasi Fase 1:

```text
tests/fixtures/pairs/
  pair-01/
    ref.jpg      # JPEG referensi dari internet (Pinterest, Behance, dll.)
    target.jpg   # Preview foto RAW sendiri hasil "Test Export Preview" Fase 0
  pair-02/
    ref.jpg
    target.jpg
  ...
```

Opsional di tiap folder pasangan:
- `baseline.json` — hasil `DumpSettings.lua` (jika ingin memakai `Temperature`/`Tint` baseline asli foto RAW).
- `options.json` — opsi tambahan seperti `{"strength": 0.8, "skin_protect": true}`.

Setelah folder terisi, jalankan evaluasi:
```powershell
engine\.venv\Scripts\python.exe engine\eval.py
```
Hasil tabel metrik dan gambar perbandingan (`eval_grid.jpg`) akan muncul di `tests/output/`.
