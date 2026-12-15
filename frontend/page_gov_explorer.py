"""
Executive Single-Governorate Intelligence Explorer (EEHC).

Features:
  1. Top 2-Column Split Layout:
     - Left (60%): Interactive Dark Egypt-only map displaying all 27 governorates
       (click any governorate bubble to select it immediately).
     - Right (40%): Instant Governorate Search (with English & Arabic aliases) +
       27-Governorate Directory panel with comparative badges (Total GWh, Peak MW, Share %).
  2. Complete Single-Governorate Dossier:
     - 6 Executive KPI cards (Historical GWh/TWh, Forecast GWh/TWh, All-Time Peak MW + exact
       timestamp, Average Hourly Load & Load Factor %, National Share & Rank, Sector Breakdown %).
     - Unified Actual (FY 22/23–24/25) + AI Forecast (FY 25/26–27/28) filter bar:
       All Combined | Actual Only | AI Forecast Only + Fiscal Year + Date Range.
     - Multi-Granularity Switcher: Hourly | Daily | Weekly | Yearly & Totals
       with pinned Grand Total summary card & row.
     - One-click Download Governorate Data (CSV) for the active granularity & filter selection.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from backend.gov_explorer_service import FISCAL_YEAR_ORDER, GOVERNORATE_ALIASES
from frontend.api_client import (
    fetch_governorate_directory,
    fetch_governorate_profile,
    fetch_governorate_table,
)
from frontend.gov_intelligence_map import render_gov_intelligence_map
from frontend.styles import render_eehc_header

# High-contrast executive dark-navy design tokens
NAVY_BG = "#0B1120"
CARD_BG = "#111827"
CARD_BORDER = "#1E293B"
ORANGE = "#F97316"
CYAN = "#06B6D4"
AMBER = "#F59E0B"
EMERALD = "#10B981"
VIOLET = "#A78BFA"
TEXT_MAIN = "#F8FAFC"
TEXT_SUB = "#94A3B8"


def _matches_search(gov_name: str, query: str) -> bool:
    q = query.strip().lower()
    if not q:
        return True
    if q in gov_name.lower():
        return True
    for alias in GOVERNORATE_ALIASES.get(gov_name, []):
        if q in alias.lower():
            return True
    return False


def _render_governorate_kpis(kpis: dict[str, Any]):
    """Render the 6 executive KPI cards for the selected governorate."""
    hist_gwh = float(kpis["Hist_Total_GWh"])
    hist_twh = float(kpis["Hist_Total_TWh"])
    fcst_gwh = float(kpis["Forecast_Total_GWh"])
    fcst_twh = float(kpis["Forecast_Total_TWh"])
    growth_pct = float(kpis["Forecast_Growth_Pct"])

    peak_mw = float(kpis["AllTime_Peak_MW"])
    peak_gw = peak_mw / 1000.0
    peak_ts = str(kpis["AllTime_Peak_Timestamp"])
    peak_type = str(kpis["AllTime_Peak_Type"])
    peak_badge_col = CYAN if peak_type == "AI Forecast" else ORANGE

    avg_mw = float(kpis["Avg_Hourly_MW"])
    lf_pct = float(kpis["Load_Factor_Pct"])
    hist_avg_mw = float(kpis["Hist_Avg_MW"])
    fcst_avg_mw = float(kpis["Forecast_Avg_MW"])

    share_pct = float(kpis["National_Share_Pct"])
    rank = int(kpis["Rank"])
    pop = int(kpis["Population"])

    res_pct = float(kpis["Residential_Pct"])
    ind_pct = float(kpis["Industrial_Pct"])
    com_pct = float(kpis["Commercial_Pct"])

    html = (
        f'<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:0.85rem; margin-bottom:0.85rem;">'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {ORANGE}; border-radius:13px; padding:0.95rem 1.1rem;">'
        f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem;">'
        f'<span style="font-size:0.71rem; font-weight:700; letter-spacing:0.85px; color:{TEXT_SUB}; text-transform:uppercase;">Historical Consumption (3 FYs)</span>'
        f'<span style="font-size:0.68rem; font-weight:700; color:{ORANGE}; background:rgba(249,115,22,0.13); border:1px solid rgba(249,115,22,0.35); padding:0.12rem 0.5rem; border-radius:999px;">ACTUAL</span>'
        f'</div>'
        f'<div style="font-size:1.68rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; white-space:nowrap; margin:0.25rem 0 0.1rem 0;">'
        f'{hist_gwh:,.1f} <span style="font-size:0.9rem; color:{TEXT_SUB}; font-weight:700;">GWh</span></div>'
        f'<div style="font-size:0.78rem; color:{TEXT_SUB}; font-variant-numeric:tabular-nums;"><b style="color:{ORANGE};">{hist_twh:.3f} TWh</b> · FY 2022/23 – FY 2024/25</div>'
        f'</div>'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {CYAN}; border-radius:13px; padding:0.95rem 1.1rem;">'
        f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem;">'
        f'<span style="font-size:0.71rem; font-weight:700; letter-spacing:0.85px; color:{TEXT_SUB}; text-transform:uppercase;">AI Forecast Consumption (3 FYs)</span>'
        f'<span style="font-size:0.68rem; font-weight:700; color:{CYAN}; background:rgba(6,182,212,0.13); border:1px solid rgba(6,182,212,0.35); padding:0.12rem 0.5rem; border-radius:999px;">AI FORECAST</span>'
        f'</div>'
        f'<div style="font-size:1.68rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; white-space:nowrap; margin:0.25rem 0 0.1rem 0;">'
        f'{fcst_gwh:,.1f} <span style="font-size:0.9rem; color:{TEXT_SUB}; font-weight:700;">GWh</span></div>'
        f'<div style="font-size:0.78rem; color:{TEXT_SUB}; font-variant-numeric:tabular-nums;"><b style="color:{CYAN};">{fcst_twh:.3f} TWh</b> · <b style="color:{EMERALD};">+{growth_pct:.2f}%</b> vs Historical</div>'
        f'</div>'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {AMBER}; border-radius:13px; padding:0.95rem 1.1rem;">'
        f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem;">'
        f'<span style="font-size:0.71rem; font-weight:700; letter-spacing:0.85px; color:{TEXT_SUB}; text-transform:uppercase;">All-Time / Forecast Peak Load</span>'
        f'<span style="font-size:0.68rem; font-weight:700; color:{peak_badge_col}; background:rgba(245,158,11,0.12); border:1px solid {peak_badge_col}; padding:0.12rem 0.5rem; border-radius:999px;">{peak_type.upper()}</span>'
        f'</div>'
        f'<div style="font-size:1.68rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; white-space:nowrap; margin:0.25rem 0 0.1rem 0;">'
        f'{peak_mw:,.1f} <span style="font-size:0.9rem; color:{TEXT_SUB}; font-weight:700;">MW</span> '
        f'<span style="font-size:0.84rem; color:{AMBER}; font-weight:700;">({peak_gw:.2f} GW)</span></div>'
        f'<div style="font-size:0.78rem; color:{TEXT_SUB}; font-variant-numeric:tabular-nums;">Peak Timestamp: <b style="color:{TEXT_MAIN};">{peak_ts}</b></div>'
        f'</div>'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {EMERALD}; border-radius:13px; padding:0.95rem 1.1rem;">'
        f'<div style="font-size:0.71rem; font-weight:700; letter-spacing:0.85px; color:{TEXT_SUB}; text-transform:uppercase;">Avg Hourly Load &amp; Load Factor</div>'
        f'<div style="font-size:1.65rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; white-space:nowrap; margin:0.25rem 0 0.1rem 0;">'
        f'{avg_mw:,.1f} <span style="font-size:0.9rem; color:{TEXT_SUB}; font-weight:700;">MW</span> '
        f'<span style="font-size:0.85rem; color:{EMERALD}; font-weight:700;">· {lf_pct:.1f}% LF</span></div>'
        f'<div style="font-size:0.77rem; color:{TEXT_SUB}; font-variant-numeric:tabular-nums;">Actual Avg: <b>{hist_avg_mw:,.1f} MW</b> · Forecast: <b style="color:{CYAN};">{fcst_avg_mw:,.1f} MW</b></div>'
        f'</div>'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid #38BDF8; border-radius:13px; padding:0.95rem 1.1rem;">'
        f'<div style="font-size:0.71rem; font-weight:700; letter-spacing:0.85px; color:{TEXT_SUB}; text-transform:uppercase;">National Grid Share &amp; Rank</div>'
        f'<div style="font-size:1.65rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; white-space:nowrap; margin:0.25rem 0 0.1rem 0;">'
        f'{share_pct:.2f}% <span style="font-size:0.86rem; color:#38BDF8; font-weight:700;">· Rank #{rank} / 27</span></div>'
        f'<div style="font-size:0.77rem; color:{TEXT_SUB}; font-variant-numeric:tabular-nums;">Population: <b style="color:{TEXT_MAIN};">{pop:,}</b> · Hist Peak: <b>{float(kpis["Hist_Peak_MW"]):,.1f} MW</b></div>'
        f'</div>'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {VIOLET}; border-radius:13px; padding:0.95rem 1.1rem;">'
        f'<div style="font-size:0.71rem; font-weight:700; letter-spacing:0.85px; color:{TEXT_SUB}; text-transform:uppercase;">Sector Breakdown (% Share)</div>'
        f'<div style="display:flex; width:100%; height:10px; border-radius:999px; overflow:hidden; background:#1E293B; margin:0.5rem 0 0.55rem 0;">'
        f'<div style="width:{res_pct}%; background:{ORANGE};" title="Residential {res_pct:.1f}%"></div>'
        f'<div style="width:{ind_pct}%; background:{CYAN};" title="Industrial {ind_pct:.1f}%"></div>'
        f'<div style="width:{com_pct}%; background:{VIOLET};" title="Commercial {com_pct:.1f}%"></div>'
        f'</div>'
        f'<div style="display:flex; justify-content:space-between; font-size:0.75rem; font-variant-numeric:tabular-nums; gap:0.35rem; flex-wrap:wrap;">'
        f'<span style="color:{TEXT_MAIN};"><span style="color:{ORANGE};">●</span> Res <b>{res_pct:.1f}%</b></span>'
        f'<span style="color:{TEXT_MAIN};"><span style="color:{CYAN};">●</span> Ind <b>{ind_pct:.1f}%</b></span>'
        f'<span style="color:{TEXT_MAIN};"><span style="color:{VIOLET};">●</span> Com <b>{com_pct:.1f}%</b></span>'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_gov_explorer_page():
    render_eehc_header(
        "GOVERNORATE",
        "INTELLIGENCE EXPLORER",
        "Ultra-fast single-governorate energy dossier combining 3-FY Actual Historicals (FY 22/23–24/25) & 3-FY XGBoost AI Forecasts (FY 25/26–27/28) across all 27 Egyptian governorates.",
        badge="27 GOVERNORATES · 1.42M HOURLY RECORDS",
    )

    directory = fetch_governorate_directory()
    dir_df = pd.DataFrame(directory["governorates"])
    all_govs = dir_df["Governorate"].tolist()

    # Initialize synchronized selection state
    if "selected_gov" not in st.session_state or st.session_state["selected_gov"] not in all_govs:
        st.session_state["selected_gov"] = "Cairo"
    if "_last_map_click" not in st.session_state:
        st.session_state["_last_map_click"] = None

    selected_gov = st.session_state["selected_gov"]

    # =========================================================================
    # SECTION 1: 2-COLUMN SPLIT LAYOUT (60% MAP | 40% SEARCH & DIRECTORY)
    # =========================================================================
    col_map, col_dir = st.columns([0.60, 0.40], gap="medium")

    with col_map:
        clicked_gov = render_gov_intelligence_map(
            dir_df,
            selected_gov=selected_gov,
            height=535,
            key="gov_explorer_intel_map",
        )
        # Synchronize map click -> selected_gov (only when click changes so directory buttons never conflict)
        if clicked_gov and clicked_gov in all_govs:
            if clicked_gov != st.session_state["_last_map_click"]:
                st.session_state["_last_map_click"] = clicked_gov
                if clicked_gov != st.session_state["selected_gov"]:
                    st.session_state["selected_gov"] = clicked_gov
                    st.rerun()

    with col_dir:
        st.markdown(
            f"""
            <div style="margin-bottom:0.45rem;">
                <div style="font-size:1.0rem; font-weight:800; color:{TEXT_MAIN};">
                    Governorate Search &amp; Directory (27)
                </div>
                <div style="font-size:0.78rem; color:{TEXT_SUB};">
                    Instant filter · Synchronized with map · Click any governorate
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        search_q = st.text_input(
            "Search Governorates",
            placeholder="🔍 Search (Cairo, Giza, Alexandria, Assiut, Aswan, Sharqia...)",
            label_visibility="collapsed",
            key="gov_dir_search",
        )

        # Quick synchronized dropdown
        if st.session_state.get("gov_quick_dropdown") != st.session_state["selected_gov"]:
            st.session_state["gov_quick_dropdown"] = st.session_state["selected_gov"]

        def _on_dropdown_change():
            st.session_state["selected_gov"] = st.session_state["gov_quick_dropdown"]

        st.selectbox(
            "Quick Select Governorate",
            options=all_govs,
            label_visibility="collapsed",
            key="gov_quick_dropdown",
            on_change=_on_dropdown_change,
        )

        # Scrollable 27-Governorate Directory List with Comparative Badges
        filtered_dir = dir_df[dir_df["Governorate"].map(lambda g: _matches_search(g, search_q))]

        st.markdown(
            f'<div style="display:flex; justify-content:space-between; font-size:0.71rem; font-weight:700; '
            f'color:{TEXT_SUB}; text-transform:uppercase; letter-spacing:0.7px; '
            f'padding:0.2rem 0.35rem 0.35rem 0.35rem; border-bottom:1px solid {CARD_BORDER};">'
            f'<span>Governorate ({len(filtered_dir)}/{len(dir_df)})</span>'
            f'<span>6-FY GWh · Peak MW · Share</span></div>',
            unsafe_allow_html=True,
        )

        def _select_governorate_cb(gov_name: str):
            st.session_state["selected_gov"] = gov_name
            st.session_state["gov_quick_dropdown"] = gov_name

        with st.container(height=362, border=False):
            if filtered_dir.empty:
                st.info(f"No governorate matched '{search_q}'. Try Cairo, Alexandria, Asyut, or Aswan.")
            else:
                for row in filtered_dir.to_dict(orient="records"):
                    gname = row["Governorate"]
                    is_active = gname == st.session_state["selected_gov"]
                    rank = int(row["Rank"])
                    gwh_6fy = float(row["Combined_Total_GWh"])
                    pk_mw = float(row["AllTime_Peak_MW"])
                    sh_pct = float(row["National_Share_Pct"])

                    b1, b2 = st.columns([0.50, 0.50], gap="small")
                    with b1:
                        label = f"● #{rank} {gname}" if is_active else f"#{rank} {gname}"
                        st.button(
                            label,
                            key=f"dir_btn_{gname}",
                            width="stretch",
                            type="primary" if is_active else "secondary",
                            on_click=_select_governorate_cb,
                            args=(gname,),
                        )
                    with b2:
                        border_col = ORANGE if is_active else CARD_BORDER
                        bg_col = "rgba(249,115,22,0.12)" if is_active else CARD_BG
                        st.markdown(
                            f'<div style="background:{bg_col}; border:1px solid {border_col}; border-radius:8px; '
                            f'padding:0.35rem 0.45rem; display:flex; justify-content:space-between; '
                            f'align-items:center; font-size:0.71rem; font-variant-numeric:tabular-nums; '
                            f'white-space:nowrap; height:38px; overflow:hidden;">'
                            f'<span style="color:{TEXT_MAIN}; font-weight:700;">{gwh_6fy:,.0f} <span style="color:{TEXT_SUB}; font-weight:500;">GWh</span></span>'
                            f'<span style="color:{AMBER}; font-weight:700;">{pk_mw:,.0f} MW</span>'
                            f'<span style="color:{CYAN}; font-weight:700;">{sh_pct:.1f}%</span></div>',
                            unsafe_allow_html=True,
                        )

    # =========================================================================
    # SECTION 2: SINGLE-GOVERNORATE COMPLETE DOSSIER
    # =========================================================================
    selected_gov = st.session_state["selected_gov"]
    profile = fetch_governorate_profile(selected_gov)
    kpis = profile["kpis"]

    st.markdown(
        f"""
        <div style="background:linear-gradient(125deg, #111827 0%, #0F172A 65%, rgba(249,115,22,0.12) 100%);
                    border:1px solid {CARD_BORDER}; border-left:4px solid {ORANGE};
                    border-radius:14px; padding:1.0rem 1.25rem; margin:0.65rem 0 0.95rem 0;
                    display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.75rem;">
            <div>
                <div style="font-size:0.72rem; font-weight:700; letter-spacing:1.1px; color:{ORANGE}; text-transform:uppercase;">
                    SINGLE-GOVERNORATE INTELLIGENCE DOSSIER
                </div>
                <div style="font-size:1.55rem; font-weight:800; color:{TEXT_MAIN}; margin-top:0.1rem;">
                    {selected_gov} Governorate
                    <span style="font-size:0.9rem; font-weight:700; color:{CYAN}; margin-left:0.4rem;">
                        (Combined 6-FY Total: {float(kpis['Combined_Total_TWh']):.3f} TWh · {float(kpis['Combined_Total_GWh']):,.1f} GWh)
                    </span>
                </div>
            </div>
            <div style="display:flex; gap:0.5rem; flex-wrap:wrap;">
                <span style="font-size:0.74rem; font-weight:700; color:{ORANGE}; background:rgba(249,115,22,0.14);
                             border:1px solid rgba(249,115,22,0.4); padding:0.28rem 0.7rem; border-radius:999px;">
                    Actual: FY 2022/23–2024/25
                </span>
                <span style="font-size:0.74rem; font-weight:700; color:{CYAN}; background:rgba(6,182,212,0.14);
                             border:1px solid rgba(6,182,212,0.4); padding:0.28rem 0.7rem; border-radius:999px;">
                    AI Forecast: FY 2025/26–2027/28
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2A. Executive KPI Cards
    _render_governorate_kpis(kpis)

    # =========================================================================
    # SECTION 3: UNIFIED ACTUAL + FORECAST FILTERS & MULTI-GRANULARITY SWITCHER
    # =========================================================================
    st.markdown(
        f"""
        <div style="font-size:0.78rem; font-weight:700; letter-spacing:0.9px; color:{TEXT_SUB};
                    text-transform:uppercase; margin:0.6rem 0 0.35rem 0;">
            Unified Actual + AI Forecast Data Engine
        </div>
        """,
        unsafe_allow_html=True,
    )

    f1, f2, f3 = st.columns([0.46, 0.24, 0.30], gap="medium")
    with f1:
        period_choice = st.segmented_control(
            "Dataset Period",
            options=[
                "All Combined (Actual + Forecast)",
                "Actual Only",
                "AI Forecast Only",
            ],
            default="All Combined (Actual + Forecast)",
            label_visibility="collapsed",
            key="gov_period_filter",
        )
        if not period_choice:
            period_choice = "All Combined (Actual + Forecast)"

    period_key_map = {
        "All Combined (Actual + Forecast)": "all",
        "Actual Only": "actual",
        "AI Forecast Only": "forecast",
    }
    period_api = period_key_map[period_choice]

    # Valid Fiscal Years & Date Bounds for the active Period Type
    if period_api == "actual":
        valid_fys = ["All Fiscal Years"] + FISCAL_YEAR_ORDER[:3]
        min_d, max_d = date(2022, 7, 1), date(2025, 6, 30)
    elif period_api == "forecast":
        valid_fys = ["All Fiscal Years"] + FISCAL_YEAR_ORDER[3:]
        min_d, max_d = date(2025, 7, 1), date(2028, 6, 30)
    else:
        valid_fys = ["All Fiscal Years"] + FISCAL_YEAR_ORDER
        min_d, max_d = date(2022, 7, 1), date(2028, 6, 30)

    with f2:
        fy_choice = st.selectbox(
            "Fiscal Year Filter",
            options=valid_fys,
            index=0,
            label_visibility="collapsed",
            key=f"gov_fy_filter_{period_api}",
        )

    with f3:
        date_range = st.date_input(
            "Date Range",
            value=(min_d, max_d),
            min_value=min_d,
            max_value=max_d,
            label_visibility="collapsed",
            key=f"gov_date_range_{period_api}",
        )

    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start_str = date_range[0].isoformat()
        end_str = date_range[1].isoformat()
    elif isinstance(date_range, (tuple, list)) and len(date_range) == 1:
        start_str = date_range[0].isoformat()
        end_str = max_d.isoformat()
    else:
        start_str = min_d.isoformat()
        end_str = max_d.isoformat()

    # Granularity Switcher + Download Button Row
    g_col, dl_col = st.columns([0.74, 0.26], gap="medium")
    with g_col:
        gran_choice = st.segmented_control(
            "Time Aggregation Granularity",
            options=[
                "Hourly",
                "Daily",
                "Weekly",
                "Yearly & Totals",
            ],
            default="Yearly & Totals",
            label_visibility="collapsed",
            key="gov_granularity_switcher",
        )
        if not gran_choice:
            gran_choice = "Yearly & Totals"

    gran_api_map = {
        "Hourly": "hourly",
        "Daily": "daily",
        "Weekly": "weekly",
        "Yearly & Totals": "yearly",
    }
    gran_api = gran_api_map[gran_choice]

    # Fetch Filtered & Aggregated Data (<20ms cached)
    df_view, summary = fetch_governorate_table(
        governorate=selected_gov,
        granularity=gran_api,
        period=period_api,
        fiscal_year="All" if fy_choice == "All Fiscal Years" else fy_choice,
        start_date=start_str,
        end_date=end_str,
    )

    # Optional fast Regime filter when viewing Hourly data
    if gran_api == "hourly" and not df_view.empty:
        reg_col1, reg_col2 = st.columns([0.55, 0.45])
        with reg_col1:
            regime_filter = st.segmented_control(
                "Hourly Regime Filter",
                options=["All Regimes", "Evening Peak", "Daytime", "Off-Peak"],
                default="All Regimes",
                label_visibility="collapsed",
                key="gov_hourly_regime_filter",
            )
            if regime_filter and regime_filter != "All Regimes":
                df_view = df_view[df_view["Regime"] == regime_filter].copy()
                # Recompute summary for regime slice
                tot_gwh = float(df_view["Consumption_GWh"].sum()) if not df_view.empty else 0.0
                pk_mw = float(df_view["Load_MW"].max()) if not df_view.empty else 0.0
                av_mw = float(df_view["Load_MW"].mean()) if not df_view.empty else 0.0
                summary = {
                    "total_gwh": round(tot_gwh, 2),
                    "total_twh": round(tot_gwh / 1000.0, 3),
                    "peak_mw": round(pk_mw, 2),
                    "avg_mw": round(av_mw, 2),
                    "load_factor_pct": round((av_mw / pk_mw * 100.0) if pk_mw > 0 else 0.0, 2),
                    "actual_gwh": round(float(df_view.loc[df_view["Period_Type"] == "Actual", "Consumption_GWh"].sum()), 2),
                    "forecast_gwh": round(float(df_view.loc[df_view["Period_Type"] == "AI Forecast", "Consumption_GWh"].sum()), 2),
                    "records": int(len(df_view)),
                }
        with reg_col2:
            st.markdown(
                f"<div style='text-align:right; font-size:0.78rem; color:{TEXT_SUB}; padding-top:0.35rem;'>"
                f"Showing <b style='color:{TEXT_MAIN};'>{len(df_view):,}</b> hourly records ({start_str} → {end_str})"
                f"</div>",
                unsafe_allow_html=True,
            )

    # Pinned Download Button aligned cleanly to top right of switcher
    with dl_col:
        csv_bytes = df_view.to_csv(index=False).encode("utf-8") if not df_view.empty else b""
        safe_gov = selected_gov.replace(" ", "_")
        st.download_button(
            label="⬇ Download Governorate Data (CSV)",
            data=csv_bytes,
            file_name=f"EEHC_{safe_gov}_{gran_api}_{period_api}.csv",
            mime="text/csv",
            width="stretch",
            type="primary",
            disabled=df_view.empty,
        )

    # =========================================================================
    # SECTION 4: PINNED GRAND TOTAL / SELECTION SUMMARY STRIP
    # =========================================================================
    st.markdown(
        f"""
        <div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-radius:12px;
                    padding:0.75rem 1.05rem; margin:0.45rem 0 0.75rem 0;
                    display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:0.75rem;
                    font-variant-numeric:tabular-nums;">
            <div>
                <div style="font-size:0.67rem; font-weight:700; color:{TEXT_SUB}; text-transform:uppercase;">Selection Grand Total</div>
                <div style="font-size:1.18rem; font-weight:800; white-space:nowrap; color:{ORANGE};">{summary['total_gwh']:,.2f} GWh</div>
                <div style="font-size:0.73rem; color:{TEXT_SUB};">{summary['total_twh']:.3f} TWh</div>
            </div>
            <div>
                <div style="font-size:0.67rem; font-weight:700; color:{TEXT_SUB}; text-transform:uppercase;">Selection Peak Load</div>
                <div style="font-size:1.18rem; font-weight:800; white-space:nowrap; color:{AMBER};">{summary['peak_mw']:,.2f} MW</div>
                <div style="font-size:0.73rem; color:{TEXT_SUB};">{summary['peak_mw']/1000.0:.3f} GW</div>
            </div>
            <div>
                <div style="font-size:0.67rem; font-weight:700; color:{TEXT_SUB}; text-transform:uppercase;">Average Load / LF</div>
                <div style="font-size:1.18rem; font-weight:800; white-space:nowrap; color:{TEXT_MAIN};">{summary['avg_mw']:,.2f} MW</div>
                <div style="font-size:0.73rem; color:{EMERALD}; font-weight:600;">Load Factor: {summary['load_factor_pct']:.2f}%</div>
            </div>
            <div>
                <div style="font-size:0.67rem; font-weight:700; color:{TEXT_SUB}; text-transform:uppercase;">Actual vs AI Forecast</div>
                <div style="font-size:0.95rem; font-weight:800; color:{TEXT_MAIN}; margin-top:0.12rem;">
                    <span style="color:{ORANGE};">{summary['actual_gwh']:,.1f}</span>
                    <span style="color:{TEXT_SUB};"> / </span>
                    <span style="color:{CYAN};">{summary['forecast_gwh']:,.1f}</span>
                    <span style="font-size:0.72rem; color:{TEXT_SUB};"> GWh</span>
                </div>
                <div style="font-size:0.73rem; color:{TEXT_SUB};">Actual / Forecast Split</div>
            </div>
            <div>
                <div style="font-size:0.67rem; font-weight:700; color:{TEXT_SUB}; text-transform:uppercase;">Active View Scope</div>
                <div style="font-size:1.05rem; font-weight:800; color:{CYAN};">{len(df_view):,} rows</div>
                <div style="font-size:0.73rem; color:{TEXT_SUB};">{gran_api.title()} · {fy_choice}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # =========================================================================
    # SECTION 5: DATA-FIRST MULTI-GRANULARITY TABLE
    # =========================================================================
    if df_view.empty:
        st.warning("No records match the selected Period Type, Fiscal Year, and Date Range. Broaden the filters above.")
        return

    if gran_api == "yearly":
        # Append a pinned GRAND TOTAL / MULTI-YEAR SUMMARY row to the bottom of the Yearly table
        display_df = df_view.copy()
        grand_row = pd.DataFrame(
            [
                {
                    "Fiscal_Year": f"GRAND TOTAL ({len(display_df)} FYs)",
                    "Annual_Total_GWh": summary["total_gwh"],
                    "Annual_Total_TWh": summary["total_twh"],
                    "Annual_Peak_MW": summary["peak_mw"],
                    "Annual_Avg_MW": summary["avg_mw"],
                    "YoY_Growth_Pct": np.nan,
                    "Period_Type": period_choice.replace("All Combined (Actual + Forecast)", "Combined (Actual + Forecast)"),
                }
            ]
        )
        display_df = pd.concat([display_df, grand_row], ignore_index=True)

        st.dataframe(
            display_df,
            width="stretch",
            hide_index=True,
            height=min(360, 48 + len(display_df) * 38),
            column_config={
                "Fiscal_Year": st.column_config.TextColumn("Fiscal Year", width="medium"),
                "Annual_Total_GWh": st.column_config.NumberColumn("Annual Total (GWh)", format="%,.2f"),
                "Annual_Total_TWh": st.column_config.NumberColumn("Annual Total (TWh)", format="%.3f"),
                "Annual_Peak_MW": st.column_config.NumberColumn("Annual Peak (MW)", format="%,.2f"),
                "Annual_Avg_MW": st.column_config.NumberColumn("Annual Avg (MW)", format="%,.2f"),
                "YoY_Growth_Pct": st.column_config.NumberColumn("YoY Growth (%)", format="%+.2f%%"),
                "Period_Type": st.column_config.TextColumn("Period Type", width="medium"),
            },
        )

    elif gran_api == "weekly":
        st.dataframe(
            df_view,
            width="stretch",
            hide_index=True,
            height=460,
            column_config={
                "Year_Week": st.column_config.TextColumn("Year-Week", width="small"),
                "Week_Start": st.column_config.TextColumn("Week Start", width="small"),
                "Week_End": st.column_config.TextColumn("Week End", width="small"),
                "Weekly_Total_GWh": st.column_config.NumberColumn("Weekly Total (GWh)", format="%,.3f"),
                "Weekly_Peak_MW": st.column_config.NumberColumn("Weekly Peak (MW)", format="%,.2f"),
                "Weekly_Avg_MW": st.column_config.NumberColumn("Weekly Avg (MW)", format="%,.2f"),
                "WoW_Growth_Pct": st.column_config.NumberColumn("WoW Growth (%)", format="%+.2f%%"),
                "Period_Type": st.column_config.TextColumn("Period Type", width="small"),
            },
        )

    elif gran_api == "daily":
        st.dataframe(
            df_view,
            width="stretch",
            hide_index=True,
            height=460,
            column_config={
                "Date": st.column_config.TextColumn("Date", width="small"),
                "Day_Type": st.column_config.TextColumn("Day Type", width="small"),
                "Daily_Total_GWh": st.column_config.NumberColumn("Daily Total (GWh)", format="%,.3f"),
                "Daily_Peak_MW": st.column_config.NumberColumn("Daily Peak (MW)", format="%,.2f"),
                "Daily_Avg_MW": st.column_config.NumberColumn("Daily Avg (MW)", format="%,.2f"),
                "Period_Type": st.column_config.TextColumn("Period Type", width="small"),
                "Fiscal_Year": st.column_config.TextColumn("Fiscal Year", width="small"),
            },
        )

    else:  # hourly
        st.dataframe(
            df_view,
            width="stretch",
            hide_index=True,
            height=480,
            column_config={
                "Timestamp": st.column_config.TextColumn("Timestamp (YYYY-MM-DD HH:00)", width="medium"),
                "Period_Type": st.column_config.TextColumn("Period Type", width="small"),
                "Load_MW": st.column_config.NumberColumn("Load (MW)", format="%,.2f"),
                "Consumption_GWh": st.column_config.NumberColumn("Consumption (GWh)", format="%.5f"),
                "Regime": st.column_config.TextColumn("Regime", width="small"),
                "Fiscal_Year": st.column_config.TextColumn("Fiscal Year", width="small"),
            },
        )
