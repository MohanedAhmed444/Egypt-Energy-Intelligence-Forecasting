# EEHC · Egypt Energy Intelligence & Forecasting

**Live app:** https://eehc-egypt-energy-intelligence.streamlit.app/

End-to-end executive energy analytics, national power grid intelligence, and live **XGBoost Global Panel** demand forecasting web application for the **Egyptian Electricity Holding Company (EEHC)** — DEPI Graduation Project (`Group AST5_DAT1_S2`).

## Key Modules
1. **Executive Home** — Live Command Center with real-time Cairo (`EET`) National Grid Pulse, 4-card Bento Grid navigation, 6 executive benchmarks, and direct Power BI & Tableau Public launchers.
2. **Governorate Explorer** — Real 27-governorate glowing SVG administrative map (`geoBoundaries ADM1`) with custom hexagonal lightning-bolt (`⚡`) markers, instant directory search, and complete 6-FY (`FY 2022/23 – FY 2027/28`, 1.42M hourly rows) Actual + AI Forecast dossiers across `Hourly`, `Daily`, `Weekly`, and `Yearly & Totals` granularities with CSV export.
3. **Egypt Live Energy Map** — Interactive 500 kV / 220 kV transmission corridor flow simulator and governorate supply inspector.
4. **Live Power Plants & Energy Mix Map** — Dark-neon Egypt power station map (`56 Power Stations`) with 5 custom glowing SVG energy-source icons (`Gas/Thermal`, `Wind`, `Solar`, `Hydro`, `Oil/Mazut`), bidirectional map click-to-select, and Single-Plant Telemetry Dossiers.
5. **BI Dashboard (Power BI & Tableau)** — Zero-duplication Executive BI Launchpad embedding our live **Tableau Public** (10 pages) and **Power BI Publish-to-Web** (`EEHC STAR1`) reports plus Galaxy Schema summary.
6. **ML Forecasting Studio (XGBoost)** — Live on-demand hourly demand forecaster (`PanelDetrendedForecaster + XGBoost`, `2.60%` validation MAPE, `R² = 0.99922`) with 95% Split-Conformal Prediction Intervals and What-If scenario stress testing.

## Running Locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Cloud Deployment (Streamlit Community Cloud)
- **Main file path:** `app.py` (or `streamlit_app.py`)
- **Self-contained inference:** Automatically runs the trained XGBoost model and Parquet data engine in-process (`XGBoost Engine · Cloud Ready`) when no external FastAPI `API_URL` secret is configured.

## Project material in this repository
- `docs/` — the full project deck (PPTX and PDF) and the 108-page documentation PDF.
- `notebooks/` — the cleaning, exploratory and XGBoost forecasting notebooks.
- `model/` — the Power BI model (`model.bim`), the modelling guide workbook and the Tableau workbook.
- `data/` — the four dimension tables, the forecast-accuracy and model-comparison tables, and the real-data sources workbook.
- The two oversized fact files are **not** in the repository because they exceed GitHub's 100 MB file limit: `Fact_Energy.csv` (249 MB) and `eehc_hourly_predictions_by_gov_2025_2028.csv` (100 MB). Both live in the project's shared Drive folder.
