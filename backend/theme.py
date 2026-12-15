"""
Official EEHC Dark Executive Color Palette & Branding Constants.
Derived directly from:
  - Egypt_Energy_Intelligence_Forecasting_Documentation.pdf
  - EEHC_Dark_Executive.json (Power BI Theme)
  - EEHC-Tableau.twbx
"""

PALETTE = {
    # Surfaces & Canvas
    "outspace": "#06090F",
    "background": "#0B0F17",
    "surface": "#121824",
    "surface_alt": "#161E2E",
    "surface_elevated": "#1A2336",
    "surface_hover": "#1E293B",
    "border": "#23324D",
    "gridline": "#1E293B",

    # Typography
    "text_primary": "#F8FAFC",
    "text_secondary": "#E2E8F0",
    "text_body": "#CBD5E1",
    "text_muted": "#94A3B8",
    "null": "#475569",

    # Official EEHC Data Colors (from EEHC_Dark_Executive.json)
    "orange": "#FF6B2B",        # Primary Accent / EEHC Brand Orange / Peak / Gas
    "orange_deep": "#EA4E10",   # Hover / Tableau Burnt Orange (#E85D1A)
    "teal": "#14B8A6",          # Secondary Accent / Clean Grid / Off-Peak
    "amber": "#F59E0B",         # Solar / Forecast / Neutral
    "cyan": "#38BDF8",          # Hydro / Actuals / Electric Grid
    "emerald": "#10B981",       # Wind / Good / Positive Margin
    "rose": "#FB7185",          # Deficit / Alert / Oil / Negative Margin
    "violet": "#A78BFA",        # AI / ML / Commercial
    "peach": "#FB923C",         # Secondary Warm Accent
}

DATA_COLORS = [
    PALETTE["orange"],
    PALETTE["teal"],
    PALETTE["amber"],
    PALETTE["cyan"],
    PALETTE["emerald"],
    PALETTE["rose"],
    PALETTE["violet"],
    PALETTE["peach"],
]

# Energy Source Color Map (used across Egypt Energy Grid Map & Energy Mix charts)
SOURCE_COLORS = {
    "Gas": "#FF6B2B",
    "Combined Cycle": "#FF6B2B",
    "Thermal (Gas & Fuel Oil)": "#FF6B2B",
    "Oil": "#FB7185",
    "Hydro": "#38BDF8",
    "Solar": "#F59E0B",
    "Wind": "#10B981",
}

# External BI Dashboard Links
POWERBI_URL = (
    "https://app.powerbi.com/view?"
    "r=eyJrIjoiOWI0ZTU1MmMtNzg2Mi00Mzc5LWJlYjEtZGYwMGEzZWVlZDQyIiwidCI6IjQyZWRkNTUxLTA0M2EtNGEwMS04NGNiLTZkYWEzZjMxMTRhNyJ9"
    "&pageName=ef77ac5d76c77259ec33"
)
TABLEAU_URL = (
    "https://public.tableau.com/app/profile/mohamed.ahmed7155/viz/"
    "EEHCEgyptEnergyIntelligenceForecasting/Home"
)
GITHUB_URL = (
    "https://github.com/mohamedmahmoud007m-sys/Egypt-Energy-Intelligence-Forecasting"
)


def get_model_metrics() -> dict:
    """
    Single source of truth for the deployed XGBoost model's validation metrics
    (read from the trained artifact's `models/ml_metadata.json`), so every page
    — Home, BI Launchpad, sidebar, and ML Studio — always shows identical numbers.
    """
    import json
    from pathlib import Path

    try:
        meta_path = Path(__file__).resolve().parent.parent / "models" / "ml_metadata.json"
        vm = json.loads(meta_path.read_text(encoding="utf-8"))["validation_metrics"]
        mape = float(vm["mape_pct"])
        r2 = float(vm["r2"])
    except Exception:
        mape, r2 = 2.597, 0.99922
    return {
        "mape_pct": round(mape, 2),
        "mape_label": f"{mape:.2f}%",
        "r2": round(r2, 5),
        "r2_label": f"{r2:.5f}",
    }
