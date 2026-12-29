# Static analysis

**PASS** for the CI rules. **PARTIAL** for the broader lint review due to six retained unused imports in fingerprinted training source.

Ruff 0.17.8 ran in an isolated Python 3.12 environment. The CI command is:

```bash
python -m ruff check --select E9,F63,F7,F82,B018,B021,B025,B029,B032,B033,B035,S108,S307,S602,S604,S605,S606,S607,T100 src/forecasting src/dashboard tests
```

It checks syntax, undefined names, selected logic errors, unsafe temporary paths and subprocess or debugger patterns. The same syntax and name checks passed separately on `download.py fix_data.py fix_test.py fix_timestamps.py validate.py src/data src/models`.

The broader command used `E9,F,B018,B021,B025,B029,B032,B033,B035,S108,S307,S602,S603,S604,S605,S606,S607,T100` against active code and tests. It initially reported 15 unused imports and one subprocess warning. Nine unused imports were removed from the dashboard and non-fingerprinted helpers. The remaining six are in `phase3_backtest.py` (os), `research_generation.py` (platform and RAW), and `temporal_train.py` (Path, datetime and timezone). Changing those files would invalidate the recorded serving and benchmark code fingerprints. The `S603` warning comes from the parity test running the current Python interpreter with a constant module and constant arguments, without a shell. The broader command remains nonzero and the findings were reviewed without inline suppressions.

Manual review covered failure handling, filesystem operations and joblib loading boundaries. Artifact loading assumes a trusted local producer and uses allowlists, compatibility checks and content hashes. The test suite exercises corrupt and incompatible files, symlink rejection, unsupported request parameters and rollback. Source review identified no direct Pillow ImageMath use or image upload, camera or remote-image path. Transitive behavior remains unverified.

The GitHub Actions workflow installs Python 3.12 and the pinned project requirements, checks dependency consistency and runs pinned Ruff and raw-data-free tests. It has read-only repository permissions, a bounded timeout and no deployment step. Actionlint 1.7.7 passed on the exact workflow using `go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.7 .github/workflows/tests.yml`. Hosted execution is NOT EXECUTED.
