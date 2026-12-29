# Reproducibility report

Status: PASS for the local isolated Python 3.12 environment with the existing authenticated raw files and trusted local artifacts; PARTIAL for a raw-data-free fresh checkout.

- Created a fresh temporary venv and installed the final pinned requirements. Sandboxed DNS initially failed; the authorized network-enabled isolated install succeeded. `pip check`: no broken requirements. Fresh full regression run: 57 passed, 0 failed, 0 skipped in 18.11 s. A separate local environment run returned 57 passed in 19.14 s; compileall and `git diff --check` passed.
- Existing archive verification and Phase 2/3 execution are documented in the project ledger and provenance reports. The fresh checkout does not contain raw meter files or generated model artifacts: obtain the publisher archive separately, verify it and reconstruct local artifacts as documented in README.
- The Phase 4 generator ran sequentially with BLAS/OpenMP threads limited to one, taking 11.30 s and peak process RSS 268,600 KiB. All 30 artifacts were validated and `research_v1` activated; rollback to `phase2` and reactivation succeeded. The manifest records the actual source hashes, parameters, boundaries, dependency versions and resource snapshots.
- Fresh pinned installation uses dependency resolution for transitive packages; the top-level pinned versions are in requirements.txt, not a fully locked transitive dependency set. Hosted CI has not run.
