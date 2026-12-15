"""
EEHC Data Service & National Energy Grid Flow Engine.

Loads all real BI tables extracted from EEHC STAR1.pbix / EEHC-Tableau.twbx,
the ML comparison & accuracy tables, and models Egypt's 500kV/220kV national
electricity grid (generation sources, major power plants, governorate load centers,
and dynamic hourly/seasonal power transmission flows).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import pandas as pd

from backend.theme import SOURCE_COLORS, get_model_metrics

APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = APP_DIR / "data"
BI_DIR = DATA_DIR / "bi_tables"

# Major mega-projects from EEHC Supply & Plants (top_plants.csv + national grid records)
# that complement the 62 plants in plants.csv with exact coordinates
MEGA_PLANTS_SUPPLEMENT = [
    {
        "Plant": "New Administrative Capital (Siemens CCGT)",
        "Capacity MW": 4800.0,
        "Latitude": 30.0131,
        "Longitude": 31.7410,
        "Fuel": "Gas",
        "Region": "Greater Cairo",
        "Highlight": "World-class 4,800 MW Siemens Combined Cycle mega-plant (28.78 TWh/yr — #1 in Egypt)",
    },
    {
        "Plant": "Burullus (Siemens CCGT)",
        "Capacity MW": 4800.0,
        "Latitude": 31.5290,
        "Longitude": 30.8850,
        "Fuel": "Gas",
        "Region": "North Delta",
        "Highlight": "4,800 MW Siemens Combined Cycle on Mediterranean coast (24.66 TWh/yr — #2 in Egypt)",
    },
    {
        "Plant": "Beni Suef (Siemens CCGT)",
        "Capacity MW": 4800.0,
        "Latitude": 28.9180,
        "Longitude": 31.1480,
        "Fuel": "Gas",
        "Region": "Middle Egypt",
        "Highlight": "4,800 MW Siemens Combined Cycle backbone for Upper & Middle Egypt (23.55 TWh/yr — #3 in Egypt)",
    },
    {
        "Plant": "Gabal El-Zeit Wind Complex",
        "Capacity MW": 580.0,
        "Latitude": 28.1850,
        "Longitude": 33.1650,
        "Fuel": "Wind",
        "Region": "Red Sea",
        "Highlight": "580 MW flagship Red Sea wind farm corridor feeding Cairo & Upper Egypt",
    },
    {
        "Plant": "Ras Ghareb / Gulf of Suez Wind",
        "Capacity MW": 500.0,
        "Latitude": 28.3600,
        "Longitude": 33.0300,
        "Fuel": "Wind",
        "Region": "Red Sea",
        "Highlight": "500 MW utility-scale Gulf of Suez wind corridor (high capacity factor >45%)",
    },
    {
        "Plant": "Kom Ombo Solar Park",
        "Capacity MW": 200.0,
        "Latitude": 24.4760,
        "Longitude": 32.9480,
        "Fuel": "Solar",
        "Region": "Upper Egypt",
        "Highlight": "200 MW utility PV plant adjacent to Benban solar corridor",
    },
]

# Strategic National Grid Transmission Corridors (500 kV / 220 kV Backbone)
# Connects major Generation Hubs -> Demand Governorates with source attribution
TRANSMISSION_CORRIDORS = [
    # --- HYDRO CORRIDOR (Nile 500 kV Spine: Aswan High Dam -> Upper Egypt -> Cairo) ---
    ("High Dam", "Aswan", "Hydro", 500, "500 kV Upper Egypt Hydro Spine"),
    ("High Dam", "Luxor", "Hydro", 500, "500 kV Nile Hydro Backbone"),
    ("High Dam", "Qena", "Hydro", 500, "500 kV Nile Hydro Backbone"),
    ("High Dam", "Sohag", "Hydro", 500, "500 kV Nile Hydro Backbone"),
    ("High Dam", "Asyut", "Hydro", 500, "500 kV High Dam – Nag Hammadi – Asyut"),
    ("Aswan Dam II", "New Valley", "Hydro", 220, "220 kV Toshka – New Valley Oasis Line"),

    # --- SOLAR CORRIDOR (Benban Solar Park 1,650 MW -> Upper Egypt & Red Sea & Cairo) ---
    ("Benban Solar Park Complex", "Aswan", "Solar", 220, "220 kV Benban Substation Local Feed"),
    ("Benban Solar Park Complex", "Luxor", "Solar", 500, "500 kV Benban – Nag Hammadi Clean Spine"),
    ("Benban Solar Park Complex", "Qena", "Solar", 500, "500 kV Benban – Qena Solar Corridor"),
    ("Benban Solar Park Complex", "Asyut", "Solar", 500, "500 kV Benban – Upper Egypt Solar Export"),
    ("Benban Solar Park Complex", "Red Sea", "Solar", 220, "220 kV Qena – Safaga – Red Sea Tie"),
    ("Benban Solar Park Complex", "Cairo", "Solar", 500, "500 kV Benban – Samalut – Cairo Superhighway"),

    # --- WIND CORRIDOR (Zafarana & Gabal El-Zeit -> Suez, Cairo, Upper Egypt, Sinai) ---
    ("Zafarana", "Suez", "Wind", 220, "220 kV Zafarana – Sokhna – Suez Wind Feeder"),
    ("Zafarana", "Cairo", "Wind", 500, "500 kV Zafarana – New Capital – Cairo Wind Corridor"),
    ("Zafarana", "Beni Suef", "Wind", 500, "500 kV Zafarana – East Nile – Beni Suef Tie"),
    ("Gabal El-Zeit Wind Complex", "Red Sea", "Wind", 220, "220 kV Red Sea Coastal Wind Grid"),
    ("Gabal El-Zeit Wind Complex", "Sohag", "Wind", 500, "500 kV Gabal El-Zeit – Samalut/Sohag Cross-Desert"),
    ("Gabal El-Zeit Wind Complex", "South Sinai", "Wind", 220, "220 kV Gulf of Suez Submarine Crossing -> Sinai"),
    ("Ras Ghareb / Gulf of Suez Wind", "Minya", "Wind", 500, "500 kV Gulf of Suez – Samalut Clean Link"),

    # --- COMBINED CYCLE GAS MEGA-HUBS (Siemens 14.4 GW Trio + Delta & Greater Cairo) ---
    ("New Administrative Capital (Siemens CCGT)", "Cairo", "Gas", 500, "500 kV New Capital – Cairo Ring Main"),
    ("New Administrative Capital (Siemens CCGT)", "Giza", "Gas", 500, "500 kV Greater Cairo Ring"),
    ("New Administrative Capital (Siemens CCGT)", "Qalyubia", "Gas", 500, "500 kV East Cairo – Qalyubia Feeder"),
    ("New Administrative Capital (Siemens CCGT)", "Sharqia", "Gas", 500, "500 kV Badr – 10th of Ramadan – Sharqia"),
    ("New Administrative Capital (Siemens CCGT)", "Ismailia", "Gas", 500, "500 kV Badr – Suez Canal Interconnection"),
    ("New Administrative Capital (Siemens CCGT)", "Suez", "Gas", 500, "500 kV New Capital – Sokhna Industrial Hub"),

    ("Burullus (Siemens CCGT)", "Kafr El Sheikh", "Gas", 500, "500 kV Burullus – North Delta Hub"),
    ("Burullus (Siemens CCGT)", "Dakahlia", "Gas", 500, "500 kV Burullus – Talkha – Mansoura"),
    ("Burullus (Siemens CCGT)", "Beheira", "Gas", 500, "500 kV Burullus – Itay El Baroud – Beheira"),
    ("Burullus (Siemens CCGT)", "Alexandria", "Gas", 500, "500 kV North Coast – Abu Qir – Alexandria"),
    ("Burullus (Siemens CCGT)", "Gharbia", "Gas", 500, "500 kV Burullus – Tanta Central Delta"),
    ("Burullus (Siemens CCGT)", "Damietta", "Gas", 500, "500 kV Mediterranean Coastal Backbone"),

    ("Beni Suef (Siemens CCGT)", "Beni Suef", "Gas", 500, "500 kV Beni Suef Generation Bus"),
    ("Beni Suef (Siemens CCGT)", "Fayoum", "Gas", 220, "220 kV Beni Suef – Fayoum Link"),
    ("Beni Suef (Siemens CCGT)", "Minya", "Gas", 500, "500 kV Beni Suef – Samalut – Minya"),
    ("Beni Suef (Siemens CCGT)", "Giza", "Gas", 500, "500 kV Upper Egypt – South Giza Feeder"),
    ("Beni Suef (Siemens CCGT)", "Asyut", "Gas", 500, "500 kV Middle-to-Upper Egypt Backbone"),

    # --- DELTA, CANAL & WESTERN CORRIDOR GAS/OIL HUBS ---
    ("Abu Kir", "Alexandria", "Gas", 220, "220 kV Alexandria Metropolitan Ring"),
    ("Sidi Krir", "Matrouh", "Gas", 220, "220 kV North Coast – El Alamein – Matrouh Line"),
    ("Sidi Krir", "Alexandria", "Gas", 220, "220 kV West Alexandria Industrial Feed"),
    ("Nubaria", "Beheira", "Gas", 500, "500 kV Nubaria – Wadi El Natrun Hub"),
    ("Nubaria", "Monufia", "Gas", 500, "500 kV Nubaria – Sadat City – Monufia"),
    ("North Giza", "Giza", "Gas", 500, "500 kV North Giza – 6th of October"),
    ("North Giza", "Monufia", "Gas", 220, "220 kV North Giza – South Monufia"),
    ("PortSaid East", "Port Said", "Gas", 220, "220 kV East Port Said – Suez Canal"),
    ("PortSaid East", "North Sinai", "Gas", 220, "220 kV El Qantara – El Arish Sinai Spine"),
    ("Oyoun Mousa", "South Sinai", "Gas", 220, "220 kV Tunnel – Sharm El Sheikh Link"),
    ("Ataka", "Ismailia", "Gas", 220, "220 kV Suez – Ismailia Canal Corridor"),
    ("Walidia", "Asyut", "Oil", 220, "220 kV Walidia Thermal Support – Asyut"),
    ("Walidia", "Sohag", "Oil", 220, "220 kV Asyut – Sohag Peaking Reserve"),
]

# Hourly capacity-factor shapes by energy source (0..23h)
HOURLY_SOURCE_CURVES = {
    "Solar": [
        0.0, 0.0, 0.0, 0.0, 0.0, 0.03, 0.16, 0.38, 0.62, 0.80, 0.92, 0.98,
        1.00, 0.97, 0.88, 0.72, 0.48, 0.20, 0.04, 0.0, 0.0, 0.0, 0.0, 0.0,
    ],
    "Wind": [
        0.58, 0.60, 0.56, 0.52, 0.48, 0.44, 0.42, 0.40, 0.42, 0.46, 0.50, 0.54,
        0.58, 0.62, 0.66, 0.70, 0.72, 0.70, 0.68, 0.65, 0.64, 0.62, 0.60, 0.59,
    ],
    "Hydro": [
        0.52, 0.50, 0.50, 0.50, 0.52, 0.55, 0.60, 0.66, 0.70, 0.72, 0.74, 0.75,
        0.75, 0.75, 0.74, 0.74, 0.76, 0.80, 0.88, 0.90, 0.86, 0.82, 0.74, 0.62,
    ],
    "Gas": [
        0.58, 0.56, 0.55, 0.55, 0.56, 0.58, 0.62, 0.72, 0.74, 0.76, 0.77, 0.78,
        0.78, 0.78, 0.77, 0.76, 0.77, 0.80, 0.95, 0.96, 0.94, 0.91, 0.88, 0.82,
    ],
    "Oil": [
        0.18, 0.16, 0.15, 0.15, 0.16, 0.18, 0.22, 0.30, 0.34, 0.36, 0.38, 0.40,
        0.42, 0.44, 0.44, 0.42, 0.45, 0.55, 0.78, 0.82, 0.76, 0.68, 0.54, 0.34,
    ],
}

SEASON_MULTIPLIERS = {
    "Summer Peak (Jun–Aug)": {"demand": 1.18, "Solar": 1.08, "Wind": 1.10, "Hydro": 1.05, "Gas": 1.15, "Oil": 1.30},
    "Annual Average": {"demand": 1.00, "Solar": 1.00, "Wind": 1.00, "Hydro": 1.00, "Gas": 1.00, "Oil": 1.00},
    "Winter (Dec–Feb)": {"demand": 0.86, "Solar": 0.78, "Wind": 0.88, "Hydro": 0.82, "Gas": 0.84, "Oil": 0.65},
    "Spring / Autumn": {"demand": 0.96, "Solar": 0.98, "Wind": 1.02, "Hydro": 0.95, "Gas": 0.95, "Oil": 0.85},
}


class EEHCDataService:
    """Loads and serves all EEHC analytical datasets and Egypt grid simulations."""

    def __init__(self):
        self.tables: dict[str, pd.DataFrame] = {}
        self._load_all_tables()
        self.plants_df = self._build_unified_plants()
        self.govs_df = self.tables["p6_gov"].copy()
        self.hourly_curve = self.tables["p2_hourly"].set_index("Hour")["Avg GW"].to_dict()

    def _load_all_tables(self):
        for csv_path in sorted(BI_DIR.glob("*.csv")):
            self.tables[csv_path.stem] = pd.read_csv(csv_path)
        for extra in ["Fact_Model_Comparison.csv", "Fact_Forecast_Accuracy.csv"]:
            p = DATA_DIR / extra
            if p.exists():
                self.tables[p.stem] = pd.read_csv(p)

    def _build_unified_plants(self) -> pd.DataFrame:
        """
        Combine real plants.csv (consolidating the 19 Benban blocks into a unified
        Benban Solar Park hub for crisp map legibility while preserving full MW)
        with the 3 Siemens mega-CCGT complexes & Gulf of Suez wind farms.
        """
        raw = self.tables["plants"].copy()
        benban_mask = raw["Plant"].str.startswith("Benban", na=False)
        benban_mw = float(raw.loc[benban_mask, "Capacity MW"].sum())
        benban_count = int(benban_mask.sum())

        non_benban = raw.loc[~benban_mask].copy()
        non_benban["Region"] = "National Grid"
        non_benban["Highlight"] = non_benban.apply(
            lambda r: f"{r['Fuel']} power station — {r['Capacity MW']:,.0f} MW installed capacity",
            axis=1,
        )

        benban_hub = pd.DataFrame(
            [
                {
                    "Plant": "Benban Solar Park Complex",
                    "Capacity MW": max(benban_mw, 1650.0),
                    "Latitude": 24.4560,
                    "Longitude": 32.7390,
                    "Fuel": "Solar",
                    "Region": "Aswan / Upper Egypt",
                    "Highlight": f"Africa's flagship solar complex ({benban_count} utility PV blocks consolidated; ~1,650 MW total)",
                }
            ]
        )

        supp = pd.DataFrame(MEGA_PLANTS_SUPPLEMENT)
        combined = pd.concat([supp, benban_hub, non_benban], ignore_index=True)
        combined["Color"] = combined["Fuel"].map(lambda f: SOURCE_COLORS.get(f, "#FF6B2B"))
        return combined

    def get_overview_kpis(self) -> dict[str, Any]:
        return {
            "total_consumption_3fy_twh": 435.03,
            "fy24_25_twh": 152.63,
            "yoy_growth_pct": 5.5,
            "evening_peak_share_pct": 24.9,
            "residential_share_pct": 66.9,
            "projected_fy26_27_twh": 172.58,
            "projected_fy27_28_twh": 183.96,
            "projected_peak_gw": 29.83,
            "xgb_mape_pct": get_model_metrics()["mape_pct"],
            "xgb_r2": get_model_metrics()["r2"],
            "governorates_count": 27,
            "power_plants_mapped": int(len(self.plants_df)),
            "renewable_share_fy23_24_pct": 11.65,
            "distribution_loss_fy23_24_pct": 19.76,
            "top_governorate": "Cairo (16.16% · 70.3 TWh)",
        }

    def get_dashboard_section(self, section: str) -> dict[str, Any]:
        """Return exact BI datasets for any of the Power BI / Tableau dashboard sections."""
        sec = section.lower().strip()
        if sec == "overview":
            return {
                "kpis": self.get_overview_kpis(),
                "trend": self.tables["p2_trend"].to_dict(orient="records"),
                "season": self.tables["p2_season"].to_dict(orient="records"),
                "customer_mix": self.tables["p2_cust"].to_dict(orient="records"),
                "hourly_profile": self.tables["p2_hourly"].to_dict(orient="records"),
            }
        if sec == "demand":
            return {
                "day_type_profile": self.tables["p3_profile"].to_dict(orient="records"),
                "peak_by_customer": self.tables["p3_peak"].to_dict(orient="records"),
                "hourly_by_customer": self.tables["p3_hourcust"].to_dict(orient="records"),
                "daily_by_customer": self.tables["p3_cust_daily"].to_dict(orient="records"),
            }
        if sec == "forecasting":
            return {
                "annual_adequacy": self.tables["p4_annual"].to_dict(orient="records"),
                "monthly_peak": self.tables["p4_peak"].to_dict(orient="records"),
                "gov_scorecard": self.tables["p4_score"].to_dict(orient="records"),
            }
        if sec == "seasonal":
            return {
                "fy_overlay": self.tables["p5_overlay"].to_dict(orient="records"),
                "seasonal_profile": self.tables["p5_profile"].to_dict(orient="records"),
                "summer_uplift": self.tables["p5_uplift"].to_dict(orient="records"),
                "quarterly": self.tables["p5_quarter"].to_dict(orient="records"),
            }
        if sec == "regional":
            return {
                "governorates": self.tables["p6_gov"].to_dict(orient="records"),
                "top_governorates": self.tables["p6_top"].to_dict(orient="records"),
                "share_gap": self.tables["p6_gap"].to_dict(orient="records"),
                "scorecard": self.tables["p6_score"].to_dict(orient="records"),
            }
        if sec == "energy-mix":
            return {
                "gen_mix": self.tables["gen_mix"].to_dict(orient="records"),
                "bridge": self.tables["bridge"].to_dict(orient="records"),
                "emissions": self.tables["emissions"].to_dict(orient="records"),
                "capacity": self.tables["capacity"].to_dict(orient="records"),
                "top_plants": self.tables["top_plants"].to_dict(orient="records"),
                "plants": self.plants_df.to_dict(orient="records"),
            }
        if sec == "fuel-economy":
            return {
                "fuel_price": self.tables["fuel_price"].to_dict(orient="records"),
                "gas_used": self.tables["gas_used"].to_dict(orient="records"),
                "gen_vs_temp": self.tables["gen_vs_temp"].to_dict(orient="records"),
                "solar_ghi": self.tables["solar"].to_dict(orient="records"),
                "gdp": self.tables["gdp"].to_dict(orient="records"),
            }
        if sec == "distribution":
            return {
                "disco_losses": self.tables["disco"].to_dict(orient="records"),
                "grid_trend": self.tables["grid"].to_dict(orient="records"),
                "sales_by_purpose": self.tables["sales"].to_dict(orient="records"),
                "tariff_tiers": self.tables["tariff"].to_dict(orient="records"),
                "models": self.tables["models"].to_dict(orient="records"),
            }
        raise ValueError(f"Unknown dashboard section: {section}")

    def get_ml_benchmarks(self) -> dict[str, Any]:
        return {
            "model_comparison": self.tables.get("Fact_Model_Comparison", pd.DataFrame()).to_dict(orient="records"),
            "governorate_accuracy": self.tables.get("Fact_Forecast_Accuracy", pd.DataFrame()).to_dict(orient="records"),
        }

    def get_grid_map_state(
        self,
        hour: int = 19,
        season: str = "Summer Peak (Jun–Aug)",
        sources: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Compute live snapshot of Egypt's national power grid for the selected hour,
        season, and active energy sources:
          - Active power plants with live MW dispatch & utilization %
          - All 27 governorates with live hourly demand MW, share %, net balance
          - Animated transmission flow corridors carrying energy between generation
            hubs and governorates (labeled by source & voltage kV)
        """
        hour = int(max(0, min(23, hour)))
        season_cfg = SEASON_MULTIPLIERS.get(season, SEASON_MULTIPLIERS["Annual Average"])
        active_sources = set(sources) if sources else {"Gas", "Hydro", "Solar", "Wind", "Oil"}

        # National hourly demand GW from real p2_hourly.csv scaled by season
        base_gw = float(self.hourly_curve.get(hour, 17.5))
        national_demand_mw = base_gw * 1000.0 * season_cfg["demand"]

        # 1. Compute live dispatch for every power plant
        plants_lookup: dict[str, dict[str, Any]] = {}
        plants_out: list[dict[str, Any]] = []
        source_totals_mw: dict[str, float] = {s: 0.0 for s in ["Gas", "Hydro", "Solar", "Wind", "Oil"]}

        for _, r in self.plants_df.iterrows():
            fuel = str(r["Fuel"])
            cap = float(r["Capacity MW"])
            cf = HOURLY_SOURCE_CURVES.get(fuel, HOURLY_SOURCE_CURVES["Gas"])[hour] * season_cfg.get(fuel, 1.0)
            cf = min(cf, 0.98)
            dispatch_mw = round(cap * cf, 1) if fuel in active_sources else 0.0
            if fuel in source_totals_mw:
                source_totals_mw[fuel] += dispatch_mw

            item = {
                "name": str(r["Plant"]),
                "fuel": fuel,
                "capacity_mw": round(cap, 1),
                "dispatch_mw": dispatch_mw,
                "utilization_pct": round(cf * 100.0, 1) if fuel in active_sources else 0.0,
                "lat": float(r["Latitude"]),
                "lon": float(r["Longitude"]),
                "color": SOURCE_COLORS.get(fuel, "#FF6B2B"),
                "highlight": str(r.get("Highlight", "")),
                "active": fuel in active_sources,
            }
            plants_lookup[item["name"]] = item
            plants_out.append(item)

        # 2. Compute live demand for all 27 Governorates
        gov_lookup: dict[str, dict[str, Any]] = {}
        govs_out: list[dict[str, Any]] = []
        total_share = float(self.govs_df["Share %"].sum())

        for _, g in self.govs_df.iterrows():
            share_frac = float(g["Share %"]) / max(total_share, 1e-6)
            demand_mw = round(national_demand_mw * share_frac, 1)
            item = {
                "name": str(g["Governorate"]),
                "population": int(g["Population"]),
                "annual_gwh": round(float(g["GWh"]) / 3.0, 1),  # Avg annual GWh across 3 FYs
                "total_3fy_gwh": round(float(g["GWh"]), 1),
                "share_pct": round(float(g["Share %"]), 2),
                "gap_pp": round(float(g["Gap pp"]), 2),
                "demand_mw": demand_mw,
                "lat": float(g["Latitude"]),
                "lon": float(g["Longitude"]),
                "incoming_sources": [],
                "incoming_mw": 0.0,
            }
            gov_lookup[item["name"]] = item
            govs_out.append(item)

        # 3. Compute active transmission corridors & flow magnitudes
        # Distribute each hub's dispatch across its outgoing corridors proportional to target governorate demand
        outgoing_by_plant: dict[str, list[tuple[str, str, int, str]]] = {}
        for plant_name, gov_name, src, kv, label in TRANSMISSION_CORRIDORS:
            if src not in active_sources:
                continue
            if plant_name not in plants_lookup or gov_name not in gov_lookup:
                continue
            outgoing_by_plant.setdefault(plant_name, []).append((gov_name, src, kv, label))

        flows_out: list[dict[str, Any]] = []
        for plant_name, targets in outgoing_by_plant.items():
            p = plants_lookup[plant_name]
            avail_mw = p["dispatch_mw"]
            if avail_mw <= 1.0:
                continue
            denom = sum(gov_lookup[t[0]]["demand_mw"] for t in targets) or 1.0
            for gov_name, src, kv, label in targets:
                g = gov_lookup[gov_name]
                weight = g["demand_mw"] / denom
                flow_mw = round(avail_mw * weight, 1)
                if flow_mw < 5.0:
                    continue
                g["incoming_mw"] = round(g["incoming_mw"] + flow_mw, 1)
                if src not in g["incoming_sources"]:
                    g["incoming_sources"].append(src)

                # Great-circle distance for display
                dlat = math.radians(g["lat"] - p["lat"])
                dlon = math.radians(g["lon"] - p["lon"])
                a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(p["lat"])) * math.cos(math.radians(g["lat"])) * math.sin(dlon / 2) ** 2
                dist_km = round(6371.0 * 2 * math.asin(min(1.0, math.sqrt(a))), 0)

                flows_out.append(
                    {
                        "from_plant": plant_name,
                        "to_governorate": gov_name,
                        "source": src,
                        "voltage_kv": kv,
                        "corridor_label": label,
                        "flow_mw": flow_mw,
                        "distance_km": int(dist_km),
                        "from_lat": p["lat"],
                        "from_lon": p["lon"],
                        "to_lat": g["lat"],
                        "to_lon": g["lon"],
                        "color": SOURCE_COLORS.get(src, "#FF6B2B"),
                    }
                )

        total_dispatch_mw = round(sum(source_totals_mw.values()), 1)
        renewable_mw = round(
            source_totals_mw["Hydro"] + source_totals_mw["Solar"] + source_totals_mw["Wind"], 1
        )
        renewable_live_pct = round((renewable_mw / max(total_dispatch_mw, 1.0)) * 100.0, 1)

        return {
            "hour": hour,
            "hour_label": f"{hour:02d}:00",
            "period": "Evening Peak (18:00–22:00)" if 18 <= hour <= 22 else ("Off-Peak (00:00–06:00)" if hour <= 6 else "Daytime Load"),
            "season": season,
            "active_sources": sorted(active_sources),
            "summary": {
                "national_demand_mw": round(national_demand_mw, 1),
                "total_dispatch_mw": total_dispatch_mw,
                "renewable_mw": renewable_mw,
                "renewable_share_pct": renewable_live_pct,
                "active_corridors": len(flows_out),
                "active_plants": sum(1 for p in plants_out if p["dispatch_mw"] > 0),
                "source_breakdown_mw": {k: round(v, 1) for k, v in source_totals_mw.items()},
            },
            "plants": plants_out,
            "governorates": govs_out,
            "flows": flows_out,
        }

    def _nearest_governorate(self, lat: float, lon: float) -> str:
        """Resolve a power plant's coordinates to its nearest Egyptian governorate."""
        best_gov = "Egypt"
        best_d2 = float("inf")
        for _, g in self.govs_df.iterrows():
            d2 = (float(g["Latitude"]) - lat) ** 2 + (float(g["Longitude"]) - lon) ** 2
            if d2 < best_d2:
                best_d2 = d2
                best_gov = str(g["Governorate"])
        return best_gov

    def get_live_plants_state(
        self,
        hour: int = 14,
        season: str = "Summer Peak (Jun–Aug)",
        source: str = "All",
    ) -> dict[str, Any]:
        """
        Independent live power plants & energy mix snapshot for the dedicated
        'Live Power Plants & Energy Mix Map' view.
        Enriches every plant with Governorate, Installed Capacity (MW), Live Dispatch (MW),
        Share % of National Generation, Utilization %, Annual Output (TWh/yr),
        Fuel Burn estimate, and 24-hour dispatch profile for real-time auto-ticking.
        """
        hour = int(max(0, min(23, hour)))
        season_cfg = SEASON_MULTIPLIERS.get(season, SEASON_MULTIPLIERS["Annual Average"])

        # Exact annual generation (GWh -> TWh) from top_plants.csv for flagship stations
        exact_twh_hints = {
            "New Administrative Capital (Siemens CCGT)": 28.78,
            "Burullus (Siemens CCGT)": 24.66,
            "Beni Suef (Siemens CCGT)": 23.55,
            "New Gas Shabab": 9.24,
            "Cairo West": 7.68,
            "October 6th": 7.12,
            "Nubaria": 6.96,
            "Abu Kir": 6.70,
            "Suez Gulf": 5.50,
        }
        source_labels = {
            "Gas": "Natural Gas / Thermal",
            "Oil": "Oil / Mazut",
            "Wind": "Wind Energy",
            "Solar": "Solar Energy",
            "Hydro": "Hydroelectric",
        }
        avg_annual_cf = {
            "Gas": 0.68,
            "Oil": 0.36,
            "Wind": 0.46,
            "Solar": 0.28,
            "Hydro": 0.62,
        }

        # Precompute 24h national total dispatch per hour (across ALL sources) so share % is exact
        hourly_nat_total = [0.0] * 24
        hourly_by_source: dict[str, list[float]] = {
            s: [0.0] * 24 for s in ["Gas", "Oil", "Wind", "Solar", "Hydro"]
        }
        raw_plants_cache: list[dict[str, Any]] = []

        for _, r in self.plants_df.iterrows():
            fuel = str(r["Fuel"])
            cap = float(r["Capacity MW"])
            curve = HOURLY_SOURCE_CURVES.get(fuel, HOURLY_SOURCE_CURVES["Gas"])
            s_mult = season_cfg.get(fuel, 1.0)
            h24 = [round(cap * min(curve[h] * s_mult, 0.98), 1) for h in range(24)]
            for h in range(24):
                hourly_nat_total[h] += h24[h]
                if fuel in hourly_by_source:
                    hourly_by_source[fuel][h] += h24[h]
            raw_plants_cache.append(
                {
                    "name": str(r["Plant"]),
                    "fuel": fuel,
                    "source_category": source_labels.get(fuel, fuel),
                    "capacity_mw": round(cap, 1),
                    "lat": float(r["Latitude"]),
                    "lon": float(r["Longitude"]),
                    "color": SOURCE_COLORS.get(fuel, "#FF6B2B"),
                    "highlight": str(r.get("Highlight", "")),
                    "h24": h24,
                }
            )

        nat_dispatch_now = max(hourly_nat_total[hour], 1.0)

        # Build per-source KPI summary (always across the full national grid for accurate Share %)
        source_summary: dict[str, dict[str, Any]] = {}
        for s in ["Gas", "Oil", "Wind", "Solar", "Hydro"]:
            sub = [p for p in raw_plants_cache if p["fuel"] == s]
            inst_mw = round(sum(p["capacity_mw"] for p in sub), 1)
            disp_mw = round(hourly_by_source[s][hour], 1)
            share_pct = round((disp_mw / nat_dispatch_now) * 100.0, 2)
            util_pct = round((disp_mw / max(inst_mw, 1.0)) * 100.0, 1) if inst_mw > 0 else 0.0
            source_summary[s] = {
                "fuel": s,
                "label": source_labels[s],
                "color": SOURCE_COLORS.get(s, "#FF6B2B"),
                "plant_count": len(sub),
                "installed_mw": inst_mw,
                "dispatch_mw": disp_mw,
                "share_pct": share_pct,
                "utilization_pct": util_pct,
            }

        # Normalize filter (supports "All", "Fuel" = Gas+Oil, or single source)
        filter_key = source.strip() if source else "All"
        if filter_key.lower() == "all":
            allowed_fuels = {"Gas", "Oil", "Wind", "Solar", "Hydro"}
        elif filter_key.lower() in ("fuel", "thermal", "fuel / thermal"):
            allowed_fuels = {"Gas", "Oil"}
        else:
            allowed_fuels = {filter_key}

        # Season day-counts for accurate seasonal GWh breakdown
        season_days = {
            "Summer Peak (Jun–Aug)": 92,
            "Spring / Autumn": 183,
            "Winter (Dec–Feb)": 90,
            "Annual Average": 365,
        }

        # Assemble enriched plants list
        plants_out: list[dict[str, Any]] = []
        annual_gwh_by_fuel: dict[str, float] = {s: 0.0 for s in ["Gas", "Oil", "Wind", "Solar", "Hydro"]}
        for p in raw_plants_cache:
            fuel = p["fuel"]
            cap = p["capacity_mw"]
            disp = p["h24"][hour]
            share_pct = round((disp / nat_dispatch_now) * 100.0, 2)
            util_pct = round((disp / max(cap, 1.0)) * 100.0, 1) if cap > 0 else 0.0
            gov = self._nearest_governorate(p["lat"], p["lon"])

            cat_inst = max(source_summary[fuel]["installed_mw"], 1.0)
            share_of_cat_pct = round((cap / cat_inst) * 100.0, 2)

            if p["name"] in exact_twh_hints:
                ann_twh = exact_twh_hints[p["name"]]
                ann_basis = "EEHC Reported"
            else:
                ann_twh = round((cap * avg_annual_cf.get(fuel, 0.5) * 8760.0) / 1e6, 3)
                ann_basis = "Estimated"
            ann_gwh = round(ann_twh * 1000.0, 1)
            annual_gwh_by_fuel[fuel] = annual_gwh_by_fuel.get(fuel, 0.0) + ann_gwh

            # Compute seasonal breakdown across EEHC season profiles
            curve = HOURLY_SOURCE_CURVES.get(fuel, HOURLY_SOURCE_CURVES["Gas"])
            seasonal_rows: list[dict[str, Any]] = []
            for s_name in ["Summer Peak (Jun–Aug)", "Spring / Autumn", "Winter (Dec–Feb)", "Annual Average"]:
                s_mult = SEASON_MULTIPLIERS[s_name].get(fuel, 1.0)
                s_h24 = [cap * min(curve[h] * s_mult, 0.98) for h in range(24)]
                s_peak = round(max(s_h24), 1)
                s_avg = round(sum(s_h24) / 24.0, 1)
                s_util = round((s_avg / max(cap, 1.0)) * 100.0, 1) if cap > 0 else 0.0
                s_gwh = round((s_avg * 24.0 * season_days[s_name]) / 1000.0, 1)
                seasonal_rows.append(
                    {
                        "season": s_name,
                        "days": season_days[s_name],
                        "peak_mw": s_peak,
                        "avg_mw": s_avg,
                        "utilization_pct": s_util,
                        "seasonal_gwh": s_gwh,
                    }
                )

            if fuel == "Gas":
                gas_mmcm = round(disp * 0.0048, 2)
                fuel_info = f"~{gas_mmcm:.2f} M m³/day Natural Gas"
            elif fuel == "Oil":
                tons_day = round(disp * 5.8, 0)
                fuel_info = f"~{tons_day:,.0f} tons/day Mazut / Fuel Oil"
            elif fuel == "Wind":
                fuel_info = "Zero Fuel · Red Sea Wind Resource"
            elif fuel == "Solar":
                fuel_info = "Zero Fuel · Solar PV Irradiance"
            else:
                fuel_info = "Zero Fuel · Nile Hydroelectric Head"

            plants_out.append(
                {
                    "name": p["name"],
                    "governorate": gov,
                    "fuel": fuel,
                    "source_category": p["source_category"],
                    "color": p["color"],
                    "lat": p["lat"],
                    "lon": p["lon"],
                    "capacity_mw": cap,
                    "share_of_category_pct": share_of_cat_pct,
                    "dispatch_mw": disp,
                    "share_of_national_pct": share_pct,
                    "utilization_pct": util_pct,
                    "annual_output_twh": round(ann_twh, 2),
                    "annual_output_gwh": ann_gwh,
                    "annual_basis": ann_basis,
                    "fuel_consumption": fuel_info,
                    "highlight": p["highlight"],
                    "visible": fuel in allowed_fuels,
                    "hourly_dispatch_24h": p["h24"],
                    "seasonal_breakdown": seasonal_rows,
                }
            )

        # Attach annual_gwh to source_summary and build complete Fleet Category Totals table
        for s in ["Gas", "Oil", "Wind", "Solar", "Hydro"]:
            source_summary[s]["annual_gwh"] = round(annual_gwh_by_fuel.get(s, 0.0), 1)

        total_installed_mw = round(sum(p["capacity_mw"] for p in raw_plants_cache), 1)
        total_annual_gwh = round(sum(annual_gwh_by_fuel.values()), 1)

        gas_s = source_summary["Gas"]
        oil_s = source_summary["Oil"]
        fuel_inst = round(gas_s["installed_mw"] + oil_s["installed_mw"], 1)
        fuel_disp = round(gas_s["dispatch_mw"] + oil_s["dispatch_mw"], 1)
        fuel_ann = round(gas_s["annual_gwh"] + oil_s["annual_gwh"], 1)
        fuel_combined = {
            "key": "Fuel",
            "category": "Fuel / Thermal Combined (Gas + Oil)",
            "stations": gas_s["plant_count"] + oil_s["plant_count"],
            "installed_mw": fuel_inst,
            "dispatch_mw": fuel_disp,
            "utilization_pct": round((fuel_disp / max(fuel_inst, 1.0)) * 100.0, 1),
            "share_pct": round((fuel_disp / nat_dispatch_now) * 100.0, 2),
            "annual_gwh": fuel_ann,
            "color": SOURCE_COLORS["Gas"],
            "is_subtotal": True,
        }

        category_totals = [
            fuel_combined,
            {
                "key": "Gas",
                "category": "↳ Natural Gas / Thermal",
                "stations": gas_s["plant_count"],
                "installed_mw": gas_s["installed_mw"],
                "dispatch_mw": gas_s["dispatch_mw"],
                "utilization_pct": gas_s["utilization_pct"],
                "share_pct": gas_s["share_pct"],
                "annual_gwh": gas_s["annual_gwh"],
                "color": SOURCE_COLORS["Gas"],
                "is_subtotal": False,
            },
            {
                "key": "Oil",
                "category": "↳ Oil / Mazut",
                "stations": oil_s["plant_count"],
                "installed_mw": oil_s["installed_mw"],
                "dispatch_mw": oil_s["dispatch_mw"],
                "utilization_pct": oil_s["utilization_pct"],
                "share_pct": oil_s["share_pct"],
                "annual_gwh": oil_s["annual_gwh"],
                "color": SOURCE_COLORS["Oil"],
                "is_subtotal": False,
            },
            {
                "key": "Hydro",
                "category": "Hydroelectric",
                "stations": source_summary["Hydro"]["plant_count"],
                "installed_mw": source_summary["Hydro"]["installed_mw"],
                "dispatch_mw": source_summary["Hydro"]["dispatch_mw"],
                "utilization_pct": source_summary["Hydro"]["utilization_pct"],
                "share_pct": source_summary["Hydro"]["share_pct"],
                "annual_gwh": source_summary["Hydro"]["annual_gwh"],
                "color": SOURCE_COLORS["Hydro"],
                "is_subtotal": False,
            },
            {
                "key": "Solar",
                "category": "Solar Energy",
                "stations": source_summary["Solar"]["plant_count"],
                "installed_mw": source_summary["Solar"]["installed_mw"],
                "dispatch_mw": source_summary["Solar"]["dispatch_mw"],
                "utilization_pct": source_summary["Solar"]["utilization_pct"],
                "share_pct": source_summary["Solar"]["share_pct"],
                "annual_gwh": source_summary["Solar"]["annual_gwh"],
                "color": SOURCE_COLORS["Solar"],
                "is_subtotal": False,
            },
            {
                "key": "Wind",
                "category": "Wind Energy",
                "stations": source_summary["Wind"]["plant_count"],
                "installed_mw": source_summary["Wind"]["installed_mw"],
                "dispatch_mw": source_summary["Wind"]["dispatch_mw"],
                "utilization_pct": source_summary["Wind"]["utilization_pct"],
                "share_pct": source_summary["Wind"]["share_pct"],
                "annual_gwh": source_summary["Wind"]["annual_gwh"],
                "color": SOURCE_COLORS["Wind"],
                "is_subtotal": False,
            },
            {
                "key": "All",
                "category": f"NATIONAL FLEET GRAND TOTAL ({len(plants_out)} Stations)",
                "stations": len(plants_out),
                "installed_mw": total_installed_mw,
                "dispatch_mw": round(nat_dispatch_now, 1),
                "utilization_pct": round((nat_dispatch_now / max(total_installed_mw, 1.0)) * 100.0, 1),
                "share_pct": 100.0,
                "annual_gwh": total_annual_gwh,
                "color": "#14B8A6",
                "is_subtotal": True,
            },
        ]

        return {
            "hour": hour,
            "hour_label": f"{hour:02d}:00",
            "period": (
                "Evening Peak (18:00–22:00)"
                if 18 <= hour <= 22
                else ("Off-Peak (00:00–06:00)" if hour <= 6 else "Daytime Load")
            ),
            "season": season,
            "source_filter": filter_key,
            "totals": {
                "total_plants": len(plants_out),
                "visible_plants": sum(1 for p in plants_out if p["visible"]),
                "total_installed_mw": total_installed_mw,
                "total_dispatch_mw": round(nat_dispatch_now, 1),
                "overall_utilization_pct": round((nat_dispatch_now / max(total_installed_mw, 1.0)) * 100.0, 1),
                "total_annual_gwh": total_annual_gwh,
            },
            "source_summary": source_summary,
            "fuel_combined_summary": fuel_combined,
            "category_totals": category_totals,
            "hourly_totals_24h": [round(x, 1) for x in hourly_nat_total],
            "hourly_by_source_24h": {
                k: [round(x, 1) for x in v] for k, v in hourly_by_source.items()
            },
            "plants": plants_out,
        }
