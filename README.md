# Campus Energy Demand Forecasting and Analytics

A local CPU-only research application for I-BLEND campus meter data. It supports two **separate** tasks: provisional next-observation forecasts from the committed processed sequences, and clock-time point forecasts from six locally verified raw meter files. It does not connect to live sensors, control equipment, guarantee savings, or provide a 24-hour trajectory. A 24-hour horizon is one point 24 hours ahead.

The project asks how well historical campus demand forecasts compare with simple baselines across several elapsed-time horizons. The results apply to the evaluated meter series and periods. This workspace supports historical replay, point forecasts beyond the last recorded observation, benchmark comparison, and hypothetical energy scenarios.

| Research scope | Measured result |
|---|---|
| Serving | Six admitted meters × five horizons, with 30 artifacts in `research_v1` |
| Exploratory evaluation | 90 combinations (75 fixed, 15 supplemental) and 25,216 sampled cases |
| Against persistence | Lower aggregate MAE in 26 of 30 meter/horizon pairs, four ties, and five individual-fold underperformances |
| Nominal 90% intervals | 90.8% pooled empirical coverage and 75.9%–98.1% individual-fold coverage |

The benchmark and the serving generation are separate. Backtest scores measure historical evaluation models. Interval coverage measures how often observations fell inside their intervals.

## Architecture

```mermaid
flowchart LR
    Raw[Publisher-matched I-BLEND archive] --> Audit[Verify hashes and admit meters]
    Audit --> Grid[UTC minute grid and causal features]
    Grid --> Backtest[Historical backtests]
    Grid --> Train[Separate serving training and calibration]
    Backtest --> Reports[Versioned evaluation reports]
    Train --> Models[Trusted local artifacts and active pointer]
    Models --> Service[Shared forecast service]
    Grid --> Service
    Service --> CLI[CLI]
    Service --> Dashboard[Streamlit dashboard]
    Reports --> Dashboard
```

![Campus overview in the running dashboard](docs/screenshots/overview-desktop.png)

![Library one-hour historical research forecast](docs/screenshots/forecast-desktop.png)

See the [screenshot gallery](docs/screenshots) and the [browser acceptance record](reports/release/final_browser_acceptance.md) for the tested workflows.

## Source and admission

The source is Rashid, Singh and Singh's IIIT Delhi [I-BLEND collection](https://doi.org/10.6084/m9.figshare.c.3893581.v1); see the [data descriptor](https://www.nature.com/articles/sdata201915). Official [energy-file metadata](https://api.figshare.com/v2/articles/6007637) specifies a 589,226,996-byte archive and MD5 `754d5c8549fd4907a7566b3b82c849ca`; the local ZIP matches both. The SHA-256 of each extracted meter file matches its member in that ZIP. Publisher metadata specifies CC0 for the dataset; source-code licensing is separate and not established here. MD5 is an ordinary integrity check, not a collision-resistant signature. Captured official metadata, local SHA-256s and evidence are in `reports/provenance/`.

The paper documents Unix-second timestamps, watts, Asia/Kolkata for display, and nominal one-minute aligned data. Six building meters are admitted as `VERIFIED_TIME_SERIES`; Lecture Hall is `MEASUREMENT_UNCERTAIN` and excluded from clock-time forecasts. This status authenticates the source chain to the stated degree and validates structural checks; it does **not** certify individual sensor readings. The hostel meters are mains only, excluding UPS. Missing readings and gaps remain missing.

All seven committed processed power columns match the final 10,000 observations of their corresponding local raw files to 1e-8 W. Their timestamps were replaced by `fix_timestamps.py` and are fabricated, so the existing sequence mode never uses them. The Lecture Hall processed tail and its raw counterpart are all zero; the entire raw file has 1,854,129 zero and 415,180 nonzero readings. Whether any individual zero represents consumption or an invalid measurement is unknown. See `reports/provenance/lecture_hall_investigation.md`.

The old `src/data/load_data.py`, `src/models/train_with_vertex_ai.py`, `fix_data.py`, `fix_timestamps.py`, `download.py`, `validate.py`, legacy `models/` reports and `*_vertex_ai.csv` are historical, **not a trusted forecasting workflow**. The old trainer uses target-derived inputs; repair scripts mutate CSVs; the downloader duplicates a file ID. The correct official occupancy file ID is 10797971, whereas 10797956 identifies the calendar. These files are retained as deprecated historical material. The legacy insights contain unverified savings estimates and recommendations. Use the active commands below.

