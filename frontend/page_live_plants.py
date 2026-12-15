"""
Executive Page — Live Power Plants & Energy Mix Map + Single-Plant Intelligence Dossier.

Completely separate from `page_grid_map.py` (original "Egypt Live Energy Map" stays 100% intact).
Architecture matches `Governorate Explorer`:
  1. Source Filter Pills (All, Fuel/Thermal Combined, Gas/Thermal, Oil/Mazut, Hydro, Solar, Wind)
     + Live Dispatch Hour (00:00–23:00) & Season Profile controls
  2. Enhanced Category Totals KPI Strip (Fuel/Thermal Combined, Gas, Hydro, Solar, Wind, Fleet Total)
  3. 2-Column Split Layout:
     - Left (60%): Exact dark-neon Egypt-only Leaflet map (56 stations) with bidirectional click-to-select
     - Right (40%): Instant Power Plant Search + Governorate filter + 56-Station Directory Panel
  4. Single-Plant Complete Profile with 4 side-by-side KPI cards,
     Multi-View Telemetry Switcher (24-Hour Dispatch | Seasonal Breakdown | Annual & Fleet Totals),
     and one-click Download Station Telemetry (CSV).
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from backend.theme import PALETTE, SOURCE_COLORS
from frontend.api_client import fetch_live_plants
from frontend.live_plants_map import render_interactive_live_plants_map
from frontend.styles import render_eehc_header

NAVY_BG = "#0B1120"
CARD_BG = "#111827"
CARD_BORDER = "#1E293B"
ORANGE = "#F97316"
CYAN = "#06B6D4"
AMBER = "#F59E0B"
EMERALD = "#10B981"
TEXT_MAIN = "#F8FAFC"
TEXT_SUB = "#94A3B8"

SOURCE_PILL_OPTIONS = [
    ("All", "All Sources"),
    ("Fuel", "🔥 Fuel / Thermal (Gas+Oil)"),
    ("Gas", "🔥 Gas / Thermal"),
    ("Oil", "🛢️ Oil / Mazut"),
    ("Hydro", "💧 Hydroelectric"),
    ("Solar", "☀️ Solar Energy"),
    ("Wind", "🌬️ Wind Energy"),
]


def _hour_regime(h: int) -> str:
    if 18 <= h <= 22:
        return "Evening Peak"
    if 7 <= h <= 17:
        return "Daytime"
    return "Off-Peak"


@st.cache_data(ttl=120, show_spinner=False)
def _build_plant_24h_df(
    plant_h24: tuple[float, ...],
    capacity_mw: float,
    nat_h24: tuple[float, ...],
    active_hour: int,
) -> pd.DataFrame:
    rows = []
    for h in range(24):
        disp = float(plant_h24[h])
        util = round((disp / max(capacity_mw, 1.0)) * 100.0, 1) if capacity_mw > 0 else 0.0
        nat_tot = max(float(nat_h24[h]), 1.0)
        sh = round((disp / nat_tot) * 100.0, 2)
        rows.append(
            {
                "Hour": f"{h:02d}:00",
                "Dispatch_MW": round(disp, 1),
                "Utilization_Pct": util,
                "Grid_Regime": _hour_regime(h),
                "National_Share_Pct": sh,
                "Status": "● Active Hour" if h == active_hour else "",
            }
        )
    return pd.DataFrame(rows)


def _render_category_kpi_strip(live_data: dict[str, Any]):
    """Render 6 clean unindented Category Total KPI cards above the map."""
    src_sum = live_data["source_summary"]
    fuel_comb = live_data["fuel_combined_summary"]
    totals = live_data["totals"]

    gas = src_sum["Gas"]
    hydro = src_sum["Hydro"]
    solar = src_sum["Solar"]
    wind = src_sum["Wind"]

    cards = [
        (
            f"Fuel / Thermal ({fuel_comb['stations']} plants)",
            f"{fuel_comb['dispatch_mw']:,.0f} MW",
            f"Share {fuel_comb['share_pct']:.1f}% · Cap {fuel_comb['installed_mw']:,.0f} MW · {fuel_comb['annual_gwh']/1000:.1f} TWh/yr",
            SOURCE_COLORS["Gas"],
        ),
        (
            f"Gas / Thermal ({gas['plant_count']} plants)",
            f"{gas['dispatch_mw']:,.0f} MW",
            f"Share {gas['share_pct']:.1f}% · Cap {gas['installed_mw']:,.0f} MW · Oil: {src_sum['Oil']['plant_count']} ({src_sum['Oil']['dispatch_mw']:,.0f} MW)",
            ORANGE,
        ),
        (
            f"Hydroelectric ({hydro['plant_count']} dams)",
            f"{hydro['dispatch_mw']:,.0f} MW",
            f"Share {hydro['share_pct']:.1f}% · Cap {hydro['installed_mw']:,.0f} MW · {hydro['annual_gwh']:,.0f} GWh/yr",
            SOURCE_COLORS["Hydro"],
        ),
        (
            f"Solar Energy ({solar['plant_count']} parks)",
            f"{solar['dispatch_mw']:,.0f} MW",
            f"Share {solar['share_pct']:.1f}% · Cap {solar['installed_mw']:,.0f} MW · {solar['annual_gwh']:,.0f} GWh/yr",
            SOURCE_COLORS["Solar"],
        ),
        (
            f"Wind Energy ({wind['plant_count']} hubs)",
            f"{wind['dispatch_mw']:,.0f} MW",
            f"Share {wind['share_pct']:.1f}% · Cap {wind['installed_mw']:,.0f} MW · {wind['annual_gwh']:,.0f} GWh/yr",
            SOURCE_COLORS["Wind"],
        ),
        (
            f"National Fleet ({totals['total_plants']} Stations)",
            f"{totals['total_dispatch_mw'] / 1000:.2f} GW",
            f"Cap {totals['total_installed_mw']/1000:.1f} GW · Util {totals['overall_utilization_pct']:.1f}% · {totals['total_annual_gwh']/1000:.1f} TWh/yr",
            PALETTE["teal"],
        ),
    ]

    card_html = []
    for title, val, sub, accent in cards:
        card_html.append(
            f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {accent}; '
            f'border-radius:12px; padding:0.78rem 0.9rem;">'
            f'<div style="font-size:0.68rem; font-weight:700; letter-spacing:0.65px; color:{TEXT_SUB}; text-transform:uppercase;">{title}</div>'
            f'<div style="font-size:1.38rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; margin:0.18rem 0 0.1rem 0;">{val}</div>'
            f'<div style="font-size:0.71rem; color:{accent}; font-weight:600; font-variant-numeric:tabular-nums;">{sub}</div>'
            f'</div>'
        )

    grid_html = (
        '<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(195px, 1fr)); '
        'gap:0.7rem; margin-bottom:0.85rem;">'
        + "".join(card_html)
        + "</div>"
    )
    st.markdown(grid_html, unsafe_allow_html=True)


def _render_single_plant_kpis(plant: dict[str, Any], hour_label: str, season: str):
    """Render 4 crisp side-by-side KPI cards for the selected power station (zero raw HTML)."""
    col = plant["color"]
    cap = float(plant["capacity_mw"])
    disp = float(plant["dispatch_mw"])
    util = float(plant["utilization_pct"])
    nat_sh = float(plant["share_of_national_pct"])
    cat_sh = float(plant["share_of_category_pct"])
    ann_gwh = float(plant["annual_output_gwh"])
    ann_twh = float(plant["annual_output_twh"])

    html = (
        f'<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:0.85rem; margin-bottom:0.9rem;">'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {col}; border-radius:13px; padding:0.95rem 1.05rem;">'
        f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.35rem;">'
        f'<span style="font-size:0.69rem; font-weight:700; letter-spacing:0.8px; color:{TEXT_SUB}; text-transform:uppercase;">Plant Identity &amp; Location</span>'
        f'<span style="font-size:0.66rem; font-weight:700; color:{col}; background:rgba(255,255,255,0.06); border:1px solid {col}; padding:0.1rem 0.48rem; border-radius:999px; white-space:nowrap;">{plant["source_category"]}</span>'
        f'</div>'
        f'<div style="font-size:1.18rem; font-weight:800; color:{TEXT_MAIN}; margin:0.3rem 0 0.15rem 0; line-height:1.25;">{plant["name"]}</div>'
        f'<div style="font-size:0.78rem; color:{TEXT_SUB};">📍 <b style="color:{TEXT_MAIN};">{plant["governorate"]}</b> Governorate</div>'
        f'</div>'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {ORANGE}; border-radius:13px; padding:0.95rem 1.05rem;">'
        f'<div style="font-size:0.69rem; font-weight:700; letter-spacing:0.8px; color:{TEXT_SUB}; text-transform:uppercase;">Installed Nameplate Capacity</div>'
        f'<div style="font-size:1.68rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; white-space:nowrap; margin:0.25rem 0 0.1rem 0;">'
        f'{cap:,.1f} <span style="font-size:0.88rem; color:{TEXT_SUB}; font-weight:700;">MW</span></div>'
        f'<div style="font-size:0.78rem; color:{TEXT_SUB}; font-variant-numeric:tabular-nums;">'
        f'<b style="color:{ORANGE};">{cat_sh:.2f}%</b> of {plant["source_category"]} fleet</div>'
        f'</div>'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {CYAN}; border-radius:13px; padding:0.95rem 1.05rem;">'
        f'<div style="font-size:0.69rem; font-weight:700; letter-spacing:0.8px; color:{TEXT_SUB}; text-transform:uppercase;">Live Dispatch Output ({hour_label})</div>'
        f'<div style="font-size:1.68rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; white-space:nowrap; margin:0.25rem 0 0.1rem 0;">'
        f'{disp:,.1f} <span style="font-size:0.88rem; color:{TEXT_SUB}; font-weight:700;">MW</span></div>'
        f'<div style="font-size:0.78rem; color:{TEXT_SUB}; font-variant-numeric:tabular-nums;">'
        f'<b style="color:{CYAN};">{nat_sh:.2f}%</b> of national dispatch · {season.split("(")[0].strip()}</div>'
        f'</div>'
        f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-top:3px solid {EMERALD}; border-radius:13px; padding:0.95rem 1.05rem;">'
        f'<div style="font-size:0.69rem; font-weight:700; letter-spacing:0.8px; color:{TEXT_SUB}; text-transform:uppercase;">Utilization &amp; Annual Output</div>'
        f'<div style="font-size:1.68rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; white-space:nowrap; margin:0.25rem 0 0.1rem 0;">'
        f'{util:.1f}% <span style="font-size:0.86rem; color:{EMERALD}; font-weight:700;">LF</span></div>'
        f'<div style="font-size:0.78rem; color:{TEXT_SUB}; font-variant-numeric:tabular-nums;">'
        f'<b style="color:{AMBER};">{ann_gwh:,.1f} GWh/yr</b> ({ann_twh:.2f} TWh · {plant["annual_basis"]})</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_live_plants_page():
    render_eehc_header(
        "LIVE POWER PLANTS",
        "& ENERGY MIX INTELLIGENCE",
        "Real-time telemetry across Egypt's 56 power stations — dark-neon Egypt map synced with instant station search, energy category totals (Fuel/Thermal, Hydro, Solar, Wind), and single-plant dossiers.",
        badge="● LIVE · 56 POWER STATIONS",
    )

    # 1. Interactive Source Filter Pills + Live Dispatch Hour & Season Controls
    st.markdown(
        f'<div style="font-size:0.74rem; font-weight:700; text-transform:uppercase; letter-spacing:0.9px; '
        f'color:{TEXT_SUB}; margin-bottom:0.35rem;">Filter Fleet by Energy Category</div>',
        unsafe_allow_html=True,
    )

    pill_labels = [lbl for _, lbl in SOURCE_PILL_OPTIONS]
    label_to_key = {lbl: k for k, lbl in SOURCE_PILL_OPTIONS}

    f1, f2, f3 = st.columns([2.45, 1.05, 0.95], gap="medium")
    with f1:
        chosen_pill = st.segmented_control(
            "Energy Source Filter",
            options=pill_labels,
            default=pill_labels[0],
            label_visibility="collapsed",
            key="plants_source_filter_pill",
        )
        if not chosen_pill:
            chosen_pill = pill_labels[0]
        source_key = label_to_key.get(chosen_pill, "All")

    with f2:
        hour = st.slider(
            "Live Dispatch Hour (Egypt Time)",
            min_value=0,
            max_value=23,
            value=13,
            format="%02d:00",
            key="plants_dispatch_hour",
            help="Slide between 12:00–14:00 (Benban Solar peak) and 19:00–21:00 (Evening Thermal peak) or toggle 'Live 24h Auto-Tick' on the map.",
        )

    with f3:
        season = st.selectbox(
            "Season Profile",
            [
                "Summer Peak (Jun–Aug)",
                "Annual Average",
                "Spring / Autumn",
                "Winter (Dec–Feb)",
            ],
            index=0,
            key="plants_season_profile",
        )

    live_data = fetch_live_plants(hour=hour, season=season, source=source_key)
    all_plants = live_data["plants"]
    plant_by_name = {p["name"]: p for p in all_plants}
    visible_plants = sorted(
        [p for p in all_plants if p["visible"]],
        key=lambda x: (-x["capacity_mw"], -x["dispatch_mw"]),
    )
    all_plant_names_sorted = [
        p["name"] for p in sorted(all_plants, key=lambda x: (-x["capacity_mw"], x["name"]))
    ]

    # Synchronize active selected power station in session state
    if (
        "selected_plant" not in st.session_state
        or st.session_state["selected_plant"] not in plant_by_name
    ):
        st.session_state["selected_plant"] = (
            visible_plants[0]["name"] if visible_plants else all_plant_names_sorted[0]
        )
    if "_last_plant_map_click" not in st.session_state:
        st.session_state["_last_plant_map_click"] = None

    # 2. Enhanced Category Totals KPI Strip above the map
    _render_category_kpi_strip(live_data)

    # =========================================================================
    # SECTION 3: 2-COLUMN SPLIT LAYOUT (60% DARK MAP | 40% SEARCH & DIRECTORY)
    # =========================================================================
    col_map, col_dir = st.columns([0.60, 0.40], gap="medium")

    with col_map:
        clicked_from_map = render_interactive_live_plants_map(
            live_data,
            height=620,
            selected_plant=st.session_state["selected_plant"],
            key="live_plants_interactive_map",
        )
        if clicked_from_map and clicked_from_map in plant_by_name:
            if clicked_from_map != st.session_state["_last_plant_map_click"]:
                st.session_state["_last_plant_map_click"] = clicked_from_map
                if clicked_from_map != st.session_state["selected_plant"]:
                    st.session_state["selected_plant"] = clicked_from_map
                    st.rerun()

    with col_dir:
        # Active Category Total Header above Directory
        cat_lookup = {r["key"]: r for r in live_data["category_totals"]}
        active_cat = cat_lookup.get(source_key, cat_lookup["All"])
        cat_col = active_cat["color"]
        st.markdown(
            f'<div style="background:{CARD_BG}; border:1px solid {CARD_BORDER}; border-left:4px solid {cat_col}; '
            f'border-radius:11px; padding:0.62rem 0.85rem; margin-bottom:0.55rem;">'
            f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem;">'
            f'<span style="font-size:0.86rem; font-weight:800; color:{TEXT_MAIN};">{active_cat["category"].replace("↳ ", "")}</span>'
            f'<span style="font-size:0.71rem; font-weight:700; color:{cat_col}; background:rgba(255,255,255,0.05); '
            f'border:1px solid {cat_col}; padding:0.1rem 0.5rem; border-radius:999px;">{active_cat["stations"]} Stations</span>'
            f'</div>'
            f'<div style="display:flex; justify-content:space-between; font-size:0.74rem; color:{TEXT_SUB}; '
            f'font-variant-numeric:tabular-nums; margin-top:0.25rem; flex-wrap:wrap; gap:0.35rem;">'
            f'<span>Cap: <b style="color:{TEXT_MAIN};">{active_cat["installed_mw"]:,.0f} MW</b></span>'
            f'<span>Live: <b style="color:{cat_col};">{active_cat["dispatch_mw"]:,.0f} MW</b></span>'
            f'<span>Share: <b style="color:{CYAN};">{active_cat["share_pct"]:.1f}%</b></span>'
            f'<span>Annual: <b style="color:{AMBER};">{active_cat["annual_gwh"]:,.0f} GWh</b></span>'
            f'</div></div>',
            unsafe_allow_html=True,
        )

        # Search + Governorate Filter Row
        s_col1, s_col2 = st.columns([0.60, 0.40], gap="small")
        with s_col1:
            search_q = st.text_input(
                "Search Power Plants",
                placeholder="🔍 Search station (Benban, Burullus, High Dam...)",
                label_visibility="collapsed",
                key="plants_dir_search",
            )
        with s_col2:
            gov_options = ["All Governorates"] + sorted({p["governorate"] for p in visible_plants})
            gov_filter = st.selectbox(
                "Filter by Governorate",
                options=gov_options,
                index=0,
                label_visibility="collapsed",
                key="plants_dir_gov_filter",
            )

        # Synchronized Quick-Select Station Dropdown (state synced BEFORE widget instantiation)
        if st.session_state.get("plant_quick_dropdown") != st.session_state["selected_plant"]:
            st.session_state["plant_quick_dropdown"] = st.session_state["selected_plant"]

        def _on_plant_dropdown_change():
            st.session_state["selected_plant"] = st.session_state["plant_quick_dropdown"]

        st.selectbox(
            "Quick Select Power Station",
            options=all_plant_names_sorted,
            label_visibility="collapsed",
            key="plant_quick_dropdown",
            on_change=_on_plant_dropdown_change,
        )

        # Filter directory stations
        dir_list = visible_plants
        if gov_filter != "All Governorates":
            dir_list = [p for p in dir_list if p["governorate"] == gov_filter]
        if search_q.strip():
            q = search_q.strip().lower()
            dir_list = [
                p
                for p in dir_list
                if q in p["name"].lower()
                or q in p["governorate"].lower()
                or q in p["source_category"].lower()
                or q in p["fuel"].lower()
            ]

        st.markdown(
            f'<div style="display:flex; justify-content:space-between; font-size:0.70rem; font-weight:700; '
            f'color:{TEXT_SUB}; text-transform:uppercase; letter-spacing:0.65px; '
            f'padding:0.15rem 0.3rem 0.3rem 0.3rem; border-bottom:1px solid {CARD_BORDER};">'
            f'<span>Power Stations ({len(dir_list)}/{len(visible_plants)})</span>'
            f'<span>Source · Gov · Cap / Live MW</span></div>',
            unsafe_allow_html=True,
        )

        def _select_plant_cb(plant_name: str):
            st.session_state["selected_plant"] = plant_name
            st.session_state["plant_quick_dropdown"] = plant_name

        with st.container(height=405, border=False):
            if not dir_list:
                st.info("No power stations matched your filter. Clear search or switch Energy Source.")
            else:
                for p in dir_list:
                    pname = p["name"]
                    is_active = pname == st.session_state["selected_plant"]
                    pcol = p["color"]
                    b1, b2 = st.columns([0.48, 0.52], gap="small")
                    with b1:
                        btn_lbl = f"● {pname}" if is_active else pname
                        st.button(
                            btn_lbl,
                            key=f"plant_btn_{pname}",
                            width="stretch",
                            type="primary" if is_active else "secondary",
                            on_click=_select_plant_cb,
                            args=(pname,),
                        )
                    with b2:
                        border_col = pcol if is_active else CARD_BORDER
                        bg_col = "rgba(249,115,22,0.12)" if is_active else CARD_BG
                        st.markdown(
                            f'<div style="background:{bg_col}; border:1px solid {border_col}; border-radius:8px; '
                            f'padding:0.22rem 0.48rem; height:38px; display:flex; flex-direction:column; '
                            f'justify-content:center; font-variant-numeric:tabular-nums; overflow:hidden;">'
                            f'<div style="display:flex; justify-content:space-between; font-size:0.68rem; white-space:nowrap;">'
                            f'<span style="color:{pcol}; font-weight:700;">● {p["fuel"]}</span>'
                            f'<span style="color:{TEXT_SUB};">{p["governorate"]}</span>'
                            f'</div>'
                            f'<div style="display:flex; justify-content:space-between; font-size:0.71rem; white-space:nowrap;">'
                            f'<span style="color:{TEXT_MAIN}; font-weight:700;">{p["capacity_mw"]:,.0f} MW</span>'
                            f'<span style="color:{CYAN}; font-weight:700;">⚡ {p["dispatch_mw"]:,.0f} MW</span>'
                            f'</div></div>',
                            unsafe_allow_html=True,
                        )

    # =========================================================================
    # SECTION 4: SINGLE-PLANT COMPLETE PROFILE
    # =========================================================================
    active_plant = plant_by_name[st.session_state["selected_plant"]]
    pcol = active_plant["color"]

    st.markdown(
        f'<div style="background:linear-gradient(125deg, #111827 0%, #0F172A 65%, rgba(249,115,22,0.12) 100%); '
        f'border:1px solid {CARD_BORDER}; border-left:4px solid {pcol}; border-radius:14px; '
        f'padding:0.95rem 1.2rem; margin:0.5rem 0 0.85rem 0; display:flex; justify-content:space-between; '
        f'align-items:center; flex-wrap:wrap; gap:0.7rem;">'
        f'<div>'
        f'<div style="font-size:0.71rem; font-weight:700; letter-spacing:1.05px; color:{pcol}; text-transform:uppercase;">'
        f'SINGLE-PLANT INTELLIGENCE DOSSIER</div>'
        f'<div style="font-size:1.45rem; font-weight:800; color:{TEXT_MAIN}; margin-top:0.12rem;">'
        f'⚡ {active_plant["name"]} '
        f'<span style="font-size:0.86rem; font-weight:700; color:{TEXT_SUB};">({active_plant["governorate"]} · {active_plant["source_category"]})</span>'
        f'</div>'
        f'<div style="font-size:0.78rem; color:{TEXT_SUB}; margin-top:0.18rem;">{active_plant["highlight"]}</div>'
        f'</div>'
        f'<div style="display:flex; gap:0.45rem; flex-wrap:wrap;">'
        f'<span style="font-size:0.73rem; font-weight:700; color:{TEXT_MAIN}; background:#0B1120; '
        f'border:1px solid {CARD_BORDER}; padding:0.28rem 0.7rem; border-radius:999px;">{active_plant["fuel_consumption"]}</span>'
        f'<span style="font-size:0.73rem; font-weight:700; color:{CYAN}; background:rgba(6,182,212,0.12); '
        f'border:1px solid rgba(6,182,212,0.4); padding:0.28rem 0.7rem; border-radius:999px;">Coords: {active_plant["lat"]:.3f}°N, {active_plant["lon"]:.3f}°E</span>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    # 5A. 4 Side-by-Side Executive KPI Cards
    _render_single_plant_kpis(active_plant, live_data["hour_label"], season)

    # 5B. Multi-View Plant Telemetry Switcher + Download CSV Button
    sw_col, dl_col = st.columns([0.72, 0.28], gap="medium")
    with sw_col:
        telemetry_view = st.segmented_control(
            "Plant Telemetry View",
            options=[
                "24-Hour Dispatch (00:00 – 23:00)",
                "Seasonal Breakdown",
                "Annual & Fleet Totals",
            ],
            default="24-Hour Dispatch (00:00 – 23:00)",
            label_visibility="collapsed",
            key="plant_telemetry_switcher",
        )
        if not telemetry_view:
            telemetry_view = "24-Hour Dispatch (00:00 – 23:00)"

    if telemetry_view == "24-Hour Dispatch (00:00 – 23:00)":
        export_df = _build_plant_24h_df(
            tuple(active_plant["hourly_dispatch_24h"]),
            float(active_plant["capacity_mw"]),
            tuple(live_data["hourly_totals_24h"]),
            int(hour),
        )
        file_suffix = "24h_dispatch"
    elif telemetry_view == "Seasonal Breakdown":
        export_df = pd.DataFrame(active_plant["seasonal_breakdown"]).rename(
            columns={
                "season": "Season Profile",
                "days": "Days",
                "peak_mw": "Peak Dispatch (MW)",
                "avg_mw": "Avg Dispatch (MW)",
                "utilization_pct": "Avg Utilization (%)",
                "seasonal_gwh": "Seasonal Gen (GWh)",
            }
        )
        file_suffix = "seasonal"
    else:
        src_s = live_data["source_summary"][active_plant["fuel"]]
        fuel_c = live_data["fuel_combined_summary"]
        nat_t = live_data["totals"]
        rows = [
            {
                "Scope": f"Selected Station: {active_plant['name']}",
                "Stations": 1,
                "Installed_MW": active_plant["capacity_mw"],
                "Live_Dispatch_MW": active_plant["dispatch_mw"],
                "Utilization_Pct": active_plant["utilization_pct"],
                "Annual_Gen_GWh": active_plant["annual_output_gwh"],
                "Annual_Gen_TWh": active_plant["annual_output_twh"],
                "Share_of_National_Annual_Pct": round(
                    (active_plant["annual_output_gwh"] / max(nat_t["total_annual_gwh"], 1.0)) * 100.0, 2
                ),
            },
            {
                "Scope": f"Parent Source Category: {src_s['label']}",
                "Stations": src_s["plant_count"],
                "Installed_MW": src_s["installed_mw"],
                "Live_Dispatch_MW": src_s["dispatch_mw"],
                "Utilization_Pct": src_s["utilization_pct"],
                "Annual_Gen_GWh": src_s["annual_gwh"],
                "Annual_Gen_TWh": round(src_s["annual_gwh"] / 1000.0, 2),
                "Share_of_National_Annual_Pct": round(
                    (src_s["annual_gwh"] / max(nat_t["total_annual_gwh"], 1.0)) * 100.0, 2
                ),
            },
        ]
        if active_plant["fuel"] in ("Gas", "Oil"):
            rows.append(
                {
                    "Scope": "Combined Thermal Subtotal: Fuel / Thermal (Gas + Oil)",
                    "Stations": fuel_c["stations"],
                    "Installed_MW": fuel_c["installed_mw"],
                    "Live_Dispatch_MW": fuel_c["dispatch_mw"],
                    "Utilization_Pct": fuel_c["utilization_pct"],
                    "Annual_Gen_GWh": fuel_c["annual_gwh"],
                    "Annual_Gen_TWh": round(fuel_c["annual_gwh"] / 1000.0, 2),
                    "Share_of_National_Annual_Pct": round(
                        (fuel_c["annual_gwh"] / max(nat_t["total_annual_gwh"], 1.0)) * 100.0, 2
                    ),
                }
            )
        rows.append(
            {
                "Scope": f"National Fleet Grand Total ({nat_t['total_plants']} Power Stations)",
                "Stations": nat_t["total_plants"],
                "Installed_MW": nat_t["total_installed_mw"],
                "Live_Dispatch_MW": nat_t["total_dispatch_mw"],
                "Utilization_Pct": nat_t["overall_utilization_pct"],
                "Annual_Gen_GWh": nat_t["total_annual_gwh"],
                "Annual_Gen_TWh": round(nat_t["total_annual_gwh"] / 1000.0, 2),
                "Share_of_National_Annual_Pct": 100.0,
            }
        )
        export_df = pd.DataFrame(rows)
        file_suffix = "annual_fleet_totals"

    with dl_col:
        safe_name = active_plant["name"].replace(" ", "_").replace("/", "_")
        st.download_button(
            label="⬇ Download Station Telemetry (CSV)",
            data=export_df.to_csv(index=False).encode("utf-8"),
            file_name=f"EEHC_{safe_name}_{file_suffix}.csv",
            mime="text/csv",
            width="stretch",
            type="primary",
        )

    # Render active telemetry table
    if telemetry_view == "24-Hour Dispatch (00:00 – 23:00)":
        st.dataframe(
            export_df,
            width="stretch",
            hide_index=True,
            height=420,
            column_config={
                "Hour": st.column_config.TextColumn("Hour (Egypt Time)", width="small"),
                "Dispatch_MW": st.column_config.NumberColumn("Live Dispatch (MW)", format="%,.1f"),
                "Utilization_Pct": st.column_config.NumberColumn("Utilization (%)", format="%.1f%%"),
                "Grid_Regime": st.column_config.TextColumn("Grid Regime", width="medium"),
                "National_Share_Pct": st.column_config.NumberColumn("National Share (%)", format="%.2f%%"),
                "Status": st.column_config.TextColumn("Active Hour", width="small"),
            },
        )
    elif telemetry_view == "Seasonal Breakdown":
        st.dataframe(
            export_df,
            width="stretch",
            hide_index=True,
            height=210,
            column_config={
                "Season Profile": st.column_config.TextColumn("Season Profile", width="large"),
                "Days": st.column_config.NumberColumn("Days", format="%d"),
                "Peak Dispatch (MW)": st.column_config.NumberColumn("Peak Dispatch (MW)", format="%,.1f"),
                "Avg Dispatch (MW)": st.column_config.NumberColumn("Avg Dispatch (MW)", format="%,.1f"),
                "Avg Utilization (%)": st.column_config.NumberColumn("Avg Utilization (%)", format="%.1f%%"),
                "Seasonal Gen (GWh)": st.column_config.NumberColumn("Seasonal Gen (GWh)", format="%,.1f"),
            },
        )
    else:
        st.dataframe(
            export_df,
            width="stretch",
            hide_index=True,
            height=215,
            column_config={
                "Scope": st.column_config.TextColumn("Station / Category / Fleet Scope", width="large"),
                "Stations": st.column_config.NumberColumn("Stations", format="%d"),
                "Installed_MW": st.column_config.NumberColumn("Installed (MW)", format="%,.1f"),
                "Live_Dispatch_MW": st.column_config.NumberColumn(f"Live ({live_data['hour_label']} MW)", format="%,.1f"),
                "Utilization_Pct": st.column_config.NumberColumn("Utilization (%)", format="%.1f%%"),
                "Annual_Gen_GWh": st.column_config.NumberColumn("Annual Gen (GWh)", format="%,.1f"),
                "Annual_Gen_TWh": st.column_config.NumberColumn("Annual Gen (TWh)", format="%.2f"),
                "Share_of_National_Annual_Pct": st.column_config.NumberColumn("National Annual Share (%)", format="%.2f%%"),
            },
        )
