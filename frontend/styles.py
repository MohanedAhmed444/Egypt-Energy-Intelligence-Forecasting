"""
EEHC Dark Executive Styling, Branding Assets & Branded Power BI / Tableau Launchers.
Strictly aligned with EEHC_Dark_Executive.json & Documentation Color Palette.
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

import plotly.graph_objects as go
import streamlit as st

from backend.theme import DATA_COLORS, PALETTE, POWERBI_URL, TABLEAU_URL

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _img_to_b64(filename: str) -> str:
    path = ASSETS_DIR / filename
    if not path.exists():
        return ""
    return base64.b64encode(path.read_bytes()).decode("ascii")


def get_logo_b64() -> str:
    return _img_to_b64("eehc_logo_header.png")


def get_cover_b64() -> str:
    return _img_to_b64("tableau_cover.png")


def get_sidebar_footer_b64() -> str:
    return _img_to_b64("eehc_sidebar_footer.png")


# Official crisp inline SVG logos for Power BI and Tableau buttons
POWERBI_SVG = """
<svg width="34" height="34" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="pbi1" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFE055"/>
      <stop offset="100%" stop-color="#E6AD10"/>
    </linearGradient>
    <linearGradient id="pbi2" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F6D751"/>
      <stop offset="100%" stop-color="#D4920A"/>
    </linearGradient>
    <linearGradient id="pbi3" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#E8B624"/>
      <stop offset="100%" stop-color="#B87404"/>
    </linearGradient>
  </defs>
  <rect x="21" y="4" width="8.5" height="28" rx="2.2" fill="url(#pbi1)"/>
  <rect x="13.5" y="11" width="8.5" height="21" rx="2.2" fill="url(#pbi2)"/>
  <rect x="6" y="18" width="8.5" height="14" rx="2.2" fill="url(#pbi3)"/>
</svg>
"""

TABLEAU_SVG = """
<svg width="34" height="34" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
  <!-- Center orange cross -->
  <rect x="16.5" y="10" width="3" height="16" rx="0.8" fill="#E97627"/>
  <rect x="10" y="16.5" width="16" height="3" rx="0.8" fill="#E97627"/>
  <!-- Top steel blue cross -->
  <rect x="17" y="2.5" width="2" height="7" rx="0.5" fill="#4E79A7"/>
  <rect x="14.5" y="5" width="7" height="2" rx="0.5" fill="#4E79A7"/>
  <!-- Bottom navy/teal cross -->
  <rect x="17" y="26.5" width="2" height="7" rx="0.5" fill="#76B7B2"/>
  <rect x="14.5" y="29" width="7" height="2" rx="0.5" fill="#76B7B2"/>
  <!-- Left crimson cross -->
  <rect x="5" y="14.5" width="2" height="7" rx="0.5" fill="#E15759"/>
  <rect x="2.5" y="17" width="7" height="2" rx="0.5" fill="#E15759"/>
  <!-- Right green cross -->
  <rect x="29" y="14.5" width="2" height="7" rx="0.5" fill="#59A14F"/>
  <rect x="26.5" y="17" width="7" height="2" rx="0.5" fill="#59A14F"/>
  <!-- Diagonal corner mini crosses -->
  <rect x="8.5" y="6.5" width="1.8" height="5.5" rx="0.4" fill="#F28E2B"/>
  <rect x="6.7" y="8.4" width="5.5" height="1.8" rx="0.4" fill="#F28E2B"/>
  <rect x="25.7" y="6.5" width="1.8" height="5.5" rx="0.4" fill="#B07AA1"/>
  <rect x="23.8" y="8.4" width="5.5" height="1.8" rx="0.4" fill="#B07AA1"/>
  <rect x="8.5" y="24" width="1.8" height="5.5" rx="0.4" fill="#4E79A7"/>
  <rect x="6.7" y="25.8" width="5.5" height="1.8" rx="0.4" fill="#4E79A7"/>
  <rect x="25.7" y="24" width="1.8" height="5.5" rx="0.4" fill="#EDC948"/>
  <rect x="23.8" y="25.8" width="5.5" height="1.8" rx="0.4" fill="#EDC948"/>
