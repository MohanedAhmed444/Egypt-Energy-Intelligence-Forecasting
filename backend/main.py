"""
FastAPI Backend for Egypt Energy Intelligence & Forecasting (EEHC).

Endpoints:
  GET  /api/health                  -> Health, model & data status
  GET  /api/overview                -> Executive KPIs & overview datasets
  GET  /api/dashboard/{section}     -> All 8 BI dashboard sections matching Power BI & Tableau
  GET  /api/grid-map                -> Dynamic Egypt power grid state (plants, 27 govs, flows)
  GET  /api/ml/overview             -> XGBoost architecture, benchmarks, 27-gov accuracy, importances
  GET  /api/ml/trajectory           -> 6-Year Historical + AI Forecast monthly trajectory (2022-2028)
  POST /api/ml/predict              -> Live on-demand XGBoost Global Panel hourly forecast + 95% PI
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Ensure eehc_web_app root is importable regardless of cwd
APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from backend.data_service import EEHCDataService, SEASON_MULTIPLIERS
from backend.gov_explorer_service import GovernorateExplorerService
from backend.ml_pipeline import ForecastEngine, GOVERNORATES
from backend.theme import GITHUB_URL, PALETTE, POWERBI_URL, SOURCE_COLORS, TABLEAU_URL

app = FastAPI(
    title="EEHC Egypt Energy Intelligence & Forecasting API",
    description=(
        "FastAPI analytics and live XGBoost Global Panel forecasting backend for the "
        "Egyptian Electricity Holding Company (EEHC) — DEPI Graduation Project."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lazy singletons initialized cleanly on startup / first call
_data_service: EEHCDataService | None = None
_ml_engine: ForecastEngine | None = None
_gov_service: GovernorateExplorerService | None = None


def get_data_service() -> EEHCDataService:
    global _data_service
    if _data_service is None:
        _data_service = EEHCDataService()
    return _data_service


def get_ml_engine() -> ForecastEngine:
    global _ml_engine
    if _ml_engine is None:
        _ml_engine = ForecastEngine()
    return _ml_engine


def get_gov_service() -> GovernorateExplorerService:
    global _gov_service
    if _gov_service is None:
        _gov_service = GovernorateExplorerService()
    return _gov_service


class PredictionRequest(BaseModel):
    governorate: str = Field(
        default="All Egypt",
        description="One of the 27 Egyptian governorates or 'All Egypt'",
    )
    start_date: str = Field(
        default="2026-07-01",
        description="Forecast start date (YYYY-MM-DD)",
    )
    horizon_hours: int = Field(
        default=168,
        ge=24,
        le=720,
        description="Number of future hours to forecast (24 to 720)",
    )
    growth_shock_pct: float = Field(
        default=0.0,
        ge=-20.0,
        le=30.0,
        description="Optional demand growth shock (%) applied to baseline forecast",
    )
    heatwave_uplift_pct: float = Field(
        default=0.0,
        ge=-15.0,
        le=35.0,
        description="Optional summer heatwave cooling surge (%) during 12:00–22:00",
    )


@app.on_event("startup")
def startup_warm():
    get_data_service()
    get_ml_engine()
    get_gov_service()


@app.get("/api/health", tags=["System"])
def health():
    ds = get_data_service()
    ml = get_ml_engine()
    return {
        "status": "ok",
        "service": "EEHC Energy Intelligence API",
        "model_loaded": True,
        "model_name": ml.meta["model_name"],
        "governorates": len(GOVERNORATES),
        "bi_tables_loaded": len(ds.tables),
        "power_plants_mapped": len(ds.plants_df),
        "links": {
            "powerbi": POWERBI_URL,
            "tableau": TABLEAU_URL,
            "github": GITHUB_URL,
        },
        "palette": PALETTE,
    }


@app.get("/api/overview", tags=["Analytics"])
def api_overview():
    ds = get_data_service()
    return ds.get_dashboard_section("overview")


@app.get("/api/dashboard/{section}", tags=["Analytics"])
def api_dashboard_section(
    section: Literal[
        "overview",
        "demand",
        "forecasting",
        "seasonal",
        "regional",
        "energy-mix",
        "fuel-economy",
        "distribution",
    ]
):
    ds = get_data_service()
    try:
        return ds.get_dashboard_section(section)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/api/grid-map", tags=["National Grid"])
def api_grid_map(
    hour: int = Query(default=19, ge=0, le=23, description="Hour of day (0-23)"),
    season: str = Query(
        default="Summer Peak (Jun–Aug)",
        description=f"Season profile: {list(SEASON_MULTIPLIERS.keys())}",
    ),
    sources: str = Query(
        default="Gas,Hydro,Solar,Wind,Oil",
        description="Comma-separated active energy sources",
    ),
):
    ds = get_data_service()
    src_list = [s.strip() for s in sources.split(",") if s.strip()]
    result = ds.get_grid_map_state(hour=hour, season=season, sources=src_list)
    result["source_colors"] = SOURCE_COLORS
    result["available_seasons"] = list(SEASON_MULTIPLIERS.keys())
    return result


@app.get("/api/live-plants", tags=["National Grid"])
def api_live_plants(
    hour: int = Query(default=14, ge=0, le=23, description="Hour of day (0-23)"),
    season: str = Query(
        default="Summer Peak (Jun–Aug)",
        description=f"Season profile: {list(SEASON_MULTIPLIERS.keys())}",
    ),
    source: str = Query(
        default="All",
        description="Energy source filter: All, Gas, Oil, Wind, Solar, Hydro",
    ),
):
    ds = get_data_service()
    result = ds.get_live_plants_state(hour=hour, season=season, source=source)
    result["source_colors"] = SOURCE_COLORS
    result["available_seasons"] = list(SEASON_MULTIPLIERS.keys())
    return result


@app.get("/api/ml/overview", tags=["Machine Learning"])
def api_ml_overview():
    ds = get_data_service()
    ml = get_ml_engine()
    benchmarks = ds.get_ml_benchmarks()
    return {
        "model_name": ml.meta["model_name"],
        "architecture": ml.meta["architecture"],
        "validation_metrics": ml.meta["validation_metrics"],
        "feature_importance": ml.meta["feature_importance"],
        "gov_growth_rates_pct": ml.meta["gov_growth_rates_pct"],
        "validation_daily": ml.meta["validation_daily"],
        "validation_zoom": ml.meta["validation_zoom"],
        "model_comparison": benchmarks["model_comparison"],
        "governorate_accuracy": benchmarks["governorate_accuracy"],
        "governorates": ["All Egypt"] + GOVERNORATES,
    }


@app.get("/api/ml/trajectory", tags=["Machine Learning"])
def api_ml_trajectory(
    governorate: str = Query(default="All Egypt", description="'All Egypt' or Governorate name")
):
    ml = get_ml_engine()
    rows = ml.meta["monthly_trajectory"]
    if governorate == "All Egypt":
        by_month: dict[tuple[str, str], dict[str, float]] = {}
        for r in rows:
            key = (r["Month"], r["Data_Type"])
            acc = by_month.setdefault(key, {"GWh": 0.0, "Lower_GWh": 0.0, "Upper_GWh": 0.0})
            acc["GWh"] += float(r["GWh"])
            acc["Lower_GWh"] += float(r["Lower_GWh"])
            acc["Upper_GWh"] += float(r["Upper_GWh"])
        series = [
            {
                "Month": m,
                "Data_Type": dt,
                "GWh": round(vals["GWh"], 2),
                "Lower_GWh": round(vals["Lower_GWh"], 2),
                "Upper_GWh": round(vals["Upper_GWh"], 2),
            }
            for (m, dt), vals in sorted(by_month.items())
        ]
        return {"governorate": "All Egypt", "series": series}

    filtered = [r for r in rows if r["Governorate"] == governorate]
    if not filtered:
        raise HTTPException(status_code=404, detail=f"Governorate not found: {governorate}")
    filtered.sort(key=lambda r: r["Month"])
    return {"governorate": governorate, "series": filtered}


@app.post("/api/ml/predict", tags=["Machine Learning"])
def api_ml_predict(req: PredictionRequest):
    ml = get_ml_engine()
    try:
        return ml.predict(
            governorate=req.governorate,
            start_date=req.start_date,
            horizon_hours=req.horizon_hours,
            growth_shock_pct=req.growth_shock_pct,
            heatwave_uplift_pct=req.heatwave_uplift_pct,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/governorates/directory", tags=["Governorate Explorer"])
def api_governorates_directory():
    """Return all 27 Egyptian governorates with combined Actual + AI Forecast KPIs."""
    gs = get_gov_service()
    return gs.get_directory()


@app.get("/api/governorates/{governorate}/profile", tags=["Governorate Explorer"])
def api_governorate_profile(governorate: str):
    """Return full executive dossier (KPIs, peaks, sector breakdown, 6-FY summary) for one governorate."""
    gs = get_gov_service()
    try:
        return gs.get_governorate_profile(governorate)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/api/governorates/{governorate}/data", tags=["Governorate Explorer"])
def api_governorate_data(
    governorate: str,
    granularity: Literal["hourly", "daily", "weekly", "yearly"] = Query(default="yearly"),
    period: Literal["all", "actual", "forecast"] = Query(default="all"),
    fiscal_year: str = Query(default="All"),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    limit: int = Query(default=5000, ge=1, le=60000),
):
    """Return filtered & aggregated Actual + AI Forecast records + grand total summary."""
    gs = get_gov_service()
    try:
        df, summary = gs.get_governorate_aggregated_df(
            governorate=governorate,
            granularity=granularity,
            period=period,
            fiscal_year=fiscal_year,
            start_date=start_date,
            end_date=end_date,
        )
        total_rows = int(len(df))
        out_df = df.head(limit).copy()
        records = gs.df_to_json_records(out_df)
        return {
            "governorate": governorate,
            "granularity": granularity,
            "period": period,
            "fiscal_year": fiscal_year,
            "total_rows": total_rows,
            "returned_rows": len(records),
            "summary": summary,
            "rows": records,
        }
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
