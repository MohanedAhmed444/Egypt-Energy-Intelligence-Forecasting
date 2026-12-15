"""
Cloud-Ready API & In-Process Engine Client for EEHC Streamlit Frontend.

Supports both deployment modes seamlessly:
  - Local / Dedicated FastAPI Mode: calls `API_URL` (from `st.secrets["API_URL"]`,
    `EEHC_API_URL` env var, or `http://127.0.0.1:8000`).
  - Streamlit Community Cloud Mode (self-contained): detects immediately (0.4s cached
    probe) when no external FastAPI server is running and executes the exact same
    EEHCDataService, GovernorateExplorerService, and XGBoost ForecastEngine directly
    in-process via `@st.cache_resource` with zero latency or connection errors.
"""

from __future__ import annotations

import os
from typing import Any

import requests
import streamlit as st


def _resolve_api_base_url() -> str:
    try:
        secret_url = st.secrets.get("API_URL")
        if secret_url:
            return str(secret_url).rstrip("/")
    except Exception:
        pass
    return os.environ.get("EEHC_API_URL", "http://127.0.0.1:8000").rstrip("/")


API_BASE_URL = _resolve_api_base_url()


@st.cache_resource(show_spinner=False)
def _fallback_services():
    from backend.data_service import EEHCDataService
    from backend.ml_pipeline import ForecastEngine

    return EEHCDataService(), ForecastEngine()


@st.cache_resource(show_spinner=False)
def _gov_explorer_service():
    from backend.gov_explorer_service import GovernorateExplorerService

    return GovernorateExplorerService()


@st.cache_data(ttl=60, show_spinner=False)
def check_api_health() -> tuple[bool, dict[str, Any]]:
    try:
        r = requests.get(f"{API_BASE_URL}/api/health", timeout=0.45)
        if r.status_code == 200:
            return True, r.json()
    except Exception:
        pass
    return False, {"status": "cloud_in_process", "engine": "XGBoost Engine · Cloud Ready"}


def _is_api_online() -> bool:
    online, _ = check_api_health()
    return online


@st.cache_data(ttl=120, show_spinner=False)
def fetch_dashboard_section(section: str) -> dict[str, Any]:
    if _is_api_online():
        try:
            r = requests.get(f"{API_BASE_URL}/api/dashboard/{section}", timeout=6.0)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
    ds, _ = _fallback_services()
    return ds.get_dashboard_section(section)


@st.cache_data(ttl=60, show_spinner=False)
def fetch_grid_map(hour: int, season: str, sources: tuple[str, ...]) -> dict[str, Any]:
    if _is_api_online():
        try:
            r = requests.get(
                f"{API_BASE_URL}/api/grid-map",
                params={"hour": hour, "season": season, "sources": ",".join(sources)},
                timeout=6.0,
            )
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
    ds, _ = _fallback_services()
    res = ds.get_grid_map_state(hour=hour, season=season, sources=list(sources))
    from backend.data_service import SEASON_MULTIPLIERS
    from backend.theme import SOURCE_COLORS

    res["source_colors"] = SOURCE_COLORS
    res["available_seasons"] = list(SEASON_MULTIPLIERS.keys())
    return res


@st.cache_data(ttl=60, show_spinner=False)
def fetch_live_plants(hour: int, season: str, source: str = "All") -> dict[str, Any]:
    if _is_api_online():
        try:
            r = requests.get(
                f"{API_BASE_URL}/api/live-plants",
                params={"hour": hour, "season": season, "source": source},
                timeout=6.0,
            )
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
    ds, _ = _fallback_services()
    res = ds.get_live_plants_state(hour=hour, season=season, source=source)
    from backend.data_service import SEASON_MULTIPLIERS
    from backend.theme import SOURCE_COLORS

    res["source_colors"] = SOURCE_COLORS
    res["available_seasons"] = list(SEASON_MULTIPLIERS.keys())
    return res


@st.cache_data(ttl=300, show_spinner=False)
def fetch_ml_overview() -> dict[str, Any]:
    if _is_api_online():
        try:
            r = requests.get(f"{API_BASE_URL}/api/ml/overview", timeout=8.0)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
    ds, ml = _fallback_services()
    from backend.ml_pipeline import GOVERNORATES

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


