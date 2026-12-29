# Final browser acceptance

**PASS** for the browser workflows listed below. **PARTIAL** for exhaustive browser and accessibility coverage. The remote browser host was unavailable. Playwright 1.66.1 drove installed Chrome 159.0.8154.58 with Chromium sandboxing enabled against a localhost-only Streamlit server.

| Viewport | Workflows executed | Result |
|---|---|---|
| Desktop 1440 × 900 | All eight navigation links. Six admitted buildings and five horizons through representative forecasts. Library historical replay, invalid origin, forecast baselines, intervals and reliability, fold selection, interval and model tables, peak evidence, provenance, Lecture Hall rejection, and tariff calculation | PASS |
| Tablet 768 × 1024 | Initial render, actual sidebar expand and navigation through all eight sections, Library one-hour forecast, chart canvas rendering, keyboard focus | PASS |
| Mobile 390 × 844 | Initial render, actual sidebar expand and navigation through all eight sections, Boys Hostel one-hour forecast, chart canvas rendering, keyboard focus | PASS |

Document widths matched all three viewport widths. The main scrolling area also matched its client width. Browser page error events were empty during the successful runs. The tariff scenario used 4 kW for 2 hours at 0.50 currency units/kWh and displayed 8 kWh and 4.00 currency units. Desktop also exercised missing reports, missing generation and incompatible metadata in a disposable app copy. The missing-resource UI exposed no private filesystem path. The shared CLI service separately exercised all 30 meter–horizon pairs and rejects unsupported horizons that the UI cannot select.

The dashboard tab title now matches the page, an obsolete legacy integration teaser was removed, and error messages for unavailable historical inputs, reports and sequence artifacts use actionable text without dumping exception paths. The Streamlit chart and table layout was retained. Tests did not cover every control on every device or establish full accessibility and cross-browser compatibility.

## Captures

Real screenshots, reviewed visually and optimized losslessly, are in [docs/screenshots](../../docs/screenshots).

- [Campus overview](../../docs/screenshots/overview-desktop.png)
- [Forecast workspace](../../docs/screenshots/forecast-desktop.png)
- [Historical backtesting](../../docs/screenshots/backtesting-desktop.png)
- [Model performance](../../docs/screenshots/model-performance-desktop.png)
- [Peak demand](../../docs/screenshots/peak-demand-desktop.png)
- [Data quality](../../docs/screenshots/data-quality-desktop.png)
- [Energy scenarios](../../docs/screenshots/energy-scenarios-desktop.png)
- [Mobile forecast workspace](../../docs/screenshots/forecast-mobile.png)

- Publication-safe revision: the aggregate probability-bin table and chart were exercised in sandboxed Chrome. The peak screenshot was refreshed; original case-level files remain local.