## Clock-time contract

`src.forecasting.temporal_train` reads the last 100,000 raw observations per admitted building in bounded chunks and constructs an explicit UTC one-minute grid; absent observations are NaN. Direct models forecast the exact observed value at **1, 30, 60, 360 or 1440 minutes** after the origin. An absent exact target is dropped, never filled. No row shift is treated as a duration until the explicit regular grid has been built. Features include historical power, exact-time lags, an entirely observed 60-minute rolling window, causal daily and weekly seasonal references, and known target-calendar information. No future weather, occupancy, target or electrical measurements enter features. Training and prediction use the same builder.

For the Phase 2 historical benchmark, the grid is partitioned chronologically 60% train, 15% validation, 10% calibration, 15% test, with origin/target boundary crossing purged. Validation MAE selects among persistence, training-target median, daily and weekly seasonal naive, Ridge, and bounded histogram gradient boosting. Candidate comparisons use identical eligible cases; preprocessing and the 95th-percentile peak threshold use training data only. A frozen model is evaluated at rolling origins: earlier test readings may be used as context for later test origins. It is not a single-origin trajectory. The calibration partition provides absolute-residual 80% and 90% intervals, whose held-out coverage is measured. Temporal dependence means these are **empirically calibrated intervals, not coverage guarantees**. Peak classifications and interval overlap are not probabilities or fault labels.

`reports/temporal_benchmark.json`, `reports/forecast_uncertainty.json` and `reports/peak_demand_evaluation.json` record per-horizon metrics, counts, coverage, boundaries, errors and limitations. Compressed held-out predictions and model binaries are locally generated and Git-ignored; run training to recreate them. The older `reports/benchmark.json` contains a different observation-step task and must not be compared as if it were a clock-time benchmark.

### Measured one-hour held-out results

| Meter | Test cases | Selected | MAE W | RMSE W | Persistence MAE W | Daily naive MAE W | Weekly naive MAE W | 90% interval coverage |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Boys hostel | 14,964 | persistence | 2,741.13 | 3,942.76 | 2,741.13 | 3,903.26 | 5,055.52 | 84.5% |
| Girls hostel | 14,966 | ridge | 1,245.75 | 1,546.90 | 1,289.99 | 1,443.95 | 1,708.45 | 89.0% |
| Academic | 14,797 | hist gradient boosting | 2,301.19 | 3,070.65 | 2,284.60 | 3,129.54 | 3,505.50 | 89.6% |
| Library | 14,804 | ridge | 557.57 | 863.81 | 594.78 | 1,161.58 | 1,022.68 | 87.9% |
| Dining hall | 15,421 | ridge | 3,807.59 | 4,533.30 | 4,125.90 | 3,824.49 | 4,115.44 | 90.5% |
| Facilities | 14,791 | persistence | 572.80 | 869.37 | 572.80 | 758.72 | 1,225.15 | 92.4% |

The selected Academic model has worse test MAE than persistence, despite winning validation; this is reported rather than retuned. Metrics for all five horizons are in the benchmark report. These are historical research results, not deployment guarantees.

## Research-serving generation (Phase 4)

The local `research_v1` generation contains 30 artifacts: six admitted meters at five exact elapsed-time horizons. For each meter it uses the last 100,000 source observations and hourly sampled origins, with chronological 70% training, 15% validation and 15% independent calibration. Persistence and seasonal baselines compete with Ridge, residual Ridge and histogram gradient boosting. A fixed simplicity order chooses the first candidate within 1% of minimum validation MAE. There is no new independent test score for this generation: previously examined Phase 2 and 3 results are contextual evidence, not performance measurements for these artifacts.

The generation manifest records feature order, input and relevant source fingerprints, selection and calibration boundaries, validation results, dependency versions and model checksums. Registration, publication and pointer changes are separate operations; incomplete or incompatible generations cannot be activated. `python -m src.forecasting.research_generation rollback` returns to the previously active compatible generation. Existing generations are never overwritten. Checksums detect accidental changes; they do not authenticate the producer. Joblib can execute code during loading: use only artifacts generated locally from trusted code and data, never uploaded or externally supplied binaries.

