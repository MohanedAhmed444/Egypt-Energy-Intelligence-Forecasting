"""
Page 5 — FastAPI Live API Explorer & EEHC Star Schema Architecture.
"""

from __future__ import annotations

import json
import pandas as pd
import requests
import streamlit as st

from backend.theme import PALETTE
from frontend.api_client import API_BASE_URL, check_api_health
from frontend.styles import render_eehc_header


def render_api_explorer_page():
    render_eehc_header(
        "FASTAPI &",
        "STAR SCHEMA ARCHITECTURE",
        "Inspect live REST endpoints serving Egypt's electricity data and XGBoost predictions, plus the 53-table Star Schema data warehouse.",
        badge="OPENAPI / SWAGGER · FASTAPI",
    )

    api_ok, health_payload = check_api_health()
    status_color = PALETTE["emerald"] if api_ok else PALETTE["amber"]
    status_label = "ONLINE — Connected to FastAPI Server" if api_ok else "FALLBACK — Start FastAPI on Port 8000"

    st.markdown(
        f"""
        <div class="eehc-card" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem;">
            <div>
                <div style="font-size:0.78rem; color:{PALETTE['text_muted']}; text-transform:uppercase; font-weight:700;">FastAPI Backend Service</div>
                <div style="font-size:1.08rem; font-weight:800; color:{status_color}; margin-top:0.2rem;">● {status_label}</div>
                <div style="font-size:0.82rem; color:{PALETTE['text_muted']};">Base URL: <code>{API_BASE_URL}</code></div>
            </div>
            <div style="display:flex; gap:0.65rem;">
                <a href="{API_BASE_URL}/docs" target="_blank" style="background:{PALETTE['orange']}; color:#FFF; padding:0.5rem 1rem; border-radius:9px; text-decoration:none; font-weight:700; font-size:0.84rem;">
                    Open Swagger UI (/docs) ↗
                </a>
                <a href="{API_BASE_URL}/redoc" target="_blank" style="background:{PALETTE['surface_elevated']}; color:{PALETTE['text_primary']}; border:1px solid {PALETTE['border']}; padding:0.5rem 1rem; border-radius:9px; text-decoration:none; font-weight:700; font-size:0.84rem;">
                    ReDoc (/redoc) ↗
                </a>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.05, 1.15], gap="medium")
    with left:
        st.markdown("#### REST API Endpoint Catalog")
        endpoints_df = pd.DataFrame(
            [
                ("GET", "/api/health", "System health, model status, EEHC palette & BI links"),
                ("GET", "/api/overview", "Executive KPIs, 3-FY trend, customer mix, hourly load"),
                ("GET", "/api/dashboard/{section}", "All 8 Power BI / Tableau dashboard datasets"),
                ("GET", "/api/grid-map", "Live Egypt power grid (65+ plants, 27 govs, flows)"),
                ("GET", "/api/ml/overview", "XGBoost architecture, benchmarks, 27-gov accuracy"),
                ("GET", "/api/ml/trajectory", "6-year monthly history + 2025–2028 forecast"),
                ("POST", "/api/ml/predict", "Real-time XGBoost hourly forecast + 95% PI + shocks"),
            ],
            columns=["Method", "Endpoint", "Description"],
        )
        st.dataframe(endpoints_df, hide_index=True, width="stretch", height=290)

        st.markdown("#### EEHC Star Schema Core Tables")
        schema_df = pd.DataFrame(
            [
                ("Fact_Energy", "Fact", "2,130,624", "Hourly consumption kWh, GW/TW generation, per-capita"),
                ("Fact_Predictions_2025_2028", "Fact", "710,208", "3-year hourly XGBoost forecasts + 95% conformal PIs"),
                ("Dim_Governorate", "Dimension", "27", "All 27 Egyptian governorates, population, coordinates"),
                ("Dim_Date", "Dimension", "1,096+", "Fiscal year (Jul–Jun), month, quarter, Egyptian weekend"),
                ("Dim_Time", "Dimension", "24", "Hourly slot, Off-Peak / Daytime / Evening Peak (18–22h)"),
                ("Dim_Customer_Type", "Dimension", "3", "Residential (66.9%), Industrial (23.1%), Commercial (9.9%)"),
                ("Dim_Power_Plants", "Dimension", "65+", "CCGT, Steam, Hydro, Benban Solar, Red Sea Wind plants"),
            ],
            columns=["Table", "Role", "Rows", "Key Attributes"],
        )
        st.dataframe(schema_df, hide_index=True, width="stretch", height=285)

    with right:
        st.markdown("#### Interactive Live API Tester")
        test_endpoint = st.selectbox(
            "Choose an Endpoint to Query Live",
            [
                "GET /api/health",
                "GET /api/overview",
                "GET /api/grid-map?hour=14&season=Summer Peak (Jun–Aug)",
                "GET /api/ml/overview",
                "POST /api/ml/predict (Cairo · 24h)",
            ],
        )
        if st.button("Send Request to FastAPI", type="primary"):
            try:
                if test_endpoint.startswith("POST"):
                    r = requests.post(
                        f"{API_BASE_URL}/api/ml/predict",
                        json={"governorate": "Cairo", "start_date": "2026-07-15", "horizon_hours": 24},
                        timeout=10,
                    )
                else:
                    path = test_endpoint.replace("GET ", "")
                    r = requests.get(f"{API_BASE_URL}{path}", timeout=10)
                st.success(f"HTTP {r.status_code} · Latency: {r.elapsed.total_seconds()*1000:.0f} ms")
                data = r.json()
                # Truncate very long arrays for readable JSON preview
                preview = {}
                for k, v in data.items():
                    if isinstance(v, list) and len(v) > 5:
                        preview[k] = v[:3] + [f"... ({len(v) - 3} more items)"]
                    else:
                        preview[k] = v
                st.code(json.dumps(preview, indent=2), language="json")
            except Exception as exc:
                st.warning(f"Could not reach `{API_BASE_URL}`: {exc}")
        else:
            st.code(json.dumps(health_payload, indent=2), language="json")
