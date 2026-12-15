"""
Page 1 — Executive Home: Live Command Center & Bento Grid.

Modern executive landing page (Palantir / GridStatus / Vercel aesthetic):
  1. Split Hero Section (55% Command Headline + Action CTAs | 45% Live National Grid Pulse card)
  2. 4-Card Interactive Bento Grid (direct navigation to core platform modules)
  3. Compact 6-Card Executive KPI Strip
  4. Sleek 2-Column Direct Launch — Official BI Dashboards Bar + Minimal Footer
  5. 100% English-only labels and zero-indentation HTML guardrail
"""

from __future__ import annotations

import textwrap
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import streamlit as st

from backend.theme import PALETTE, TABLEAU_URL, get_model_metrics
from frontend.api_client import fetch_dashboard_section, fetch_grid_map
from frontend.styles import POWERBI_SVG, TABLEAU_SVG, get_logo_b64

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

EFFECTIVE_CAPACITY_GW = 29.35


def _render_html(markup: str) -> None:
    """Render HTML cleanly with zero leading indentation and zero blank lines."""
    clean_lines = [line.strip() for line in textwrap.dedent(markup).splitlines() if line.strip()]
    st.markdown(" ".join(clean_lines), unsafe_allow_html=True)


def _navigate_to(target_page: str) -> None:
    """Callback executed before sidebar radio instantiation to switch active page cleanly."""
    st.session_state["nav_page"] = target_page


def _current_cairo_time() -> tuple[int, str, str]:
    """Return (hour_24, 'HH:00 EET', season_profile) for Africa/Cairo."""
    try:
        now_cairo = datetime.now(ZoneInfo("Africa/Cairo"))
    except Exception:
        now_cairo = datetime.now(timezone(timedelta(hours=2)))
    hour = int(now_cairo.hour)
    month = int(now_cairo.month)
    if month in (6, 7, 8):
        season = "Summer Peak (Jun–Aug)"
    elif month in (12, 1, 2):
        season = "Winter (Dec–Feb)"
    else:
        season = "Spring / Autumn"
    return hour, f"{hour:02d}:00 EET", season


def _inject_home_styles() -> None:
    _render_html(
        f"""
        <style>
        @keyframes eehcPulseDot {{
            0% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }}
            70% {{ box-shadow: 0 0 0 8px rgba(16, 185, 129, 0); }}
            100% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }}
        }}
        .cmd-hero-left {{
            background: radial-gradient(circle at 12% 18%, rgba(249, 115, 22, 0.14) 0%, rgba(11, 17, 32, 0.96) 52%),
                        radial-gradient(circle at 88% 82%, rgba(6, 182, 212, 0.10) 0%, #0B1120 65%);
            border: 1px solid {CARD_BORDER};
            border-radius: 16px;
            padding: 1.45rem 1.6rem 1.35rem 1.6rem;
            margin-bottom: 0.75rem;
        }}
        .cmd-status-pill {{
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.70rem;
            font-weight: 800;
            letter-spacing: 0.95px;
            color: {EMERALD};
            background: rgba(16, 185, 129, 0.10);
            border: 1px solid rgba(16, 185, 129, 0.38);
            border-radius: 999px;
            padding: 0.28rem 0.78rem;
            text-transform: uppercase;
            white-space: nowrap;
        }}
        .cmd-status-dot {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: {EMERALD};
            animation: eehcPulseDot 2.1s infinite;
            display: inline-block;
        }}
        .cmd-title {{
            font-size: clamp(1.75rem, 2.55vw, 2.35rem);
            font-weight: 900;
            letter-spacing: -0.025em;
            line-height: 1.12;
            margin: 0.85rem 0 0.55rem 0;
            background: linear-gradient(92deg, #FFFFFF 0%, #F8FAFC 42%, #F97316 82%, #38BDF8 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .cmd-sub {{
            font-size: 0.92rem;
            color: {TEXT_SUB};
            line-height: 1.5;
            margin: 0;
        }}
        .pulse-card {{
            background: linear-gradient(145deg, #111827 0%, #0F172A 100%);
            border: 1px solid rgba(249, 115, 22, 0.35);
            border-radius: 16px;
            padding: 1.3rem 1.45rem;
            box-shadow: 0 12px 32px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.04);
            height: 100%;
        }}
        .bento-card {{
            background: {CARD_BG};
            border: 1px solid {CARD_BORDER};
            border-radius: 14px;
            padding: 1.05rem 1.1rem 0.95rem 1.1rem;
            margin-bottom: 0.5rem;
            transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
            min-height: 128px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}
        .bento-card:hover {{
            border-color: var(--bento-accent, {ORANGE});
            transform: translateY(-2px);
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.38);
        }}
        .home-kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 0.72rem;
            margin: 0.25rem 0 1.05rem 0;
        }}
        .home-kpi-card {{
            background: {CARD_BG};
            border: 1px solid {CARD_BORDER};
            border-top: 2px solid var(--kpi-accent, {ORANGE});
            border-radius: 12px;
            padding: 0.82rem 0.92rem;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 98px;
            min-width: 0;
        }}
        .bi-strip-card {{
            background: linear-gradient(135deg, #111827 0%, #0F172A 100%);
            border: 1px solid {CARD_BORDER};
            border-radius: 14px;
            padding: 0.95rem 1.15rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.75rem;
            text-decoration: none !important;
            transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
            min-height: 82px;
        }}
        .bi-strip-tab {{
            border-color: rgba(249, 115, 22, 0.42);
        }}
        .bi-strip-tab:hover {{
            border-color: {ORANGE};
            transform: translateY(-2px);
            box-shadow: 0 10px 26px rgba(249, 115, 22, 0.18);
        }}
        .bi-strip-pbi {{
            border-color: rgba(6, 182, 212, 0.35);
            margin-bottom: 0.45rem;
        }}
        .bi-strip-pbi:hover {{
            border-color: {CYAN};
            box-shadow: 0 8px 22px rgba(6, 182, 212, 0.14);
        }}
        </style>
        """
    )