The typed forecast service is shared by the CLI and dashboard. It checks admission, exact horizon, origin, code, artifact and source compatibility, and reports historical status, baseline, empirical intervals and input reliability. Invalid inputs return structured errors; there is no silent model fallback. Reproduction requires the raw files and prior Phase 2 artifacts; `register-phase2` and `train` refuse to overwrite an existing generation.

## Provisional sequence mode

The separate sequence workflow predicts the next row using six finite historical observations. It uses a 70/15/15 chronological split and validation MAE selection among persistence, median, Ridge and histogram gradient boosting. The processed timestamp, calendar, occupancy and weather columns are excluded. Lecture Hall's all-zero test error is degenerate and does not demonstrate useful skill. Earlier sequence metrics and per-case predictions remain in `reports/benchmark.json` and `reports/predictions/`.

## Repository structure

| Location | Purpose |
|---|---|
| [src/forecasting](src/forecasting) | Ingestion, features, evaluation, serving artifacts, and CLI |
| [src/dashboard/app.py](src/dashboard/app.py) | Local Streamlit dashboard |
| [tests](tests) and [CI workflow](.github/workflows/tests.yml) | Regression tests and raw-data-free CI |
| [reports/provenance](reports/provenance) | Publisher metadata, hashes, and the Lecture Hall investigation |
| [reports/phase3](reports/phase3) | Historical fold results, comparisons, interval and peak evidence |
| [reports/release](reports/release) | Release checks, limitations, and publication inventory |
| [requirements.txt](requirements.txt) | Tested top-level pins for Python 3.12 |

## Quick start and reproduction

For a checkout without raw data, create the environment and run the same fixture commands used by CI:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m src.forecasting.train
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m pytest -q -k 'not test_dashboard_clock_time_forecast_and_measurement_uncertain_block and not test_dashboard_cli_parity_with_local_raw'
```

For the clock-time workflow, follow the acquisition and generation steps below.

Python 3.12 is tested. A fresh isolated environment was created and the pinned top-level dependencies installed successfully with network access; `pytest` discovery is restricted to `tests/` to avoid running the destructive legacy `fix_test.py` script. Raw data and generated model artifacts are Git-ignored and may not exist in a fresh checkout. Download the Energy Dataset ZIP via the publisher’s [energy article](https://figshare.com/articles/dataset/Energy_Dataset/6007637), save it as `data/raw/energy_dataset.zip`, and extract its seven meter CSVs under `data/raw/energy_dataset/energy_dataset/`; do not rely on the legacy downloader. The repository does not distribute the raw archive. Keep `.joblib` artifacts trusted and local; never load uploaded or arbitrary model files.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# Audit and verify already downloaded local files
python -m src.forecasting.source_manifest
python -m src.forecasting.raw_audit
# Optional non-overwriting sample reconstruction; remove --limit for a full, large file
python -m src.forecasting.reconstruct --building library --limit 10

# Train independent provisional-sequence and admitted raw clock-time models
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m src.forecasting.train
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m src.forecasting.temporal_train
python -m src.forecasting.predict --building library
# Register the existing Phase 2 generation once, then train and activate Phase 4
python -m src.forecasting.research_generation register-phase2
python -m src.forecasting.research_generation activate --generation phase2
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m src.forecasting.research_generation train
python -m src.forecasting.research_generation activate --generation research_v1
python -m src.forecasting.forecast_service --building library --horizon-minutes 60
# To return to the previous compatible generation when needed:
# python -m src.forecasting.research_generation rollback
python -m pytest -q
python -m streamlit run src/dashboard/app.py --server.address 127.0.0.1
```

The [reproducibility report](reports/release/final_reproducibility_report.md) distinguishes fresh checks from retained execution evidence. The training commands write local artifacts and reports. To preserve the published benchmark evidence, run regeneration in a separate checkout. The reconstruction command refuses to overwrite an existing output. Local-only reconstructions preserve original row identifiers, columns and timestamps and do not sort, fill or resample. The active `research_v1` Library one-hour example at origin 2017-12-31 18:29 UTC predicts 3146.75 W at 19:29 UTC (empirical 90% interval 1684.94–4608.57 W); this is a historical dataset boundary, not a live reading. Outputs require the verified local raw files and trusted locally generated artifacts.

