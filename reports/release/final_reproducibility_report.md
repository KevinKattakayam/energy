# Final reproducibility verification

Python 3.12 was used throughout. Before verification the host had about 4.4 GiB of available RAM, 989 MiB of swap in use with negligible sampled activity, zero current memory pressure, and 13 GiB of free disk. Numerical workloads ran on CPU with one OpenMP, BLAS and MKL thread. The top-level versions are pinned. Transitive dependencies resolve at install time.

| Operation | Evidence | Status |
|---|---|---|
| Fresh dependency installation | Fresh Python 3.12 venv, pip install using requirements.txt, pip check | PASS |
| Full regression | Fresh venv against the working tree and existing trusted raw files and artifacts. 58 passed in 17.83 s, including exact CLI/dashboard parity | PASS |
| Raw-free fixture | Copied candidate files without ignored data, models or local environments. Sequence training followed by the CI pytest selector. 55 passed and 2 deselected in 8.39 s | PASS |
| Publisher verification | Fresh Figshare article metadata matched file ID 10797959, 589,226,996 bytes, recorded MD5 and CC0. SHA-256 checks matched the retained archive and seven extracted meters. Committed processed CSVs match HEAD | PASS |
| Dataset acquisition | Existing publisher-matched archive reverified. Full network download was retained from prior evidence | PASS (retained download) |
| Source manifest and full raw audit | Retained execution in the ledger and provenance reports, with fresh archive and meter fingerprint verification | PASS (retained execution) |
| Reconstruction | Ten rows per admitted meter reconstructed in disposable storage with source fingerprint enforcement | PASS |
| Phase 2 benchmark and Phase 3 backtests | Retained execution and preserved reports. Fresh fold CSV check counted 90 rows, 25,216 sampled cases and five persistence underperformances. Full backtest and supplemental resume were not rerun | PASS (retained execution) |
| Research generation | Retained training and fresh deep validation of all 30 artifacts, including dependencies, configuration, checksums, ordered schemas and code fingerprints | PASS |
| Activation and rollback | Real model directories copied to disposable storage, rolled back to Phase 2 and reactivated research_v1. Regression fixtures also cover rejected activation and pointer preservation | PASS |
| CLI forecast | Library at 60 minutes returned 3146.75 W and the same origin and target as the prior audit | PASS |
| Dashboard server | The full working app and exact raw-free candidate both started on localhost and returned ok. Chrome verified that the exact candidate renders and reports missing model artifacts | PASS |
| Hosted CI | Workflow source reviewed and runtime commands exercised locally; no hosted run was requested or triggered | NOT EXECUTED |

The exact 150-file candidate was assembled from tracked paths and the 120-entry staging allowlist. The copy was verified byte for byte before execution and contained no ignored datasets, model binaries or virtual environments. The CI workflow runs Python 3.12, requirements installation, pip check, Ruff, fixture training, and 55 selected tests. Two full-data tests are deselected by name. The separate installed-environment audit remains BLOCKED on Pillow. See the [static analysis report](static_analysis.md) and [browser record](final_browser_acceptance.md).

The [ledger](../../EXECUTION_LEDGER.md) records the earlier full-data operations. Use a separate checkout for regeneration so fixed, supplemental and combined publication evidence remains intact.

The publication-safe revision passed 58 full local tests and 56 raw-free fixture tests with 2 deselected. The public aggregate manifest was checked with both case-level CSVs absent, and tampering is rejected. Historical execution results above remain preserved as dated evidence.
