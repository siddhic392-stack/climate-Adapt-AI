# ClimateAdapt AI — React + Flask

An animated React application for exploring future annual temperature, rainfall and monsoon rainfall across Maharashtra. Flask provides the APIs, historical analysis, reports and SQLite history.

## Run the complete app (Ubuntu)

Extract into a new folder. Stop any older ClimateAdapt server with Ctrl+C before running this version.

```bash
cd ClimateAdapt-AI
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_local.py
```

Open **http://127.0.0.1:5000**. The compiled React frontend is included, so **Node.js and npm are not required to run the downloaded project**. Internet is only needed to install Python packages initially. The bundled data and generated outlooks work offline.

Python 3.10+ is required. If Ubuntu cannot create a virtual environment, install `python3-venv`. To use another port: `PORT=5001 python run_local.py`.

Windows PowerShell:

```powershell
cd ClimateAdapt-AI
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run_local.py
```

## What is included

- React landing page with animated sun, clouds and rain, a farmland illustration, hover effects and responsive navigation. Reduced-motion preferences are respected.
- **Future Outlook:** select any of 36 districts and a year from **2026 to 2030**.
- Estimates of annual mean temperature, annual rainfall and June–September monsoon rainfall.
- Historical error bands, selected model names, five-year chart/table, and comparison with the 2000–2019 reference.
- Farming context for general farming, jowar, bajra, soybean, cotton, rice and wheat. Crop context changes general planning guidance, not climate predictions. No crop-yield prediction is claimed.
- **Historical:** 2000–2025 trends, monthly rainfall, transparent risk components, custom annual scenarios and optional location annotations.
- **Data & models:** fixed-origin backtest results, Kaggle rainfall explorer, source links and coverage.
- **Saved:** browser-session-specific future outlooks and historical analyses, stored in SQLite.
- CSV downloads and print-ready reports; choose Print → Save as PDF in your browser.
- Complete Python/React source, built frontend, raw datasets, processed CSVs, trained model artifacts, reproducible training scripts and tests.

## Using future prediction

1. Click **Explore future climate** on the landing page.
2. Select a district and future year, for example Pune / 2028.
3. Choose crop context and rainfed/irrigated farming.
4. Click **Predict future climate**.
5. Read the estimates and error bands, then compare the five-year outlook or download a report.

The model origin is **2025**. A 2026 estimate covers the whole calendar year based on data through 2025; it does not incorporate live observations from 2026.

These are experimental annual statistical outlooks, not a specific-day weather forecast, official alert or emissions-scenario climate projection. The same rainfall estimate can appear in multiple future years when a historical-mean baseline wins validation. This means the best supported expectation is stable; it does not mean actual rainfall will be identical.

## Data coverage

The package includes **341,892 district/date records**: 36 districts × 9,497 dates from 2000-01-01 through 2025-12-31. District headquarters map to **31 distinct NASA POWER / MERRA-2 native cells**, so nearby districts can share the same series. The native meteorological grid is 0.5° latitude × 0.625° longitude. These are reanalysis data, not district-area averages or village station observations.

The original Kaggle `Rainfall in India` ZIP is at `data/raw/kaggle-rainfall-india.zip`. Derived extracts contain four Maharashtra-related meteorological regions and 35 available old-boundary district rainfall normals. The source typo `MATATHWADA` is normalized to `MARATHWADA` in the extract. Konkan & Goa includes Goa. Palghar has no normal in the old archive; none is fabricated.

Data sources, request URLs, hashes and licenses are documented in `docs/DATA_SOURCES.md` and `data/processed/provenance.json`.

## How future models are tested

Each horizon (1–5 years) has a direct Random Forest estimator. A preceding five-year mean and local trend are also compared. Models train on unique native cells to avoid repeating identical district series.