The dashboard shows provenance, both forecast modes, held-out charts and a user-defined hypothetical kWh scenario. It does not calculate observed energy totals because the source's precise interval-average versus instantaneous power semantics have not been established sufficiently for the integration used here. It does not automatically operate equipment. Local Streamlit AppTest and desktop, tablet and mobile browser interactions were exercised; see the release browser report for coverage and omissions. See `EXECUTION_LEDGER.md` for execution history and limitations.

## Multi-period research backtest (Phase 3)

```mermaid
flowchart LR
    A[Publisher-matched raw meter] --> B[Read-only bounded ingestion]
    B --> C[UTC minute grid; gaps stay missing]
    C --> D[Causal history and local calendar features]
    D --> E[Train / validation / calibration / test]
    E --> F[Validation-only selection]
    F --> G[Independent interval calibration]
    G --> H[Rolling-origin historical evaluation]
    H --> I[Fold metrics, peak and reliability reports]
    J[Processed sequence] --> K[Separate experimental next-observation workflow]
```

The earlier Phase 2 test period has already been inspected and is not an untouched confirmation set. Phase 3 uses three **exploratory**, non-overlapping two-week test periods per meter and horizon. The initial fixed test starts were 1 February 2015, 1 July 2016 and 1 November 2017 UTC. Each fold has 70 days of training, 14 validation, seven calibration, 14 test and seven days of feature warmup. Origins are sampled every 60 minutes at `:00` UTC (`:30` Asia/Kolkata); 1-, 30-, 60-, 360- and 1440-minute targets still use exact timestamps. This sampling may miss within-hour behavior and the results should not be interpreted as minute-origin evaluations.

The fixed plan completed 75 of 90 meter/fold/horizon combinations; 15 lacked data or calibration. Across the fixed and supplemental results there are 90 evaluated combinations and 25,216 sampled test cases. After those exclusions were known, three supplemental meter/year periods were selected by a documented, **availability-only** monthly screen, before computing their scores. These supplied 15 further combinations. The fixed plan remains marked partial; the combined 90 results cover three periods per meter and horizon, but none is a pristine final holdout. Missingness remains substantial: the lowest test coverage across these combinations is 23.4%. All candidates within each combination use the same eligible cases. See `reports/phase3/evaluation_scope.json`, `backtest_manifest.json`, `supplemental/coverage_plan.json` and `combined_fold_metrics.csv` for dates, exclusions, counts and the separate plans.

Candidate baselines include persistence, training median, 60-minute historical mean, daily/weekly naive, a fixed daily/weekly blend and training-only time-of-week median. Ridge variants, a daily-baseline residual Ridge and bounded histogram gradient boosting are also evaluated. The first model within 1% of the minimum validation MAE in a fixed simplicity order is selected; calibration and test are later and separate. All Phase 3 candidate and ablation results are exploratory research evidence. The CLI and dashboard serve the separately trained Phase 4 research generation; Phase 3 test scores are not scores for those serving artifacts.

### One-hour multi-period results

These are sample-weighted errors across each meter's three exploratory periods, not the Phase 2 minute-origin scores. All values are watts.

| Meter | Cases | Selected-model MAE | Persistence MAE | Daily MAE | Weekly MAE | Skill vs persistence |
|---|---:|---:|---:|---:|---:|---:|
| Boys hostel | 760 | 3,602.81 | 3,745.85 | 4,537.84 | 5,291.08 | 3.82% |
| Girls hostel | 939 | 1,014.45 | 1,143.52 | 1,229.48 | 1,422.14 | 11.29% |
| Academic | 991 | 2,829.33 | 3,552.79 | 6,005.95 | 4,623.76 | 20.36% |
| Library | 698 | 1,396.97 | 1,671.93 | 3,123.33 | 2,591.91 | 16.45% |
| Dining hall | 835 | 3,490.14 | 4,335.30 | 4,367.40 | 4,882.85 | 19.49% |
| Facilities | 915 | 989.63 | 1,069.78 | 1,621.09 | 1,689.99 | 7.49% |

Across the 30 meter/horizon combinations, selected-model sample-weighted MAE was below persistence in 26 and tied in four. Across the 90 individual fold/horizon combinations, it improved in 61, tied in 24 and underperformed in five. These are descriptive, dependent time-series comparisons, not significance claims. `combined_backtest_summary.csv` records per-combination selected models and ranges; `combined_fold_metrics.csv` retains the individual negative results. `combined_model_comparison.csv` and `ablation_summary.csv` contain the candidate and feature comparisons on identical test cases.

