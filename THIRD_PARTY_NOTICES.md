# Third-Party Notices & Licenses

**LookMatch** itself is licensed under the **MIT License** (see [`LICENSE`](LICENSE)).

This document lists all third-party software, bundled runtime components, vendored development skills, type stubs, and research references associated with this repository and its packaged `.lrplugin` distributions.

---

## 1. Bundled Runtime Components (Distributed inside `LookMatch.lrplugin`)

The standalone engine binary (`bin/win/lookmatch.exe` on Windows and `bin/mac/*/lookmatch` on macOS) bundles the following open-source components:

| Component | Version | License | Source / Project |
|---|---|---|---|
| **Python Runtime** | 3.11.x | PSF License 2.0 | https://www.python.org/ |
| **NumPy** | 2.4.x (`>=1.26,<3.0`) | BSD-3-Clause *(includes bundled OpenBLAS/LAPACK under BSD-3-Clause)* | https://numpy.org/ |
| **Pillow (PIL Fork)** | 11.x (`>=10.2,<12.0`) | MIT-CMU License | https://python-pillow.org/ |
| **PyInstaller Bootloader** | 6.x (`>=6.0,<7.0`) | GPLv2-or-later with **Bootloader Exception** *(explicitly allows distributing built executables under any license, including MIT)* | https://pyinstaller.org/ |

### Key License Summaries

- **PSF License 2.0 (Python):** Permissive open-source license permitting redistribution in binary form with copyright notice.
- **BSD-3-Clause (NumPy, OpenBLAS):** Copyright (c) NumPy Developers / The OpenBLAS Project. Redistribution permitted with copyright notice and disclaimer.
- **MIT-CMU (Pillow):** Copyright (c) 1997-2011 by Secret Labs AB, Copyright (c) 1995-2011 by Fredrik Lundh and contributors, Copyright (c) 2010-present by Jeffrey A. Clark and contributors.
- **PyInstaller Bootloader Exception:** Per PyInstaller's `COPYING.txt`, the PyInstaller bootloader exception grants permission to bundle and distribute the resulting executable under LookMatch's MIT License without applying GPL copyleft terms to LookMatch's code.

---

## 2. Vendored Skills & Type Stubs (Repository Only — Not Bundled in `.lrplugin`)

The following third-party resources are vendored in this Git repository strictly for development, linting, and AI-assisted SDK reference. They are **not** included inside the distributed `LookMatch.lrplugin` packages:

| Resource | Path in Repo | Upstream Source | License |
|---|---|---|---|
| **adobe-plugin-development** | `.agents/skills/adobe-plugin-development/` | [kevinkiklee/adobe-plugin-skills](https://github.com/kevinkiklee/adobe-plugin-skills) | MIT License |
| **raw-photo-lightroom-preset** | `.agents/skills/raw-photo-lightroom-preset/` | [Automaat/lightroom-mcp](https://github.com/Automaat/lightroom-mcp) | MIT License |
| **lightroom-sdk-types** | `tools/lightroom-sdk-types/` | [syrup-murayama/lightroom-sdk-types](https://github.com/syrup-murayama/lightroom-sdk-types) | MIT License (`Copyright (c) 2026 syrup-murayama`) |

---

## 3. Development & Test-Only Packages (Not Bundled in `.lrplugin`)

| Component | Purpose | License |
|---|---|---|
| **pytest** (`>=8.0,<9.0`) | Automated unit & integration tests (`engine/tests/`) | MIT License |
| **SciPy** (`>=1.12,<2.0`) | Phase 4 optimizer ablation benchmarks only (`engine/benchmark_phase4.py`); explicitly excluded from PyInstaller builds | BSD-3-Clause |
| **setuptools & wheel** | Python packaging (`engine/pyproject.toml`) | MIT License |

---

## 4. Excluded Research Models & Datasets (NOT Distributed)

To preserve 100% MIT license compatibility and keep LookMatch lightweight (`<= 80 MB`), the following academic models and datasets referenced during development are **strictly excluded** from both this Git repository (via `.gitignore`) and all release binaries:

| Reference | License / Restriction | Status in LookMatch |
|---|---|---|
| **Deep Preset** — Ho & Zhou, *Deep Preset: Blending and Retouching Photos with Color Style Transfer*, WACV 2022 ([github.com/minhmanho/deep_preset](https://github.com/minhmanho/deep_preset)) | Non-commercial / academic research use only | Evaluated in Phase 5A (`research/phase5/`) and officially decided **NO-GO**. Zero weights, checkpoints, or source code are committed or distributed. |
| **MIT-Adobe FiveK Dataset** — Bychkovsky et al., CVPR 2011 | Academic research dataset license | Referenced only in `PRD.md`; not downloaded, committed, or distributed. |
| **Personal Evaluation Test Pairs** (`tests/fixtures/`) | Private / third-party photographs | Excluded via `.gitignore`; never committed or distributed. |

---

## 5. Academic & Platform Acknowledgements

- **Adobe Lightroom Classic SDK** — LookMatch targets Adobe's documented public Lightroom Classic Lua SDK (`LrApplication`, `LrCatalog`, `LrDialogs`, `LrExportSession`, `LrFileUtils`, `LrHttp.openUrlInBrowser`, `LrLogger`, `LrPathUtils`, `LrPrefs`, `LrProgressScope`, `LrShell`, `LrSystemInfo`, `LrTasks`, `LrView`).
- **Color Science & Transfer References:** Reinhard et al. (*Color Transfer between Images*, IEEE CG&A 2001); Immerkaer (*Fast Noise Variance Estimation*, CVIU 1996); Fritsch & Carlson (*Monotone Piecewise Cubic Interpolation*, SIAM J. Numer. Anal. 1980).
- **Trademarks:** Adobe, Lightroom, and Lightroom Classic are registered trademarks of Adobe Inc. LookMatch is an independent open-source project and is not affiliated with, endorsed by, or sponsored by Adobe Inc.