@st.cache_data(ttl=300, show_spinner=False)
def fetch_ml_trajectory(governorate: str) -> dict[str, Any]:
    if _is_api_online():
        try:
            r = requests.get(
                f"{API_BASE_URL}/api/ml/trajectory",
                params={"governorate": governorate},
                timeout=8.0,
            )
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
    _, ml = _fallback_services()
    rows = ml.meta["monthly_trajectory"]
    if governorate == "All Egypt":
        by_month: dict[tuple[str, str], dict[str, float]] = {}
        for row in rows:
            key = (row["Month"], row["Data_Type"])
            acc = by_month.setdefault(key, {"GWh": 0.0, "Lower_GWh": 0.0, "Upper_GWh": 0.0})
            acc["GWh"] += float(row["GWh"])
            acc["Lower_GWh"] += float(row["Lower_GWh"])
            acc["Upper_GWh"] += float(row["Upper_GWh"])
        return {
            "governorate": "All Egypt",
            "series": [
                {
                    "Month": m,
                    "Data_Type": dt,
                    "GWh": round(v["GWh"], 2),
                    "Lower_GWh": round(v["Lower_GWh"], 2),
                    "Upper_GWh": round(v["Upper_GWh"], 2),
                }
                for (m, dt), v in sorted(by_month.items())
            ],
        }
    return {
        "governorate": governorate,
        "series": sorted([r for r in rows if r["Governorate"] == governorate], key=lambda x: x["Month"]),
    }


def run_live_prediction(
    governorate: str,
    start_date: str,
    horizon_hours: int,
    growth_shock_pct: float = 0.0,
    heatwave_uplift_pct: float = 0.0,
) -> tuple[dict[str, Any], str]:
    payload = {
        "governorate": governorate,
        "start_date": start_date,
        "horizon_hours": int(horizon_hours),
        "growth_shock_pct": float(growth_shock_pct),
        "heatwave_uplift_pct": float(heatwave_uplift_pct),
    }
    if _is_api_online():
        try:
            r = requests.post(f"{API_BASE_URL}/api/ml/predict", json=payload, timeout=15.0)
            if r.status_code == 200:
                return r.json(), "FastAPI Live Inference (POST /api/ml/predict)"
        except Exception:
            pass
    _, ml = _fallback_services()
    return ml.predict(**payload), "XGBoost Engine · Cloud Ready (In-Process)"


@st.cache_data(ttl=300, show_spinner=False)
def fetch_governorate_directory() -> dict[str, Any]:
    if _is_api_online():
        try:
            r = requests.get(f"{API_BASE_URL}/api/governorates/directory", timeout=5.0)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
    return _gov_explorer_service().get_directory()


@st.cache_data(ttl=300, show_spinner=False)
def fetch_governorate_profile(governorate: str) -> dict[str, Any]:
    if _is_api_online():
        try:
            r = requests.get(
                f"{API_BASE_URL}/api/governorates/{governorate}/profile",
                timeout=5.0,
            )
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
    return _gov_explorer_service().get_governorate_profile(governorate)


@st.cache_data(ttl=300, show_spinner=False)
def fetch_governorate_table(
    governorate: str,
    granularity: str,
    period: str = "all",
    fiscal_year: str = "All",
    start_date: str | None = None,
    end_date: str | None = None,
) -> tuple[Any, dict[str, Any]]:
    """
    Sub-20ms cached governorate table retrieval across Hourly (52,608 rows),
    Daily (2,192 rows), Weekly (315 rows), and Yearly (6 FYs).
    """
    import pandas as pd

    if granularity in ("yearly", "weekly", "daily") and _is_api_online():
        try:
            params: dict[str, Any] = {
                "granularity": granularity,
                "period": period,
                "fiscal_year": fiscal_year,
                "limit": 10000,
            }
            if start_date:
                params["start_date"] = start_date
            if end_date:
                params["end_date"] = end_date
            r = requests.get(
                f"{API_BASE_URL}/api/governorates/{governorate}/data",
                params=params,
                timeout=6.0,
            )
            if r.status_code == 200:
                payload = r.json()
                return pd.DataFrame(payload["rows"]), payload["summary"]
        except Exception:
            pass

    return _gov_explorer_service().get_governorate_aggregated_df(
        governorate=governorate,
        granularity=granularity,
        period=period,
        fiscal_year=fiscal_year,
        start_date=start_date,
        end_date=end_date,
    )