Absolute, asymmetric, recent-window and load-regime residual intervals were predeclared and constructed from calibration only. Conditional groups with fewer than 40 residuals fall back to global intervals. Their coverage, width and interval score by meter/horizon/fold and load regime are in `combined_uncertainty_comparison.json` and `uncertainty_summary.csv`; undercoverage in individual periods remains material. The global nominal 90% interval achieved 90.8% pooled empirical coverage, while individual-fold coverage ranged from 75.9% to 98.1%. These are empirical intervals with no distribution-free time-series guarantee.

Dedicated logistic and histogram-gradient peak classifiers were evaluated for **point exceedance at exactly t+h**, for 60 and 360 minutes. Training-only 95th-percentile thresholds, validation-only classifier/decision-threshold selection, event prevalence, PR-AUC, Brier and undefined metrics are reported in `combined_peak_event_benchmark.json`. A future-window event is a different target; its missing-window logic has fixture tests but was not benchmarked. Classifier probabilities are uncalibrated, and the results do not establish operationally reliable warnings.

To reproduce with the verified local raw archive and extracted meters, use a separate checkout. For a new run, omit `--resume` in both commands. Continue to the supplemental run after the documented fixed-plan partial exit:

```bash
# On an existing report tree --resume validates input, code and configuration hashes.
# The fixed run exits nonzero because 15 prespecified combinations have insufficient data.
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m src.forecasting.phase3_backtest --resume
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m src.forecasting.phase3_supplemental --resume
python -m src.forecasting.phase3_summary
python -m src.forecasting.phase3_analysis
python -m pytest -q
```

Checkpoints are local, Git-ignored and atomically written; a changed input, relevant code or configuration rejects resume. The fixed backtest can recompute missing checkpoints; the supplemental `--resume` requires valid existing plan and run metadata and rejects missing or mismatched metadata. The dashboard presents the backtest and model-comparison tables and peak evidence in expandable sections, alongside the active research-generation forecast and separately labelled Phase 2 evaluation. It reports observable input freshness, recent missingness and calibration sample sufficiency without a fabricated confidence score.

The guarded supplemental `--resume` was exercised successfully on an isolated copy of the existing reports and all 15 checkpoints. Missing, corrupt or mismatched run metadata is rejected. Primary `--resume` retained its correct partial status for the missing fixed cases. The dashboard rejects report sets while upstream runs are incomplete or fingerprints disagree. Hosted CI has not been run.

## Release verification and limitations

The Phase 4 local generation was trained and activated for all 30 combinations, and the earlier Phase 2 generation was retained and rollback exercised. The final local regression suite passed all 58 tests. The fixture workflow runs 56 tests without raw data and deselects the two raw-data cases. See the [final acceptance record](reports/release/final_publication_acceptance.md). A dependency scan reported Pillow advisory CVE-2026-137940 affecting Pillow 13.0.0. Upstream identifies 13.1.0 as patched, but that version was not available from the package index at the final audit. The application does not accept image uploads; the dependency remains a security limitation and the application must not be publicly deployed pending resolution. No hosted CI run, live sensor integration, energy-saving validation, operational peak-warning validation or production deployment is claimed. Source-code licensing is not established; the dataset CC0 designation does not license this source code.


## Private case-level peak evidence

The release includes aggregate peak metrics and probability-bin summaries. Case-level peak-event CSVs are retained locally and excluded from publication. The original `analysis_manifest.json` preserves the original combined prediction hash. `public_analysis_manifest.json` separately fingerprints the aggregate reports used by the dashboard.

To regenerate case-level files, obtain and verify the raw dataset and run the Phase 3 fixed and supplemental backtests in a separate private checkout, without `--resume` if no valid local checkpoints exist. The fixed plan reports its documented partial exit; continue with `python -m src.forecasting.phase3_supplemental`, then run `python -m src.forecasting.phase3_summary` and `python -m src.forecasting.phase3_analysis`. Both backtests create private checkpoint records. The fixed runner writes `reports/phase3/peak_event_predictions.csv`; the analysis runner writes `reports/phase3/combined_peak_event_predictions.csv`. Treat these and the checkpoints as private. A rerun may produce a different hash if inputs, dependencies or code differ; compare the original manifest only when reproducing its recorded configuration.
