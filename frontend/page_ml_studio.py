"""
Page 4 — Machine Learning Live Prediction Studio (XGBoost + FastAPI).

Provides a direct live interactive hourly load forecasting & What-If scenario
simulator powered by our winning XGBoost Global Panel (`PanelDetrendedForecaster`)
through FastAPI (`POST /api/ml/predict`).
"""

from __future__ import annotations

import datetime as dt

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from backend.theme import PALETTE, get_model_metrics
from frontend.api_client import fetch_ml_overview, run_live_prediction
from frontend.styles import (
    apply_eehc_plotly_theme,
    render_eehc_header,
    render_kpi_card,
    render_kpi_grid,
)


def render_ml_studio_page():
    _mm = get_model_metrics()
    render_eehc_header(
        "MACHINE LEARNING",
        "FORECASTING STUDIO (XGBOOST + FASTAPI)",
        f"Winning Global Panel Forecaster (PanelDetrendedForecaster + XGBoost) · {_mm['mape_label']} Validation MAPE · R² {_mm['r2_label']} · Live On-Demand Hourly Predictions & Scenario Stress-Testing",
        badge="XGBOOST GLOBAL PANEL · LIVE API",
    )

    ml_info = fetch_ml_overview()
    arch = ml_info["architecture"]
    vm = ml_info["validation_metrics"]

    # Top Model Performance KPIs
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Winning ML Model", "XGBoost Panel", "Rank #1 of 4 Models", PALETTE["orange"], PALETTE["orange"])
    with k2:
        render_kpi_card("Validation MAPE", f"{vm['mape_pct']:.2f}%", "Unseen FY 2024/25 (236k rows)", PALETTE["emerald"], PALETTE["emerald"])
    with k3:
        render_kpi_card("Validation R²", f"{vm['r2']:.5f}", "99.92% variance explained", PALETTE["cyan"], PALETTE["cyan"])
    with k4:
        render_kpi_card("Validation MAE / RMSE", f"{vm['mae_kwh']/1e3:.1f} / {vm['rmse_kwh']/1e3:.1f}", "MWh/hr across 27 Govs", PALETTE["violet"], PALETTE["violet"])
    with k5:
        render_kpi_card("Engineered Features", f"{arch['feature_count']} Features", "100% leakage-free future-known", PALETTE["amber"], PALETTE["amber"])

    st.markdown("<div style='height:0.7rem'></div>", unsafe_allow_html=True)

    # Live On-Demand Hourly Load Forecaster & What-If Scenario Simulator
    st.markdown(
        '<div class="eehc-card">'
        '<div class="eehc-card-title">Live On-Demand Hourly Load Forecaster &amp; What-If Scenario Simulator</div>'
        '<div class="eehc-card-sub">'
        'Select any Egyptian governorate (or All Egypt National Grid), pick a future start date &amp; horizon, '
        'and test Demand Growth or Summer Heatwave scenarios directly against the live FastAPI XGBoost endpoint.'
        '</div></div>',
        unsafe_allow_html=True,
    )

    ctrl_col, res_col = st.columns([1.0, 2.25], gap="medium")
    with ctrl_col:
        gov_choice = st.selectbox(
            "Target Scope (Governorate / National)",
            options=ml_info["governorates"],
            index=0,
        )
        start_d = st.date_input(
            "Forecast Start Date",
            value=dt.date(2026, 7, 15),
            min_value=dt.date(2025, 7, 1),
            max_value=dt.date(2029, 12, 31),
        )
        horizon_map = {
            "24 Hours (1 Day)": 24,
            "72 Hours (3 Days)": 72,
            "168 Hours (7 Days)": 168,
            "336 Hours (14 Days)": 336,
            "720 Hours (30 Days)": 720,
        }
        horizon_label = st.selectbox(
            "Forecast Horizon",
            options=list(horizon_map.keys()),
            index=2,
        )
        horizon_hours = horizon_map[horizon_label]

        st.markdown("##### What-If Scenario Stress Testing")
        growth_shock = st.slider(
            "Macro Demand Growth Shock (%)",
            min_value=-15.0,
            max_value=25.0,
            value=0.0,
            step=1.0,
            help="Simulate industrial expansion or efficiency gains shifting base demand uniformly.",
        )
        heatwave_surge = st.slider(
            "Heatwave Cooling Peak Surge (%)",
            min_value=-10.0,
            max_value=30.0,
            value=0.0,
            step=1.0,
            help="Simulates extreme summer AC load surge concentrated during 12:00–22:00.",
        )

        run_btn = st.button("Run Live XGBoost Forecast", type="primary", width="stretch")

        # Auto-run on initial load or when button clicked / inputs changed
        cache_key = (gov_choice, str(start_d), horizon_hours, growth_shock, heatwave_surge)
        if run_btn or st.session_state.get("last_pred_key") != cache_key:
            with st.spinner("Running live XGBoost Global Panel inference via FastAPI..."):
                pred_res, source_tag = run_live_prediction(
                    governorate=gov_choice,
                    start_date=str(start_d),
                    horizon_hours=horizon_hours,
                    growth_shock_pct=growth_shock,
                    heatwave_uplift_pct=heatwave_surge,
                )
                st.session_state["last_pred_key"] = cache_key
                st.session_state["last_pred_res"] = pred_res
                st.session_state["last_pred_src"] = source_tag

        pred_res = st.session_state["last_pred_res"]
        source_tag = st.session_state["last_pred_src"]
        st.caption(f"Engine: `{source_tag}`")

        # Downloadable CSV button
        series_df = pd.DataFrame(pred_res["series"])
        st.download_button(
            "Download Forecast CSV",
            data=series_df.to_csv(index=False).encode("utf-8"),
            file_name=f"eehc_xgb_forecast_{gov_choice.replace(' ', '_')}_{start_d}_{horizon_hours}h.csv",
            mime="text/csv",
            width="stretch",
        )

    with res_col:
        sm = pred_res["summary"]
        delta_txt = (
            f"{sm['scenario_delta_pct']:+.1f}% vs baseline"
            if abs(sm["scenario_delta_pct"]) > 0.01
            else f"Horizon: {horizon_hours} hrs"
        )
        peak_disp = f"{sm['peak_mw']/1000:.2f} GW" if sm["peak_mw"] >= 1000 else f"{sm['peak_mw']:,.1f} MW"
        avg_disp = f"{sm['avg_mw']/1000:.2f} GW" if sm["avg_mw"] >= 1000 else f"{sm['avg_mw']:,.1f} MW"
        if sm["reserve_margin_pct"] is not None:
            rm = sm["reserve_margin_pct"]
            rm_col = PALETTE["emerald"] if rm >= 5 else (PALETTE["amber"] if rm >= 0 else PALETTE["rose"])
            rm_status = "Healthy Reserve" if rm >= 5 else ("Tight Reserve" if rm >= 0 else "⚠ Deficit Risk")
            fourth = ("National Reserve Margin", f"{rm:+.1f}%", rm_status, rm_col, rm_col)
        else:
            fourth = ("Evening Peak Share", f"{sm['evening_peak_share_pct']}%", "18:00–22:00 window", PALETTE["teal"], PALETTE["teal"])
        render_kpi_grid(
            [
                ("Total Forecast Energy", f"{sm['total_gwh']:,.2f} GWh", delta_txt, PALETTE["orange"], PALETTE["amber"]),
                ("Peak Load", peak_disp, f"At {sm['peak_timestamp']}", PALETTE["rose"], PALETTE["rose"]),
                ("Average Hourly Load", avg_disp, f"Load Factor: {sm['load_factor_pct']}%", PALETTE["cyan"], PALETTE["cyan"]),
                fourth,
            ],
            min_card_px=165,
        )

        st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

        # Main Forecast Line Chart with 95% Split-Conformal Prediction Interval
        fig_pred = go.Figure()
        fig_pred.add_trace(
            go.Scatter(
                x=series_df["Timestamp"],
                y=series_df["Upper_95_MW"],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig_pred.add_trace(
            go.Scatter(
                x=series_df["Timestamp"],
                y=series_df["Lower_95_MW"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(255, 107, 43, 0.18)",
                name="95% Split-Conformal PI",
            )
        )
        if abs(sm["scenario_delta_pct"]) > 0.01:
            fig_pred.add_trace(
                go.Scatter(
                    x=series_df["Timestamp"],
                    y=series_df["Baseline_MW"],
                    mode="lines",
                    name="XGBoost Baseline (MW)",
                    line=dict(color=PALETTE["cyan"], width=1.8, dash="dot"),
                )
            )
        fig_pred.add_trace(
            go.Scatter(
                x=series_df["Timestamp"],
                y=series_df["Predicted_MW"],
                mode="lines",
                name="XGBoost Forecast (MW)",
                line=dict(color=PALETTE["orange"], width=2.6),
            )
        )
        if sm["effective_capacity_mw"]:
            fig_pred.add_hline(
                y=sm["effective_capacity_mw"],
                line_dash="dash",
                line_color=PALETTE["rose"],
                annotation_text=f"Effective Capacity ({sm['effective_capacity_mw']/1000:.2f} GW)",
                annotation_font_color=PALETTE["rose"],
            )
        apply_eehc_plotly_theme(
            fig_pred,
            f"Hourly XGBoost Demand Forecast — {gov_choice} ({start_d}, {horizon_label})",
            height=440,
            y_title="Hourly Load (MW)",
        )
        st.plotly_chart(fig_pred, width="stretch")
