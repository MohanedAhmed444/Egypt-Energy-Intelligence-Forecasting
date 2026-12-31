# EEHC · Egypt Energy Intelligence & Forecasting

**Live app:** https://eehc-egypt-energy-intelligence.streamlit.app/

End-to-end executive energy analytics, national power grid intelligence, and live **XGBoost Global Panel** demand forecasting web application for the **Egyptian Electricity Holding Company (EEHC)** — DEPI Graduation Project (`Group AST5_DAT1_S2`).

## Key Modules
1. **Executive Home** — Live Command Center with real-time Cairo (`EET`) National Grid Pulse, 4-card Bento Grid navigation, 6 executive benchmarks, and direct Power BI & Tableau Public launchers.
2. **Governorate Explorer** — Real 27-governorate glowing SVG administrative map (`geoBoundaries ADM1`) with custom hexagonal lightning-bolt (`⚡`) markers, instant directory search, and complete 6-FY (`FY 2022/23 – FY 2027/28`, 1.42M hourly rows) Actual + AI Forecast dossiers across `Hourly`, `Daily`, `Weekly`, and `Yearly & Totals` granularities with CSV export.
3. **Egypt Live Energy Map** — Interactive 500 kV / 220 kV transmission corridor flow simulator and governorate supply inspector.
4. **Live Power Plants & Energy Mix Map** — Dark-neon Egypt power station map (`56 Power Stations`) with 5 custom glowing SVG energy-source icons (`Gas/Thermal`, `Wind`, `Solar`, `Hydro`, `Oil/Mazut`), bidirectional map click-to-select, and Single-Plant Telemetry Dossiers.
5. **BI Dashboard (Power BI & Tableau)** — Zero-duplication Executive BI Launchpad embedding our live **Tableau Public** (10 pages) and **Power BI Publish-to-Web** (`EEHC STAR1`) reports plus Galaxy Schema summary.
6. **ML Forecasting Studio (XGBoost)** — Live on-demand hourly demand forecaster (`PanelDetrendedForecaster + XGBoost`, `2.60%` validation MAPE, `R² = 0.99922`) with 95% Split-Conformal Prediction Intervals and What-If scenario stress testing. Model selection and validation evidence: `data/Fact_Model_Comparison.csv` compares XGBoost, Random Forest, LightGBM and Seasonal Naive on the FY 2024/25 validation period, and `data/Fact_Forecast_Accuracy.csv` reports accuracy per governorate.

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
- `data/` — the four dimension tables, the forecast-accuracy and model-comparison tables, the real-data sources workbook, and the two fact files in compressed form: `eehc_hourly_predictions_by_gov_2025_2028.csv.gz` and `EEHC_Fact_Energy.csv.gz` split into three parts (`EEHC_Fact_Energy.csv.gz.part00`–`part02`) because of GitHub's web upload size limit.
- To rebuild the full fact file: `cat data/EEHC_Fact_Energy.csv.gz.part* > EEHC_Fact_Energy.csv.gz`, then read it directly with pandas: `pd.read_csv("EEHC_Fact_Energy.csv.gz")`. No rows are removed; decompression restores the complete data.
- Data source: official EEHC monthly reports, disaggregated by the team to hourly and governorate level. The full methodology is documented in `docs/`.


## Team
- **Mustafa Shaban** — Team Leader: Project Planning, Power BI, Data Modeling, DAX, SQL
- **Mohamed Mahmoud** — Data Modeling & Dashboards: Python, Galaxy Schema, Power BI & Tableau
- **Mohamed Ahmed** — Dashboards, Data & Web Platform: Power BI, Tableau, Data Cleaning & Integration, SQL, DAX, Website Planning, Design & Development
- **Beshoy Naseem** — Modeling: Excel & Data Modeling
- **Mera Mamdouh** — Data Modeling & Base Data Cleaning
- **Omnia Ashraf** — Data Cleaning: Python