</svg>
"""


def inject_eehc_css():
    """Inject global EEHC Dark Executive stylesheet into Streamlit."""
    st.markdown(
        f"""
        <style>
        /* === Global Canvas & Typography === */
        html, body, [class*="css"] {{
            font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
            color: {PALETTE["text_primary"]};
        }}
        .stApp {{
            background-color: {PALETTE["background"]};
            background-image:
                radial-gradient(circle at 88% 8%, rgba(255, 107, 43, 0.08) 0%, transparent 38%),
                radial-gradient(circle at 12% 92%, rgba(20, 184, 166, 0.06) 0%, transparent 40%);
        }}
        .block-container {{
            padding-top: 1.05rem !important;
            padding-bottom: 2.2rem !important;
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
            max-width: 100% !important;
        }}
        header[data-testid="stHeader"] {{
            background: rgba(11, 15, 23, 0.82) !important;
            backdrop-filter: blur(8px);
        }}

        /* === Sidebar Styling === */
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, #070B12 0%, #0D1320 60%, #070B12 100%) !important;
            border-right: 1px solid {PALETTE["border"]} !important;
        }}
        section[data-testid="stSidebar"] .stRadio > div {{
            gap: 0.35rem;
        }}
        section[data-testid="stSidebar"] .stRadio label {{
            background: rgba(18, 24, 36, 0.72);
            border: 1px solid rgba(35, 50, 77, 0.7);
            border-radius: 10px;
            padding: 0.55rem 0.85rem !important;
            transition: all 0.2s ease;
            color: {PALETTE["text_secondary"]} !important;
            font-weight: 600;
        }}
        section[data-testid="stSidebar"] .stRadio label:hover {{
            border-color: {PALETTE["orange"]};
            background: rgba(255, 107, 43, 0.12);
        }}
        section[data-testid="stSidebar"] .stRadio label:has(input:checked) {{
            background: linear-gradient(90deg, rgba(255, 107, 43, 0.22), rgba(255, 107, 43, 0.06));
            border-color: {PALETTE["orange"]};
            box-shadow: 0 0 14px rgba(255, 107, 43, 0.18);
            color: #FFFFFF !important;
        }}

        /* === Executive Header Banner === */
        .eehc-banner {{
            background: linear-gradient(95deg, #070B12 0%, #0F172A 55%, #2B130A 86%, #180D08 100%);
            border: 1px solid {PALETTE["border"]};
            border-bottom: 2px solid {PALETTE["orange"]};
            border-radius: 14px;
            padding: 0.85rem 1.2rem;
            margin-bottom: 1.1rem;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 0.85rem;
            box-shadow: 0 8px 28px rgba(0, 0, 0, 0.4);
            box-sizing: border-box;
            width: 100%;
        }}
        .eehc-banner-left {{
            display: flex;
            align-items: center;
            gap: 1rem;
        }}
        .eehc-banner-logo {{
            height: 46px;
            border-radius: 8px;
        }}
        .eehc-banner-title {{
            font-size: 1.45rem;
            font-weight: 800;
            letter-spacing: 0.4px;
            margin: 0;
            color: {PALETTE["text_primary"]};
        }}
        .eehc-banner-title span {{
            color: {PALETTE["orange"]};
        }}
        .eehc-banner-sub {{
            font-size: 0.84rem;
            color: {PALETTE["text_muted"]};
            margin: 0.15rem 0 0 0;
        }}
        .eehc-badge {{
            background: rgba(255, 107, 43, 0.14);
            border: 1px solid rgba(255, 107, 43, 0.45);
            color: #FFB088;
            padding: 0.35rem 0.85rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.6px;
            white-space: nowrap;
        }}

        /* === KPI Executive Cards === */
        .eehc-kpi {{
            background: {PALETTE["surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 12px;
            padding: 0.95rem 1.1rem;
            position: relative;
            overflow: hidden;
            height: 100%;
            transition: transform 0.18s ease, border-color 0.18s ease;
        }}
        .eehc-kpi:hover {{
            transform: translateY(-2px);
            border-color: rgba(255, 107, 43, 0.55);
        }}
        .eehc-kpi-bar {{
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 3px;
        }}
        .eehc-kpi-label {{
            font-size: 0.77rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.65px;
            color: {PALETTE["text_muted"]};
            margin-bottom: 0.35rem;
        }}
        .eehc-kpi-value {{
            font-size: 1.65rem;
            font-weight: 800;
            color: {PALETTE["text_primary"]};
            font-variant-numeric: tabular-nums;
            line-height: 1.15;
        }}
        .eehc-kpi-delta {{
            font-size: 0.78rem;
            font-weight: 600;
            margin-top: 0.35rem;
        }}

        /* === Section Card Container === */
        .eehc-card {{
            background: {PALETTE["surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 12px;
            padding: 1.15rem 1.25rem;
            margin-bottom: 1rem;
        }}
        .eehc-card-title {{
            font-size: 1.02rem;
            font-weight: 700;
            color: {PALETTE["text_primary"]};
            margin-bottom: 0.45rem;
        }}
        .eehc-card-sub {{
            font-size: 0.84rem;
            color: {PALETTE["text_muted"]};
            margin-bottom: 0.75rem;
        }}

        /* === Responsive Layout Guardrails (narrow main pane / sidebar open) === */
        [data-testid="stMainBlockContainer"], .block-container {{
            container-type: inline-size;
            container-name: eehcmain;
        }}
        [data-testid="stMarkdownContainer"] {{
            word-break: normal !important;
            overflow-wrap: break-word !important;
        }}
        [data-testid="stButtonGroup"],
        [data-testid="stButtonGroup"] > div[role="radiogroup"] {{
            flex-wrap: wrap !important;
            row-gap: 0.35rem !important;
            overflow-x: visible !important;
            max-width: 100% !important;
        }}
        .eehc-banner-left {{
            min-width: 0;
            flex: 1 1 280px;
            flex-wrap: wrap;
        }}
        .eehc-banner-left > div {{
            min-width: 0;
            flex: 1 1 200px;
        }}
        .eehc-banner-title {{
            overflow-wrap: normal !important;
            word-break: keep-all !important;
        }}
        .eehc-kpi-value {{
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            font-size: clamp(1.2rem, 0.95rem + 0.55vw, 1.65rem);
        }}
        .eehc-kpi-label, .eehc-kpi-delta, .eehc-banner-title, .eehc-card-title {{
            overflow-wrap: break-word;
            word-break: normal;
        }}
        @container eehcmain (max-width: 1040px) {{
            /* Top-level column rows wrap instead of squeezing content into unreadable slivers */
            [data-testid="stHorizontalBlock"]:not([data-testid="stColumn"] [data-testid="stHorizontalBlock"]) {{
                flex-wrap: wrap !important;
                row-gap: 0.8rem !important;
            }}
            [data-testid="stHorizontalBlock"]:not([data-testid="stColumn"] [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"] {{
                flex: 1 1 320px !important;
                min-width: min(100%, 320px) !important;
                width: auto !important;
            }}
            .eehc-banner {{
                padding: 0.75rem 0.9rem;
            }}
            .eehc-banner-title {{
                font-size: 1.2rem;
            }}
        }}

        /* === Branded Power BI & Tableau Launcher Buttons === */
        .bi-launch-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 1rem;
            margin: 0.4rem 0 1.2rem 0;
        }}
        @media (max-width: 780px) {{
            .bi-launch-grid {{
                grid-template-columns: 1fr;
            }}
        }}
        .bi-btn {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.75rem;
            padding: 0.9rem 1.1rem;
            border-radius: 14px;
            text-decoration: none !important;
            transition: all 0.22s ease;
            border: 1px solid {PALETTE["border"]};
            cursor: pointer;
            min-width: 0;
            overflow: hidden;
        }}
        .bi-btn-pbi {{
            background: linear-gradient(135deg, #1A1710 0%, #241D0E 55%, #161A26 100%);
            border-color: rgba(242, 200, 17, 0.48);
            box-shadow: 0 6px 20px rgba(242, 200, 17, 0.08);
        }}
        .bi-btn-pbi:hover {{
            border-color: #F2C811;
            transform: translateY(-2px);
            box-shadow: 0 10px 28px rgba(242, 200, 17, 0.24);
            background: linear-gradient(135deg, #252010 0%, #30260F 55%, #181E2C 100%);
        }}
        .bi-btn-tab {{
            background: linear-gradient(135deg, #101725 0%, #162135 55%, #1B1726 100%);
            border-color: rgba(233, 118, 39, 0.48);
            box-shadow: 0 6px 20px rgba(78, 121, 167, 0.10);
        }}
        .bi-btn-tab:hover {{
            border-color: #E97627;
            transform: translateY(-2px);
            box-shadow: 0 10px 28px rgba(233, 118, 39, 0.24);
            background: linear-gradient(135deg, #141F33 0%, #1C2A42 55%, #231C30 100%);
        }}
        .bi-btn-left {{
            display: flex;
            align-items: center;
            gap: 0.85rem;
            min-width: 0;
            flex: 1 1 200px;
        }}
        .bi-icon-box {{
            width: 50px;
            height: 50px;
            border-radius: 12px;
            background: rgba(11, 15, 23, 0.85);
            border: 1px solid rgba(255, 255, 255, 0.09);
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .bi-btn-title {{
            font-size: 1.05rem;
            font-weight: 800;
            color: #F8FAFC;
            line-height: 1.2;
        }}
        .bi-btn-sub {{
            font-size: 0.79rem;
            color: #94A3B8;
            margin-top: 0.2rem;
        }}
        .bi-btn-pill {{
            padding: 0.38rem 0.85rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 700;
            white-space: nowrap;
        }}
        .bi-pill-pbi {{
            background: rgba(242, 200, 17, 0.16);
            color: #FFE055;
            border: 1px solid rgba(242, 200, 17, 0.45);
        }}
        .bi-pill-tab {{
            background: rgba(233, 118, 39, 0.16);
            color: #FFB07C;
            border: 1px solid rgba(233, 118, 39, 0.45);
        }}

        /* === Streamlit Tabs & Buttons === */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 0.4rem;
            background: {PALETTE["surface"]};
            padding: 0.35rem;
            border-radius: 12px;
            border: 1px solid {PALETTE["border"]};
        }}
        .stTabs [data-baseweb="tab"] {{
            border-radius: 8px;
            padding: 0.45rem 0.95rem;
            color: {PALETTE["text_muted"]};
            font-weight: 600;
        }}
        .stTabs [aria-selected="true"] {{
            background: linear-gradient(90deg, {PALETTE["orange"]}, {PALETTE["orange_deep"]}) !important;
            color: #FFFFFF !important;
        }}
        .stButton > button[kind="primary"] {{
            background: linear-gradient(90deg, {PALETTE["orange"]}, {PALETTE["orange_deep"]}) !important;
            border: none !important;
            color: #FFFFFF !important;
            font-weight: 700 !important;
            border-radius: 10px !important;
            box-shadow: 0 4px 16px rgba(255, 107, 43, 0.3) !important;
        }}
        .stButton > button[kind="primary"]:hover {{
            filter: brightness(1.08);
            transform: translateY(-1px);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_eehc_header(title_white: str, title_orange: str, subtitle: str, badge: str = "EEHC · NATIONAL GRID"):
    logo_b64 = get_logo_b64()
    logo_html = (
        f'<img class="eehc-banner-logo" src="data:image/png;base64,{logo_b64}" alt="EEHC Logo"/>'
        if logo_b64
        else ""
    )
    st.markdown(
        f"""
        <div class="eehc-banner">
            <div class="eehc-banner-left">
                {logo_html}
                <div>
                    <h1 class="eehc-banner-title">{title_white} <span>{title_orange}</span></h1>
                    <p class="eehc-banner-sub">{subtitle}</p>
                </div>
            </div>
            <div class="eehc-badge">{badge}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    delta: str = "",
    accent: str = PALETTE["orange"],
    delta_color: str = PALETTE["teal"],
):
    st.markdown(
        f"""
        <div class="eehc-kpi">
            <div class="eehc-kpi-bar" style="background:{accent};"></div>
            <div class="eehc-kpi-label">{label}</div>
            <div class="eehc-kpi-value">{value}</div>
            <div class="eehc-kpi-delta" style="color:{delta_color};">{delta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_grid(cards: list[tuple[str, str, str, str, str]], min_card_px: int = 170):
    """
    Render several KPI cards inside ONE responsive CSS grid (auto-fit) so they wrap
    cleanly in narrow containers (e.g. when nested inside a column).
    Each card = (label, value, delta, accent, delta_color).
    """
    parts = []
    for label, value, delta, accent, delta_color in cards:
        parts.append(
            f'<div class="eehc-kpi"><div class="eehc-kpi-bar" style="background:{accent};"></div>'
            f'<div class="eehc-kpi-label">{label}</div>'
            f'<div class="eehc-kpi-value">{value}</div>'
            f'<div class="eehc-kpi-delta" style="color:{delta_color};">{delta}</div></div>'
        )
    st.markdown(
        f'<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax({min_card_px}px, 1fr)); '
        f'gap:0.75rem; margin-bottom:0.25rem;">{"".join(parts)}</div>',
        unsafe_allow_html=True,
    )


def render_bi_launch_buttons():
    """Render the official Power BI (EEHC STAR1) & Tableau (EEHC-Tableau) launcher buttons with logos."""
    st.markdown(
        f"""
        <div class="bi-launch-grid">
            <a class="bi-btn bi-btn-pbi" href="{POWERBI_URL}" target="_blank" rel="noopener noreferrer">
                <div class="bi-btn-left">
                    <div class="bi-icon-box">{POWERBI_SVG}</div>
                    <div>
                        <div class="bi-btn-title">Power BI Executive Dashboard</div>
                        <div class="bi-btn-sub">EEHC STAR1 · 10 Pages · 53-Table Star Schema · 188 DAX Measures</div>
                    </div>
                </div>
                <div class="bi-btn-pill bi-pill-pbi">Open Power BI ↗</div>
            </a>
            <a class="bi-btn bi-btn-tab" href="{TABLEAU_URL}" target="_blank" rel="noopener noreferrer">
                <div class="bi-btn-left">
                    <div class="bi-icon-box">{TABLEAU_SVG}</div>
                    <div>
                        <div class="bi-btn-title">Live Tableau Dashboard</div>
                        <div class="bi-btn-sub">Tableau Public · 10 Interactive Pages · National Grid &amp; Forecast</div>
                    </div>
                </div>
                <div class="bi-btn-pill bi-pill-tab">View Interactive Dashboard ↗</div>
            </a>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_eehc_plotly_theme(
    fig: go.Figure,
    title: str = "",
    height: int = 380,
    x_title: str = "",
    y_title: str = "",
    show_legend: bool = True,
) -> go.Figure:
    """Apply the official EEHC Dark Executive palette to every Plotly figure."""
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=13.5, color=PALETTE["text_primary"], family="Segoe UI Semibold, sans-serif"),
            x=0.01,
            y=0.97,
        ) if title else None,
        height=height,
        paper_bgcolor=PALETTE["surface"],
        plot_bgcolor=PALETTE["surface"],
        font=dict(color=PALETTE["text_body"], family="Segoe UI, sans-serif", size=12),
        colorway=DATA_COLORS,
        margin=dict(l=52, r=42, t=68 if title else 24, b=42),
        hoverlabel=dict(
            bgcolor=PALETTE["background"],
            bordercolor=PALETTE["orange"],
            font=dict(color=PALETTE["text_primary"], size=12),
        ),
        showlegend=show_legend,
        legend=dict(
            title_text="",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=11, color=PALETTE["text_body"]),
            bgcolor="rgba(0,0,0,0)",
        ),
        xaxis=dict(
            title=x_title,
            automargin=True,
            showgrid=False,
            zeroline=False,
            linecolor=PALETTE["border"],
            tickfont=dict(color=PALETTE["text_muted"], size=11),
            title_font=dict(color=PALETTE["text_muted"], size=11),
        ),
        yaxis=dict(
            title=y_title,
            automargin=True,
            showgrid=True,
            gridcolor=PALETTE["gridline"],
            griddash="dash",
            zeroline=False,
            linecolor=PALETTE["border"],
            tickfont=dict(color=PALETTE["text_muted"], size=11),
            title_font=dict(color=PALETTE["text_muted"], size=11),
        ),
    )
    fig.update_traces(cliponaxis=False, selector=dict(type="bar"))
    return fig