- Validation origin 2015: training and inputs stop at 2015; compare predictions for 2016–2020 and choose a method for each target/horizon.
- Test origin 2020: training and inputs stop at 2020; assess the selected methods against 2021–2025. Test-year observations do not enter inputs.
- Final origin 2025: refit on available labels through 2025 and generate 2026–2030 estimates.
- The dashboard reports actual MAE in °C or mm. The baseline can outperform an ML model.
- Error bands are ± the 80th percentile of absolute errors across 31 cells for the applicable backtest horizon. These are descriptive ranges, **not calibrated confidence/probability intervals**. There is only one test origin and the cells are spatially correlated.

See `docs/FORECAST_METHOD.md` for exact features and limitations. The original one-year model is retained as a legacy benchmark under `models/`; the React Future Outlook uses `models/forecast/`.

## Rebuild the React frontend (only when editing it)

In the `frontend` folder:

```bash
npm ci
npm run build
```

Restart Flask and reload the browser. Vite 6 is pinned for compatibility with Node 18/20/22; use a maintained Node release for development. `package-lock.json` preserves exact dependency versions.

For live frontend development, run Flask in one terminal, then:

```bash
cd frontend
npm ci
npm run dev
```

Open the Vite address shown in the terminal, normally http://127.0.0.1:5173. Its development proxy forwards API/report requests to Flask on port 5000. The ordinary `python run_local.py` route already serves the complete built React application on port 5000.

## Rebuild data / models and test

```bash
python scripts/fetch_data.py
python scripts/audit_data.py
python scripts/train_forecasts.py
python -m unittest discover -s tests -v
```

The downloader reuses cached native cells and stops on provider rate limits; rerun later if needed. Data refresh is unnecessary for the bundled project. Restart Flask after retraining because serving modules cache their JSON artifacts. `scripts/train_model.py` rebuilds the separate legacy one-year benchmark.

## Structure

```text
app.py                       Flask entry point, API, sessions and reports
climate.py                   Historical processing and risk rules
forecasts.py                 Future-outlook serving and farming context
run_local.py                 Local launcher
frontend/src/main.jsx        React pages and chart components
frontend/src/style.css       Responsive styles, animations and hover effects
frontend/dist/               Ready-to-run compiled React application
frontend/package-lock.json   Exact frontend dependency tree
scripts/train_forecasts.py   Direct 1–5 year training and backtesting
models/forecast/             Models, predictions, metrics and backtest CSV
scripts/fetch_data.py        Public dataset downloader with cache
scripts/audit_data.py        Data integrity checks
data/                        Raw sources, filtered CSVs and provenance
templates/                   Historical and future printable reports
tests/                       Backend, data, temporal-leakage and isolation tests
docs/                        Architecture, methodology and verification
instance/                    Runtime database/secret; created locally, not bundled
```

## Local operation

The server listens on 127.0.0.1 with debug disabled. For a local production-style process use `waitress-serve --listen=127.0.0.1:5000 --call app:create_app`. Public hosting is not performed. HTTPS, secure deployment configuration, authentication if needed, backups and operational rate limits must be addressed before public multi-user hosting.

History uses the browser's signed session cookie; clearing cookies starts a new history. Taluka/village annotations do not change the weather data resolution. Live alerts, live weather, village-level observations, precise crop advice and long-range CMIP6 projections are not implemented.

## मराठीत

नवीन ZIP वेगळ्या folder मध्ये extract करा. जुना Flask server चालू असेल तर Ctrl+C दाबून बंद करा. वरच्या Ubuntu commands चालवा. Browser मध्ये `http://127.0.0.1:5000` उघडा. **Future outlook** मध्ये district आणि **2026–2030** मधील year निवडून **Predict future climate** दाबा. React build आधीच जोडलेला आहे; फक्त project चालवण्यासाठी npm commands लागत नाहीत. हे वार्षिक अंदाज आहेत; विशिष्ट दिवसाचे हवामान किंवा अचूक भविष्याची हमी नाही.

Original code is MIT licensed. Third-party datasets have separate terms; see `LICENSE` and `docs/DATA_SOURCES.md`.
