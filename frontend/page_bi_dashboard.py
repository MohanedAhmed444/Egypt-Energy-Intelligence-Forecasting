"""
Executive BI Launchpad (Power BI & Tableau Public).

Streamlined zero-duplication BI hub:
  - Removes all redundant replicated Plotly charts already built in Power BI & Tableau
  - High-contrast Executive BI Launchpad (#0B1120 dark navy, #F97316 EEHC orange, #06B6D4 cyan)
  - Direct launch cards + clean interactive iframe previews for:
      * Live Tableau Public Dashboard (10 interactive pages)
      * Live Power BI Publish-to-Web Dashboard (EEHC STAR1)
  - Concise Power BI & Star Schema Architecture Summary Card (27-governorate star schema & KPIs)
"""

from __future__ import annotations

import streamlit as st

from backend.theme import PALETTE, POWERBI_URL, TABLEAU_URL, get_model_metrics
from frontend.api_client import fetch_governorate_directory
from frontend.styles import render_bi_launch_buttons, render_eehc_header

TABLEAU_EMBED_URL = (
    "https://public.tableau.com/views/"
    "EEHCEgyptEnergyIntelligenceForecasting/Home"
    "?:showVizHome=no&:embed=true&:toolbar=yes"
)


def render_bi_dashboard_page():
    _mm = get_model_metrics()
    _dir = fetch_governorate_directory()
    _fcst_twh = float(_dir["national_forecast_twh"])
    _hist_twh = float(_dir["national_hist_twh"])
    render_eehc_header(
        "EXECUTIVE",
        "BI ANALYTICS LAUNCHPAD",
        "Direct executive gateway to our production Tableau Public & Power BI dashboards — zero duplicate web charts, full native BI interactivity.",
        badge="POWER BI & TABLEAU PUBLIC",
    )

    # 1. Official Branded Launch Cards (Power BI & Live Tableau Public)
    render_bi_launch_buttons()

    # 2. High-Contrast Executive Summary Strip (4 compact architecture & scope badges)
    st.markdown(
        f"""
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(190px, 1fr)); gap:0.85rem; margin-bottom:1.15rem;">
            <div style="background:#111827; border:1px solid #1E293B; border-top:3px solid #F97316; border-radius:12px; padding:0.9rem 1rem;">
                <div style="font-size:0.7rem; font-weight:700; letter-spacing:0.9px; color:#94A3B8; text-transform:uppercase;">Star Schema Model</div>
                <div style="font-size:1.55rem; font-weight:800; color:#F8FAFC; font-variant-numeric:tabular-nums; margin:0.2rem 0;">53 Tables · 188 DAX</div>
                <div style="font-size:0.76rem; color:#F97316; font-weight:600;">EEHC STAR1 · 27 Governorates</div>
            </div>
            <div style="background:#111827; border:1px solid #1E293B; border-top:3px solid #06B6D4; border-radius:12px; padding:0.9rem 1rem;">
                <div style="font-size:0.7rem; font-weight:700; letter-spacing:0.9px; color:#94A3B8; text-transform:uppercase;">Unified Time Horizon</div>
                <div style="font-size:1.55rem; font-weight:800; color:#F8FAFC; font-variant-numeric:tabular-nums; margin:0.2rem 0;">6 Fiscal Years</div>
                <div style="font-size:0.76rem; color:#06B6D4; font-weight:600;">3 FY Actual + 3 FY AI Forecast</div>
            </div>
            <div style="background:#111827; border:1px solid #1E293B; border-top:3px solid #F59E0B; border-radius:12px; padding:0.9rem 1rem;">
                <div style="font-size:0.7rem; font-weight:700; letter-spacing:0.9px; color:#94A3B8; text-transform:uppercase;">Hourly Granularity</div>
                <div style="font-size:1.55rem; font-weight:800; color:#F8FAFC; font-variant-numeric:tabular-nums; margin:0.2rem 0;">1.42M Records</div>
                <div style="font-size:0.76rem; color:#F59E0B; font-weight:600;">52,608 Hours / Governorate</div>
            </div>
            <div style="background:#111827; border:1px solid #1E293B; border-top:3px solid #10B981; border-radius:12px; padding:0.9rem 1rem;">
                <div style="font-size:0.7rem; font-weight:700; letter-spacing:0.9px; color:#94A3B8; text-transform:uppercase;">Forecast Accuracy</div>
                <div style="font-size:1.55rem; font-weight:800; color:#F8FAFC; font-variant-numeric:tabular-nums; margin:0.2rem 0;">{_mm['mape_label']} MAPE</div>
                <div style="font-size:0.76rem; color:#10B981; font-weight:600;">R² {_mm['r2_label']} · XGBoost Global Panel</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3. Sleek Platform Switcher (Live Tableau Public | Live Power BI | BI Model Architecture)
    active_view = st.segmented_control(
        "BI Launchpad View",
        options=[
            "Live Tableau Public Dashboard",
            "Live Power BI Dashboard",
            "BI Architecture & Model Summary",
        ],
        default="Live Tableau Public Dashboard",
        label_visibility="collapsed",
        key="bi_launchpad_switcher",
    )
    if not active_view:
        active_view = "Live Tableau Public Dashboard"

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    # =========================================================================
    # VIEW 1: LIVE TABLEAU PUBLIC EMBED + LAUNCH CARD
    # =========================================================================
    if active_view == "Live Tableau Public Dashboard":
        st.markdown(
            f"""
            <div style="background:#111827; border:1px solid #1E293B; border-radius:14px; padding:1rem 1.15rem 1.15rem 1.15rem; margin-bottom:1.1rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.75rem; margin-bottom:0.8rem;">
                    <div>
                        <div style="font-size:1.05rem; font-weight:800; color:#F8FAFC;">
                            Live Tableau Public Dashboard — EEHC Egypt Energy Intelligence &amp; Forecasting
                        </div>
                        <div style="font-size:0.8rem; color:#94A3B8; margin-top:0.15rem;">
                            10 Native Interactive Pages (Home · Overview · Demand · Forecasting · Seasonal · Regional · Energy Mix · Supply · Fuel · Distribution)
                        </div>
                    </div>
                    <a href="{TABLEAU_URL}" target="_blank" rel="noopener noreferrer"
                       style="font-size:0.8rem; font-weight:700; color:#38BDF8; text-decoration:none;
                              background:rgba(6,182,212,0.14); border:1px solid rgba(6,182,212,0.45);
                              padding:0.38rem 0.9rem; border-radius:999px; white-space:nowrap;">
                        Open Live Tableau Public ↗
                    </a>
                </div>
                <div style="width:100%; border-radius:12px; overflow:hidden; border:1px solid #1E293B; background:#0B1120;">
                    <iframe
                        title="EEHC Egypt Energy Intelligence & Forecasting — Tableau Public"
                        src="{TABLEAU_EMBED_URL}"
                        width="100%"
                        height="820"
                        frameborder="0"
                        allowFullScreen="true"
                        style="display:block; width:100%; height:820px; border:0;"
                    ></iframe>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # =========================================================================
    # VIEW 2: LIVE POWER BI PUBLISH-TO-WEB EMBED
    # =========================================================================
    elif active_view == "Live Power BI Dashboard":
        st.markdown(
            f"""
            <div style="background:#111827; border:1px solid #1E293B; border-radius:14px; padding:1rem 1.15rem 1.15rem 1.15rem; margin-bottom:1.1rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.75rem; margin-bottom:0.8rem;">
                    <div>
                        <div style="font-size:1.05rem; font-weight:800; color:#F8FAFC;">
                            Live Power BI Executive Report — EEHC STAR1
                        </div>
                        <div style="font-size:0.8rem; color:#94A3B8; margin-top:0.15rem;">
                            Publish-to-Web live interactive report · 53-table Star Schema · 188 DAX measures · No login required
                        </div>
                    </div>
                    <a href="{POWERBI_URL}" target="_blank" rel="noopener noreferrer"
                       style="font-size:0.8rem; font-weight:700; color:#FDE047; text-decoration:none;
                              background:rgba(245,158,11,0.14); border:1px solid rgba(245,158,11,0.45);
                              padding:0.38rem 0.9rem; border-radius:999px; white-space:nowrap;">
                        Open Power BI Full Screen ↗
                    </a>
                </div>
                <div style="width:100%; border-radius:12px; overflow:hidden; border:1px solid #1E293B; background:#0B1120;">
                    <iframe
                        title="EEHC STAR1 — Power BI Live Dashboard"
                        src="{POWERBI_URL}"
                        width="100%"
                        height="820"
                        frameborder="0"
                        allowFullScreen="true"
                        style="display:block; width:100%; height:820px; border:0;"
                    ></iframe>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # =========================================================================
    # VIEW 3: POWER BI & TABLEAU ARCHITECTURE & MODEL SUMMARY (ZERO BLOAT)
    # =========================================================================
    else:
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            st.markdown(
                f"""
                <div style="background:#111827; border:1px solid #1E293B; border-top:3px solid #F97316;
                            border-radius:14px; padding:1.25rem 1.35rem; height:100%;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
                        <span style="font-size:1.05rem; font-weight:800; color:#F8FAFC;">Power BI Semantic Model — EEHC STAR1</span>
                        <span style="font-size:0.7rem; font-weight:700; color:#F97316; background:rgba(249,115,22,0.14);
                                     border:1px solid rgba(249,115,22,0.4); padding:0.2rem 0.6rem; border-radius:999px;">STAR SCHEMA</span>
                    </div>
                    <p style="font-size:0.84rem; color:#CBD5E1; line-height:1.58; margin-bottom:0.9rem;">
                        Enterprise dimensional model unifying Egyptian national electricity demand, multi-sector load profiles,
                        generation capacity, fuel economics, and 3-year hourly XGBoost forecasts across all 27 governorates.
                    </p>
                    <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.65rem; margin-bottom:0.9rem;">
                        <div style="background:#0B1120; border:1px solid #1E293B; border-radius:10px; padding:0.7rem 0.85rem;">
                            <div style="font-size:0.68rem; color:#94A3B8; text-transform:uppercase; font-weight:700;">Fact Tables</div>
                            <div style="font-size:0.84rem; color:#F8FAFC; font-weight:700; margin-top:0.2rem;">Fact_Energy (2.13M rows)</div>
                            <div style="font-size:0.75rem; color:#94A3B8;">Fact_Forecast (710K hrs)</div>
                        </div>
                        <div style="background:#0B1120; border:1px solid #1E293B; border-radius:10px; padding:0.7rem 0.85rem;">
                            <div style="font-size:0.68rem; color:#94A3B8; text-transform:uppercase; font-weight:700;">Core Dimensions</div>
                            <div style="font-size:0.84rem; color:#F8FAFC; font-weight:700; margin-top:0.2rem;">27 Governorates · 3 Sectors</div>
                            <div style="font-size:0.75rem; color:#94A3B8;">Dim_Date · Dim_Time · Dim_Plant</div>
                        </div>
                        <div style="background:#0B1120; border:1px solid #1E293B; border-radius:10px; padding:0.7rem 0.85rem;">
                            <div style="font-size:0.68rem; color:#94A3B8; text-transform:uppercase; font-weight:700;">DAX Analytics</div>
                            <div style="font-size:0.84rem; color:#F97316; font-weight:700; margin-top:0.2rem;">188 Production Measures</div>
                            <div style="font-size:0.75rem; color:#94A3B8;">YoY, Peak Share, Load Factor, PI</div>
                        </div>
                        <div style="background:#0B1120; border:1px solid #1E293B; border-radius:10px; padding:0.7rem 0.85rem;">
                            <div style="font-size:0.68rem; color:#94A3B8; text-transform:uppercase; font-weight:700;">Report Coverage</div>
                            <div style="font-size:0.84rem; color:#06B6D4; font-weight:700; margin-top:0.2rem;">10 Executive Pages</div>
                            <div style="font-size:0.75rem; color:#94A3B8;">Overview to Distribution Losses</div>
                        </div>
                    </div>
                    <a href="{POWERBI_URL}" target="_blank" rel="noopener noreferrer"
                       style="display:inline-block; font-size:0.82rem; font-weight:700; color:#FDE047; text-decoration:none;
                              background:rgba(245,158,11,0.14); border:1px solid rgba(245,158,11,0.45);
                              padding:0.45rem 0.95rem; border-radius:9px;">
                        Launch Power BI Live Report ↗
                    </a>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with c2:
            st.markdown(
                f"""
                <div style="background:#111827; border:1px solid #1E293B; border-top:3px solid #06B6D4;
                            border-radius:14px; padding:1.25rem 1.35rem; height:100%;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
                        <span style="font-size:1.05rem; font-weight:800; color:#F8FAFC;">Tableau Public Executive Suite</span>
                        <span style="font-size:0.7rem; font-weight:700; color:#06B6D4; background:rgba(6,182,212,0.14);
                                     border:1px solid rgba(6,182,212,0.4); padding:0.2rem 0.6rem; border-radius:999px;">35 HYPER EXTRACTS</span>
                    </div>
                    <p style="font-size:0.84rem; color:#CBD5E1; line-height:1.58; margin-bottom:0.9rem;">
                        Published 10-dashboard executive suite with native sidebar navigation across Overview, Demand Analysis,
                        Forecasting, Seasonal Insights, Regional View, Energy Mix, Supply &amp; Plants, Fuel &amp; Economy, and Distribution.
                    </p>
                    <div style="background:#0B1120; border:1px solid #1E293B; border-radius:10px; padding:0.75rem 0.9rem; margin-bottom:0.9rem;">
                        <div style="font-size:0.72rem; font-weight:700; color:#94A3B8; text-transform:uppercase; margin-bottom:0.45rem;">Verified Headline Metrics</div>
                        <div style="display:grid; grid-template-columns:1fr auto; row-gap:0.35rem; font-size:0.82rem; font-variant-numeric:tabular-nums;">
                            <span style="color:#CBD5E1;">3-FY Historical Consumption (FY 22/23–24/25)</span><b style="color:#F8FAFC;">{_hist_twh:,.2f} TWh</b>
                            <span style="color:#CBD5E1;">3-FY AI Forecast Total (FY 25/26–27/28)</span><b style="color:#06B6D4;">{_fcst_twh:,.2f} TWh</b>
                            <span style="color:#CBD5E1;">Evening Peak Window Share (18:00–22:00)</span><b style="color:#F97316;">24.90%</b>
                            <span style="color:#CBD5E1;">Leading Demand Center (Cairo Governorate)</span><b style="color:#F8FAFC;">16.16% · 70.30 TWh</b>
                            <span style="color:#CBD5E1;">Projected FY 26/27 National Peak Load</span><b style="color:#F59E0B;">29.83 GW</b>
                        </div>
                    </div>
                    <a href="{TABLEAU_URL}" target="_blank" rel="noopener noreferrer"
                       style="display:inline-block; font-size:0.82rem; font-weight:700; color:#38BDF8; text-decoration:none;
                              background:rgba(6,182,212,0.14); border:1px solid rgba(6,182,212,0.45);
                              padding:0.45rem 0.95rem; border-radius:9px;">
                        Open Live Tableau Public Dashboard ↗
                    </a>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Compact Architecture Footer Bar (always visible below the live embed for quick context)
    if active_view != "BI Architecture & Model Summary":
        st.markdown(
            f"""
            <div style="background:#111827; border:1px solid #1E293B; border-radius:12px; padding:0.85rem 1.15rem;
                        display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.75rem;">
                <div style="font-size:0.82rem; color:#CBD5E1;">
                    <b style="color:#F97316;">Zero-Duplication Architecture:</b>
                    All 10 executive BI report pages live natively in <b>Tableau Public</b> &amp; <b>Power BI (EEHC STAR1)</b>.
                    For single-governorate raw hourly/daily/weekly/yearly drilldowns, use the <b style="color:#06B6D4;">Governorate Explorer</b> in the sidebar.
                </div>
                <div style="display:flex; gap:0.55rem; flex-wrap:wrap;">
                    <span style="font-size:0.72rem; font-weight:700; color:#94A3B8; background:#0B1120; border:1px solid #1E293B; padding:0.25rem 0.6rem; border-radius:999px;">27 Governorates</span>
                    <span style="font-size:0.72rem; font-weight:700; color:#94A3B8; background:#0B1120; border:1px solid #1E293B; padding:0.25rem 0.6rem; border-radius:999px;">53 Star Tables</span>
                    <span style="font-size:0.72rem; font-weight:700; color:#94A3B8; background:#0B1120; border:1px solid #1E293B; padding:0.25rem 0.6rem; border-radius:999px;">188 DAX Measures</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