def render_home_page():
    _inject_home_styles()

    # Fetch live Egypt grid pulse for current Cairo hour + overview headline KPIs
    cairo_hour, cairo_clock, current_season = _current_cairo_time()
    grid_state = fetch_grid_map(
        hour=cairo_hour,
        season=current_season,
        sources=("Gas", "Hydro", "Solar", "Wind", "Oil"),
    )
    ov = fetch_dashboard_section("overview")
    kpis = ov["kpis"]
    summary = grid_state["summary"]

    load_gw = round(float(summary["national_demand_mw"]) / 1000.0, 2)
    renewable_mw = float(summary["renewable_mw"])
    reserve_pct = round(((EFFECTIVE_CAPACITY_GW - load_gw) / EFFECTIVE_CAPACITY_GW) * 100.0, 1)
    cap_util_pct = min(100.0, round((load_gw / EFFECTIVE_CAPACITY_GW) * 100.0, 1))

    if 18 <= cairo_hour <= 22:
        regime_label = "Evening Peak 18:00–22:00"
        regime_col = ORANGE
        status_label = "Peak Alert"
        status_col = AMBER
    elif cairo_hour <= 6:
        regime_label = "Off-Peak"
        regime_col = CYAN
        status_label = "Healthy Reserve"
        status_col = EMERALD
    else:
        regime_label = "Daytime Load"
        regime_col = CYAN
        status_label = "Healthy Reserve" if reserve_pct >= 12.0 else "Peak Alert"
        status_col = EMERALD if reserve_pct >= 12.0 else AMBER

    # =========================================================================
    # 1. MODERN SPLIT HERO SECTION (55% COMMAND HEADLINE | 45% LIVE GRID PULSE)
    # =========================================================================
    hero_left, hero_right = st.columns([0.55, 0.45], gap="medium")

    with hero_left:
        logo_b64 = get_logo_b64()
        logo_html = (
            f'<img src="data:image/png;base64,{logo_b64}" alt="EEHC Logo" '
            f'style="height:34px; width:auto; border-radius:7px; border:1px solid {CARD_BORDER};" />'
            if logo_b64
            else ""
        )
        _render_html(
            f"""
            <div class="cmd-hero-left">
                <div style="display:flex; align-items:center; gap:0.75rem; flex-wrap:wrap;">
                    {logo_html}
                    <span class="cmd-status-pill">
                        <span class="cmd-status-dot"></span>
                        NATIONAL GRID INTELLIGENCE · FY 2022/23 – FY 2027/28
                    </span>
                </div>
                <h1 class="cmd-title">Egypt Energy Intelligence &amp; Forecasting</h1>
                <p class="cmd-sub">
                    Unified Egyptian electricity grid analytics, live 500/220 kV dispatch simulation,
                    and XGBoost demand forecasting across 27 governorates.
                </p>
            </div>
            """
        )

        cta1, cta2 = st.columns(2, gap="small")
        with cta1:
            st.button(
                "Explore 27 Governorates →",
                key="hero_cta_gov_explorer",
                type="primary",
                width="stretch",
                on_click=_navigate_to,
                args=("Governorate Explorer",),
            )
        with cta2:
            st.button(
                "Run XGBoost Forecast",
                key="hero_cta_ml_studio",
                type="secondary",
                width="stretch",
                on_click=_navigate_to,
                args=("ML Forecasting Studio (XGBoost)",),
            )

    with hero_right:
        _render_html(
            f"""
            <div class="pulse-card">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.85rem;">
                    <div style="display:flex; align-items:center; gap:0.45rem;">
                        <span class="cmd-status-dot"></span>
                        <span style="font-size:0.74rem; font-weight:800; letter-spacing:1.0px; color:{TEXT_MAIN}; text-transform:uppercase;">
                            LIVE NATIONAL GRID PULSE
                        </span>
                    </div>
                    <div style="display:flex; align-items:center; gap:0.45rem; flex-wrap:wrap;">
                        <span style="font-size:0.73rem; font-weight:700; color:{TEXT_MAIN}; background:#0B1120; border:1px solid {CARD_BORDER}; padding:0.18rem 0.58rem; border-radius:999px; font-variant-numeric:tabular-nums;">
                            {cairo_clock}
                        </span>
                        <span style="font-size:0.70rem; font-weight:700; color:{regime_col}; background:rgba(6,182,212,0.10); border:1px solid {regime_col}; padding:0.18rem 0.58rem; border-radius:999px;">
                            {regime_label}
                        </span>
                    </div>
                </div>
                <div style="display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.75rem;">
                    <div>
                        <div style="font-size:0.70rem; font-weight:700; letter-spacing:0.8px; color:{TEXT_SUB}; text-transform:uppercase;">
                            Current National Load vs. Effective Capacity
                        </div>
                        <div style="font-size:2.15rem; font-weight:900; color:{TEXT_MAIN}; line-height:1.1; font-variant-numeric:tabular-nums; margin-top:0.18rem;">
                            {load_gw:.2f} <span style="font-size:1.05rem; color:{ORANGE}; font-weight:800;">GW</span>
                            <span style="font-size:0.92rem; color:{TEXT_SUB}; font-weight:600;"> / {EFFECTIVE_CAPACITY_GW:.2f} GW</span>
                        </div>
                    </div>
                    <span style="font-size:0.74rem; font-weight:800; color:{status_col}; background:rgba(16,185,129,0.12); border:1px solid {status_col}; padding:0.28rem 0.72rem; border-radius:999px; white-space:nowrap;">
                        ● {status_label} (+{reserve_pct:.1f}%)
                    </span>
                </div>
                <div style="margin-bottom:0.9rem;">
                    <div style="display:flex; justify-content:space-between; font-size:0.72rem; color:{TEXT_SUB}; margin-bottom:0.32rem; font-variant-numeric:tabular-nums;">
                        <span>National Generation Mix</span>
                        <span><b style="color:{ORANGE};">88.35% Thermal &amp; Gas</b> · <b style="color:{CYAN};">11.65% Clean Renewable</b></span>
                    </div>
                    <div style="display:flex; width:100%; height:10px; border-radius:999px; overflow:hidden; background:#0B1120; border:1px solid {CARD_BORDER};">
                        <div style="width:88.35%; background:linear-gradient(90deg, #EA580C 0%, #F97316 100%);"></div>
                        <div style="width:11.65%; background:linear-gradient(90deg, #06B6D4 0%, #10B981 100%);"></div>
                    </div>
                </div>
                <div style="display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:0.55rem; padding-top:0.7rem; border-top:1px solid {CARD_BORDER}; font-variant-numeric:tabular-nums;">
                    <div>
                        <div style="font-size:0.65rem; color:{TEXT_SUB}; text-transform:uppercase; font-weight:700;">Clean Output</div>
                        <div style="font-size:0.92rem; color:{EMERALD}; font-weight:800;">{renewable_mw:,.0f} MW</div>
                    </div>
                    <div>
                        <div style="font-size:0.65rem; color:{TEXT_SUB}; text-transform:uppercase; font-weight:700;">Grid Utilization</div>
                        <div style="font-size:0.92rem; color:{CYAN}; font-weight:800;">{cap_util_pct:.1f}%</div>
                    </div>
                    <div>
                        <div style="font-size:0.65rem; color:{TEXT_SUB}; text-transform:uppercase; font-weight:700;">Active Corridors</div>
                        <div style="font-size:0.92rem; color:{EMERALD}; font-weight:800;">{summary['active_corridors']} Lines</div>
                    </div>
                </div>
            </div>
            """
        )

    # =========================================================================
    # 2. 4-CARD INTERACTIVE BENTO GRID (CORE PLATFORM MODULES)
    # =========================================================================
    _render_html(
        f"""
        <div style="font-size:0.73rem; font-weight:800; letter-spacing:1.0px; color:{TEXT_SUB}; text-transform:uppercase; margin:0.95rem 0 0.45rem 0;">
            Core Platform Modules
        </div>
        """
    )

    bento_modules = [
        {
            "title": "Governorate Explorer",
            "badge": "27 Governorates",
            "desc": "Unified Actual & AI Forecast lookup across Hourly, Daily, Weekly & Yearly horizons.",
            "target": "Governorate Explorer",
            "cta": "Open Explorer →",
            "accent": ORANGE,
            "icon": "🗺️",
        },
        {
            "title": "Egypt Live Energy Map",
            "badge": "500 / 220 kV Grid",
            "desc": "Interactive inter-governorate transmission corridors and live load flow inspector.",
            "target": "Egypt Live Energy Map",
            "cta": "Open Grid Map →",
            "accent": CYAN,
            "icon": "⚡",
        },
        {
            "title": "Live Power Plants Map",
            "badge": "56 Power Stations",
            "desc": "Custom SVG generation fleet map & individual station telemetry across 5 energy sources.",
            "target": "Live Power Plants & Energy Mix Map",
            "cta": "Open Plants Map →",
            "accent": EMERALD,
            "icon": "🏭",
        },
        {
            "title": "ML Forecasting Studio",
            "badge": f"{get_model_metrics()['mape_label']} MAPE",
            "desc": "On-demand FastAPI + XGBoost hourly demand engine and What-If stress simulator.",
            "target": "ML Forecasting Studio (XGBoost)",
            "cta": "Open ML Studio →",
            "accent": VIOLET,
            "icon": "🤖",
        },
    ]

    b_cols = st.columns(4, gap="medium")
    for idx, mod in enumerate(bento_modules):
        with b_cols[idx]:
            _render_html(
                f"""
                <div class="bento-card" style="--bento-accent:{mod['accent']}; border-top:2px solid {mod['accent']};">
                    <div>
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem; margin-bottom:0.55rem;">
                            <span style="font-size:1.05rem;">{mod['icon']}</span>
                            <span style="font-size:0.68rem; font-weight:800; color:{mod['accent']}; background:rgba(255,255,255,0.04); border:1px solid {mod['accent']}; padding:0.15rem 0.52rem; border-radius:999px; white-space:nowrap;">
                                {mod['badge']}
                            </span>
                        </div>
                        <div style="font-size:0.98rem; font-weight:800; color:{TEXT_MAIN}; margin-bottom:0.28rem;">
                            {mod['title']}
                        </div>
                        <div style="font-size:0.79rem; color:{TEXT_SUB}; line-height:1.45;">
                            {mod['desc']}
                        </div>
                    </div>
                </div>
                """
            )
            st.button(
                mod["cta"],
                key=f"bento_nav_{idx}",
                width="stretch",
                on_click=_navigate_to,
                args=(mod["target"],),
            )

    # =========================================================================
    # 3. COMPACT 6-CARD EXECUTIVE KPI STRIP
    # =========================================================================
    _render_html(
        f"""
        <div style="font-size:0.73rem; font-weight:800; letter-spacing:1.0px; color:{TEXT_SUB}; text-transform:uppercase; margin:0.95rem 0 0.4rem 0;">
            Executive National Benchmarks
        </div>
        """
    )

    kpi_items = [
        ("3-FY CONSUMPTION", f"{kpis['total_consumption_3fy_twh']:.2f} TWh", f"▲ +{kpis['yoy_growth_pct']}% YoY (FY 24/25)", ORANGE, EMERALD),
        ("EVENING PEAK SHARE", f"{kpis['evening_peak_share_pct']}%", "18:00–22:00 peak window", AMBER, AMBER),
        ("RESIDENTIAL SHARE", f"{kpis['residential_share_pct']}%", "291.2 TWh across 3 FYs", "#14B8A6", "#14B8A6"),
        ("FY 26/27 FORECAST", f"{kpis['projected_fy26_27_twh']:.2f} TWh", "Peak Load 29.83 GW", CYAN, CYAN),
        ("XGBOOST ACCURACY", f"{kpis['xgb_mape_pct']:.2f}% MAPE", f"R² = {kpis['xgb_r2']:.5f} (FY 24/25)", VIOLET, EMERALD),
        ("CLEAN ENERGY SHARE", f"{kpis['renewable_share_fy23_24_pct']}%", "Hydro · Wind · Benban Solar", EMERALD, EMERALD),
    ]

    kpi_cards_html = []
    for lbl, val, sub, accent, sub_col in kpi_items:
        kpi_cards_html.append(
            f'<div class="home-kpi-card" style="--kpi-accent:{accent};">'
            f'<div style="font-size:0.67rem; font-weight:700; letter-spacing:0.8px; color:{TEXT_SUB}; text-transform:uppercase;">{lbl}</div>'
            f'<div style="font-size:1.38rem; font-weight:800; color:{TEXT_MAIN}; font-variant-numeric:tabular-nums; margin:0.22rem 0 0.14rem 0;">{val}</div>'
            f'<div style="font-size:0.73rem; font-weight:600; color:{sub_col}; font-variant-numeric:tabular-nums;">{sub}</div>'
            f'</div>'
        )
    _render_html(f'<div class="home-kpi-grid">{"".join(kpi_cards_html)}</div>')

    # =========================================================================
    # 4. SLEEK DIRECT LAUNCH — OFFICIAL BI DASHBOARDS BAR & MINIMAL FOOTER
    # =========================================================================
    _render_html(
        f"""
        <div style="font-size:0.73rem; font-weight:800; letter-spacing:1.0px; color:{TEXT_SUB}; text-transform:uppercase; margin:0.25rem 0 0.45rem 0;">
            Direct Launch — Official BI Dashboards
        </div>
        """
    )

    bi_left, bi_right = st.columns(2, gap="medium")
    with bi_left:
        _render_html(
            f"""
            <div class="bi-strip-card bi-strip-tab" style="margin-bottom:0.45rem;">
                <div style="display:flex; align-items:center; gap:0.85rem; min-width:0; flex:1 1 210px;">
                    <div class="bi-icon-box" style="width:44px; height:44px;">{TABLEAU_SVG}</div>
                    <div>
                        <div style="font-size:0.98rem; font-weight:800; color:{TEXT_MAIN};">Tableau Public Interactive Suite</div>
                        <div style="font-size:0.76rem; color:{TEXT_SUB}; margin-top:0.12rem;">10 Live Executive Pages · National Grid &amp; Demand Forecast</div>
                    </div>
                </div>
                <span style="font-size:0.72rem; font-weight:700; color:{ORANGE}; background:rgba(249,115,22,0.12); border:1px solid rgba(249,115,22,0.45); padding:0.22rem 0.62rem; border-radius:999px; white-space:nowrap;">
                    LIVE PUBLIC
                </span>
            </div>
            """
        )
        _render_html(
            f"""
            <div style="width:100%;">
                <a href="{TABLEAU_URL}" target="_blank" rel="noopener noreferrer"
                   style="display:flex; align-items:center; justify-content:center; width:100%; height:38px;
                          background:linear-gradient(90deg, #EA580C 0%, #F97316 100%); color:#FFFFFF;
                          font-size:0.86rem; font-weight:700; border-radius:8px; text-decoration:none;
                          border:1px solid rgba(249,115,22,0.65); box-shadow:0 4px 14px rgba(249,115,22,0.22);">
                    View Interactive Tableau Dashboard ↗
                </a>
            </div>
            """
        )

    with bi_right:
        _render_html(
            f"""
            <div class="bi-strip-card bi-strip-pbi">
                <div style="display:flex; align-items:center; gap:0.85rem; min-width:0; flex:1 1 210px;">
                    <div class="bi-icon-box" style="width:44px; height:44px;">{POWERBI_SVG}</div>
                    <div>
                        <div style="font-size:0.98rem; font-weight:800; color:{TEXT_MAIN};">Power BI Executive Suite</div>
                        <div style="font-size:0.76rem; color:{TEXT_SUB}; margin-top:0.12rem;">53-Table Star Schema · 188 DAX Measures · 2.13M Hourly Rows</div>
                    </div>
                </div>
                <span style="font-size:0.72rem; font-weight:700; color:{CYAN}; background:rgba(6,182,212,0.12); border:1px solid rgba(6,182,212,0.4); padding:0.22rem 0.62rem; border-radius:999px; white-space:nowrap;">
                    EEHC STAR1
                </span>
            </div>
            """
        )
        st.button(
            "Open Power BI & Tableau Launchpad →",
            key="home_open_bi_launchpad",
            width="stretch",
            on_click=_navigate_to,
            args=("BI Dashboard (Power BI & Tableau)",),
        )

    # Minimal Single-Line Footer
    _render_html(
        f"""
        <div style="text-align:center; font-size:0.72rem; color:#64748B; letter-spacing:0.6px;
                    padding-top:0.75rem; margin-top:0.65rem; border-top:1px solid {CARD_BORDER};">
            DEPI Graduation Project · Group AST5_DAT1_S2
        </div>
        """
    )
