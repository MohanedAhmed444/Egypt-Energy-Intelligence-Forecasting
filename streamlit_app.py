"""
Egypt Energy Intelligence & Forecasting — Main Streamlit Application.
Powered by FastAPI + XGBoost Global Panel + Official EEHC Dark Executive Branding.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from backend.theme import PALETTE, get_model_metrics
from frontend.api_client import check_api_health
from frontend.page_bi_dashboard import render_bi_dashboard_page
from frontend.page_gov_explorer import render_gov_explorer_page
from frontend.page_grid_map import render_grid_map_page
from frontend.page_home import render_home_page
from frontend.page_live_plants import render_live_plants_page
from frontend.page_ml_studio import render_ml_studio_page
from frontend.styles import (
    get_logo_b64,
    get_sidebar_footer_b64,
    inject_eehc_css,
)

st.set_page_config(
    page_title="EEHC · Egypt Energy Intelligence & Forecasting",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_eehc_css()

# === SIDEBAR: Official EEHC Logo, Navigation, Live FastAPI Indicator ===
with st.sidebar:
    logo_b64 = get_logo_b64()
    if logo_b64:
        st.markdown(
            f"""
            <div style="text-align:center; padding:0.35rem 0.25rem 0.65rem 0.25rem;
                        border-bottom:1px solid {PALETTE['border']}; margin-bottom:0.85rem;">
                <img src="data:image/png;base64,{logo_b64}" style="width:100%; border-radius:10px;" alt="EEHC Official Logo"/>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        f"<div style='font-size:0.72rem; font-weight:700; letter-spacing:1px; color:{PALETTE['text_muted']}; margin-bottom:0.4rem;'>NAVIGATION</div>",
        unsafe_allow_html=True,
    )
    NAV_OPTIONS = [
        "Executive Home",
        "Governorate Explorer",
        "Egypt Live Energy Map",
        "Live Power Plants & Energy Mix Map",
        "BI Dashboard (Power BI & Tableau)",
        "ML Forecasting Studio (XGBoost)",
    ]
    if "nav_page" not in st.session_state or st.session_state["nav_page"] not in NAV_OPTIONS:
        st.session_state["nav_page"] = "Executive Home"

    page = st.radio(
        "Navigation",
        options=NAV_OPTIONS,
        label_visibility="collapsed",
        key="nav_page",
    )

    st.markdown("<div style='height:0.85rem'></div>", unsafe_allow_html=True)

    # Live Engine Status Pill (FastAPI when running locally; XGBoost Cloud Ready on Streamlit Cloud)
    api_online, _ = check_api_health()
    dot_col = PALETTE["emerald"]
    api_txt = "FastAPI Online (:8000)" if api_online else "XGBoost Engine · Cloud Ready"
    st.markdown(
        f"""
        <div style="background:{PALETTE['surface']}; border:1px solid {PALETTE['border']};
                    border-radius:10px; padding:0.6rem 0.75rem; font-size:0.78rem;">
            <div style="display:flex; align-items:center; gap:0.45rem; font-weight:700; color:{PALETTE['text_primary']};">
                <span style="width:8px; height:8px; border-radius:50%; background:{dot_col}; box-shadow:0 0 8px {dot_col}; display:inline-block;"></span>
                <span>{api_txt}</span>
            </div>
            <div style="color:{PALETTE['text_muted']}; font-size:0.72rem; margin-top:0.25rem;">
                XGBoost Panel · 27 Govs · {get_model_metrics()['mape_label']} MAPE
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    footer_b64 = get_sidebar_footer_b64()
    if footer_b64:
        st.markdown(
            f"""
            <div style="margin-top:1.1rem; border-radius:10px; overflow:hidden; border:1px solid {PALETTE['border']}; opacity:0.9;">
                <img src="data:image/png;base64,{footer_b64}" style="width:100%; display:block;" alt="EEHC Grid Emblem"/>
            </div>
            """,
            unsafe_allow_html=True,
        )

# === PAGE ROUTING ===
if page == "Executive Home":
    render_home_page()
elif page == "Governorate Explorer":
    render_gov_explorer_page()
elif page == "Egypt Live Energy Map":
    render_grid_map_page()
elif page == "Live Power Plants & Energy Mix Map":
    render_live_plants_page()
elif page == "BI Dashboard (Power BI & Tableau)":
    render_bi_dashboard_page()
elif page == "ML Forecasting Studio (XGBoost)":
    render_ml_studio_page()
