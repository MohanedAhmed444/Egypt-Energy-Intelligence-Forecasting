"""
Page 2 — Egypt Interactive National Grid & Animated Energy Flow Map.
Visualizes live energy generation by source, major power plants, and animated
high-voltage power movement across Egypt's 27 governorates.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from backend.theme import PALETTE, SOURCE_COLORS
from frontend.api_client import fetch_grid_map
from frontend.egypt_grid_map import build_egypt_grid_map_html
from frontend.styles import render_eehc_header, render_kpi_card


def render_grid_map_page():
    render_eehc_header(
        "EGYPT LIVE",
        "ENERGY GRID & FLOW MAP",
        "Interactive simulation of national power generation sources (Gas/CCGT, Hydro, Solar, Wind, Oil) and 500 kV / 220 kV energy movement across all 27 Egyptian governorates.",
        badge="500 kV / 220 kV NATIONAL GRID",
    )

    # Interactive Controls Row
    with st.container():
        c1, c2, c3 = st.columns([1.3, 1.2, 2.0])
        with c1:
            hour = st.slider(
                "Simulation Hour of Day (Egypt Local Time)",
                min_value=0,
                max_value=23,
                value=14,
                format="%02d:00",
                help="Move between 12:00 (Benban Solar peak) and 19:00–21:00 (Evening National Demand peak) to see flows shift!",
            )
        with c2:
            season = st.selectbox(
                "Seasonal Load & Resource Profile",
                [
                    "Summer Peak (Jun–Aug)",
                    "Annual Average",
                    "Spring / Autumn",
                    "Winter (Dec–Feb)",
                ],
                index=0,
            )
        with c3:
            all_sources = ["Gas", "Hydro", "Solar", "Wind", "Oil"]
            selected_sources = st.multiselect(
                "Active Energy Generation Sources",
                options=all_sources,
                default=all_sources,
                help="Toggle individual energy sources to inspect how each source supplies Egyptian governorates.",
            )
            if not selected_sources:
                selected_sources = ["Gas"]

    grid_state = fetch_grid_map(hour=hour, season=season, sources=tuple(selected_sources))
    summary = grid_state["summary"]

    # KPI Row
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card(
            f"National Demand ({grid_state['hour_label']})",
            f"{summary['national_demand_mw'] / 1000:.2f} GW",
            grid_state["period"],
            accent=PALETTE["orange"],
            delta_color=PALETTE["amber"],
        )
    with k2:
        render_kpi_card(
            "Active Grid Dispatch",
            f"{summary['total_dispatch_mw'] / 1000:.2f} GW",
            f"{summary['active_plants']} active stations",
            accent=PALETTE["cyan"],
            delta_color=PALETTE["cyan"],
        )
    with k3:
        render_kpi_card(
            "Live Renewable Output",
            f"{summary['renewable_mw']:,.0f} MW",
            f"{summary['renewable_share_pct']}% clean share (Hydro+Solar+Wind)",
            accent=PALETTE["emerald"],
            delta_color=PALETTE["emerald"],
        )
    with k4:
        render_kpi_card(
            "Active Flow Corridors",
            f"{summary['active_corridors']}",
            "500 kV Spine & 220 kV Feeders",
            accent=PALETTE["teal"],
            delta_color=PALETTE["teal"],
        )
    with k5:
        solar_mw = summary["source_breakdown_mw"].get("Solar", 0.0)
        wind_mw = summary["source_breakdown_mw"].get("Wind", 0.0)
        render_kpi_card(
            "Benban Solar + Red Sea Wind",
            f"{(solar_mw + wind_mw):,.0f} MW",
            f"Solar {solar_mw:,.0f} MW · Wind {wind_mw:,.0f} MW",
            accent=PALETTE["amber"],
            delta_color=PALETTE["amber"],
        )

    st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)

    # Main Animated Map + Side Governorate Inspector
    map_col, side_col = st.columns([2.55, 1.05], gap="medium")
    with map_col:
        map_html = build_egypt_grid_map_html(grid_state, height=670)
        components.html(map_html, height=680, scrolling=False)

    with side_col:
        # Governorate Quick Inspector
        govs_df = pd.DataFrame(grid_state["governorates"]).sort_values("demand_mw", ascending=False)
        chosen_gov = st.selectbox(
            "Inspect Governorate Supply & Corridors",
            options=govs_df["name"].tolist(),
            index=0,
        )
        g_row = govs_df[govs_df["name"] == chosen_gov].iloc[0]
        flows_df = pd.DataFrame(grid_state["flows"])
        in_flows = (
            flows_df[flows_df["to_governorate"] == chosen_gov].sort_values("flow_mw", ascending=False)
            if not flows_df.empty
            else pd.DataFrame()
        )
        srcs_badges = " ".join(
            f"<span style='display:inline-block;padding:2px 8px;margin:2px 3px 2px 0;border-radius:999px;"
            f"font-size:11px;font-weight:700;background:{SOURCE_COLORS.get(s, '#FF6B2B')}28;"
            f"color:{SOURCE_COLORS.get(s, '#FF6B2B')};border:1px solid {SOURCE_COLORS.get(s, '#FF6B2B')};'>{s}</span>"
            for s in (g_row["incoming_sources"] or ["Gas"])
        )
        st.markdown(
            f"""
            <div class="eehc-card" style="margin-top:0.5rem;">
                <div class="eehc-card-title">◉ {chosen_gov} Governorate</div>
                <div style="font-size:0.86rem; color:{PALETTE['text_body']}; line-height:1.6;">
                    <b>Live Load ({grid_state['hour_label']}):</b> <span style="color:{PALETTE['orange']};font-weight:700;">{g_row['demand_mw']:,.1f} MW</span><br/>
                    <b>National Share:</b> {g_row['share_pct']:.2f}% · <b>Pop:</b> {g_row['population']/1e6:.2f}M<br/>
                    <b>Avg Annual Demand:</b> {g_row['annual_gwh']:,.0f} GWh/yr<br/>
                    <b>Incoming Grid Sources:</b><br/>{srcs_badges}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if not in_flows.empty:
            st.dataframe(
                in_flows[["from_plant", "source", "voltage_kv", "flow_mw"]].rename(
                    columns={
                        "from_plant": "Origin Plant",
                        "source": "Source",
                        "voltage_kv": "kV",
                        "flow_mw": "Flow MW",
                    }
                ),
                hide_index=True,
                width="stretch",
                height=320,
            )
