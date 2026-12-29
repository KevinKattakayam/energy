## Review status

**Draft for review. SECURITY BLOCKED.** Pillow 13.0.0 is affected by [CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9). Upstream lists 13.1.0 as patched, but the official package endpoint returned 404. The pin remains at 13.0.0 and the latest audit still finds the advisory. Keep the application local while this gate is open.

## What this adds

A reproducible historical energy forecasting workflow for publisher-verified I-BLEND data. Six admitted meters and five elapsed-time horizons share a forecast service through the CLI and dashboard, backed by 30 locally regenerated, versioned serving artifacts. Training, calibration, model activation, rollback, data quality, historical backtesting, peak-event analysis and raw-data-free CI are documented. Lecture Hall is excluded from clock-time forecasts because its readings remain measurement-uncertain.

## Evidence and limits

The retained Phase 3 benchmark reports 90 exploratory combinations and 25,216 sampled evaluations, with lower aggregate MAE than persistence in 26 of 30 pairs and four ties. Five individual combinations underperformed persistence. There is no pristine independent final holdout and the serving artifacts were trained separately. Interval coverage is empirical. Peak-event probabilities are experimental and uncalibrated. The scope is historical research. Case-level peak-event prediction CSVs are excluded at the owner’s request. The dashboard uses independently fingerprinted aggregate probability bins. Raw data and model binaries are local and excluded from the commit. The publisher’s CC0 designation applies to the dataset.

- Full regression: 58 passed, including shared CLI/dashboard parity. All 30 serving artifacts passed deep validation and service inference.
- Exact raw-data-free candidate: 56 passed and 2 deselected. Ruff, pip check, dataset fingerprints, committed CSV integrity and the Phase 3 report guard passed. Gitleaks reported no findings.
- Real Chrome acceptance covered 1440, 768 and 390 px, representative forecasts and controlled failure states. Eight genuine screenshots are included. Browser checks are limited to this Chrome build and the listed workflows.

See the [acceptance matrix](https://github.com/KevinKattakayam/energy/blob/release/historical-forecasting/reports/release/final_publication_acceptance.md), [browser record](https://github.com/KevinKattakayam/energy/blob/release/historical-forecasting/reports/release/final_browser_acceptance.md), [reproducibility record](https://github.com/KevinKattakayam/energy/blob/release/historical-forecasting/reports/release/final_reproducibility_report.md), and [owner decisions](https://github.com/KevinKattakayam/energy/blob/release/historical-forecasting/reports/release/owner_review.md). The fixture workflow has been reproduced locally. Hosted results are pending authorization and execution.
