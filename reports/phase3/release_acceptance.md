# Phase 3 release acceptance

Readiness: **further scientific validation required**. The results are retrospective research, not operational deployment. Browser acceptance and hosted CI were not executed.

| Gate | Status | Evidence or limitation |
|---|---|---|
| Existing provenance, six admitted meters, Lecture Hall exclusion | PASS | Publisher/ZIP evidence and existing admission preserved; source files untouched |
| Independent Phase 2 audit; no confirmed unresolved leakage | PASS | `implementation_audit.md`; common-case coverage and retrospective oracle baseline caveat documented |
| Multiple historical periods, split boundaries, sampling and coverage | PASS | Three test periods per meter/horizon in combined report, 60-minute UTC origin sampling; fixed plan was partial and replacements selected by availability only |
| Independent pristine final holdout | BLOCKED | Phase 2 results already influenced development; all present results exploratory |
| Equivalent-case baseline and validation-only model selection | PASS | `combined_model_comparison.csv`; fixed candidate order and 1% validation tie rule |
| Forecast stability, negative outcomes and ablations | PASS | `combined_backtest_summary.csv`, `combined_fold_metrics.csv`, `ablation_summary.csv`; no statistical significance claim |
| Point versus window events | PARTIAL | Distinct targets documented; missing-window fixture logic exists, window event not benchmarked |
| Peak classifier, prevalence, undefined metrics | PASS | Logistic/histogram candidates at 60/360 minutes; nine classifier folds lack sufficient events; probabilities uncalibrated; no operational claim |
| Independent interval calibration, coverage and width | PASS | Four predeclared methods; `combined_uncertainty_comparison.json`, `uncertainty_summary.csv`; individual-fold undercoverage disclosed |
| Time-series coverage guarantee | NOT APPLICABLE | Dependence invalidates a distribution-free guarantee; empirical results only |
| Observed energy integration | BLOCKED | Publisher descriptor does not sufficiently establish averaging/instantaneous aggregation semantics |
| Existing and new regression tests | PASS | 44 passed, 0 failed, 0 skipped in isolated Python 3.12 environment |
| Dashboard, forecast parity, missing and stale reports | PASS | AppTest, shared Phase 2 predictor, report guards; localhost health checked separately |
| Full proposed dashboard navigation and Phase 3 model serving | PARTIAL | Expandable research sections implemented; backtest candidates are not served as production models |
| Fresh setup and fixture CI configuration | PASS | Existing fresh environment and pip check passed; CI workflow present and no raw-dependent browser test selected |
| Vulnerability scanning | BLOCKED | pip-audit/ruff unavailable; `pip check`, compileall and `git diff --check` executed; compatibility check is not a CVE scan |
| Desktop/tablet/mobile browser acceptance | BLOCKED | Browser access host unavailable; AppTest and server health are not browser acceptance |
| Hosted CI | NOT APPLICABLE | Not triggered; user did not authorize hosted workflow execution |
| Git and artifact safety | PARTIAL | No push, deploy or source mutation; artifacts are trusted local joblib only, which can execute code before metadata validation |

Primary run: 75/90 fixed combinations completed; status remains partial for 15 documented missing-data/calibration combinations. Supplemental availability-only selection completed 15 replacements, resulting in 90 combined fold/horizon results. The combined report does not erase fixed-plan exclusions. The first Phase 3 outputs are preserved in the ignored local `initial_v1` directory. Source and configuration fingerprints guard resume, and incomplete/stale report sets are rejected by the dashboard.
