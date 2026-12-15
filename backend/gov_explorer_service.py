"""
Ultra-Fast Single-Governorate Intelligence Data Engine (EEHC).

Unifies the complete Historical Actuals (`EEHC_Fact_Energy.csv`, FY 2022/23–FY 2024/25)
with the AI Forecast (`eehc_hourly_predictions_by_gov_2025_2028.csv`, FY 2025/26–FY 2027/28)
across all 27 Egyptian governorates (1,420,416 hourly rows = 52,608 continuous hours/gov).

Performance design:
  - Compiles compact, sorted Parquet tables on first run into `eehc_web_app/data/gov_cache/`
    with `gov_hourly.parquet` written at exactly 1 row group per governorate (52,608 rows)
    for sub-15ms PyArrow predicate pushdown reads.
  - Pre-computes `gov_directory.parquet` (27 rows), `gov_yearly.parquet` (162 rows),
    `gov_weekly.parquet` (~8,450 rows), and `gov_daily.parquet` (59,184 rows).
  - Supports dynamic sub-20ms filtering and re-aggregation by Period Type (`All Combined`,
    `Actual Only`, `AI Forecast Only`), Fiscal Year, and custom Date Range.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

APP_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = APP_DIR.parent
CACHE_DIR = APP_DIR / "data" / "gov_cache"
BI_DIR = APP_DIR / "data" / "bi_tables"

FACT_CSV = WORKSPACE_DIR / "EEHC_Fact_Energy.csv"
PRED_CSV = WORKSPACE_DIR / "eehc_hourly_predictions_by_gov_2025_2028.csv"
DIM_GOV_CSV = WORKSPACE_DIR / "EEHC_Dim_Governorate.csv"
DIM_CUST_CSV = WORKSPACE_DIR / "EEHC_Dim_Customer_Type.csv"
GOV_COORDS_CSV = BI_DIR / "p6_gov.csv"

CACHE_VERSION = "v1"
DIR_PQ = CACHE_DIR / f"gov_directory_{CACHE_VERSION}.parquet"
HOURLY_PQ = CACHE_DIR / f"gov_hourly_{CACHE_VERSION}.parquet"
HOURLY_DIR = CACHE_DIR / "hourly"
DAILY_PQ = CACHE_DIR / f"gov_daily_{CACHE_VERSION}.parquet"
WEEKLY_PQ = CACHE_DIR / f"gov_weekly_{CACHE_VERSION}.parquet"
YEARLY_PQ = CACHE_DIR / f"gov_yearly_{CACHE_VERSION}.parquet"

FISCAL_YEAR_ORDER = [
    "FY 2022/23",
    "FY 2023/24",
    "FY 2024/25",
    "FY 2025/26",
    "FY 2026/27",
    "FY 2027/28",
]

# Common spelling aliases so instant search finds governorates seamlessly
GOVERNORATE_ALIASES: dict[str, list[str]] = {
    "Asyut": ["Assiut", "Assyut", "أسيوط"],
    "Cairo": ["Al Qahirah", "القاهرة"],
    "Giza": ["Al Jizah", "الجيزة"],
    "Alexandria": ["Alex", "الإسكندرية"],
    "Qalyubia": ["Qaliubiya", "Kaliobia", "القليوبية"],
    "Sharqia": ["Sharkia", "الشرقية"],
    "Dakahlia": ["Dakahliya", "الدقهلية"],
    "Beheira": ["Behera", "البحيرة"],
    "Monufia": ["Menoufia", "Menofia", "المنوفية"],
    "Gharbia": ["Gharbiya", "الغربية"],
    "Fayoum": ["Faiyum", "Fayum", "الفيوم"],
    "Beni Suef": ["Bani Sweif", "بني سويف"],
    "Minya": ["Al Minya", "المنيا"],
    "Sohag": ["Suhag", "سوهاج"],
    "Qena": ["قنا"],
    "Luxor": ["الأقصر"],
    "Aswan": ["أسوان"],
    "Red Sea": ["Al Bahr Al Ahmar", "البحر الأحمر"],
    "New Valley": ["Wadi Al Jadid", "الوادي الجديد"],
    "Matrouh": ["Matruh", "Marsa Matrouh", "مطروح"],
    "Kafr El Sheikh": ["Kafr El-Sheikh", "كفر الشيخ"],
    "Damietta": ["Dumyat", "دمياط"],
    "Port Said": ["بورسعيد"],
    "Ismailia": ["الإسماعيلية"],
    "Suez": ["السويس"],
    "North Sinai": ["شمال سيناء"],
    "South Sinai": ["جنوب سيناء"],
}


def _compute_fiscal_year(dates: pd.Series) -> pd.Series:
    """Map datetime series to EEHC Fiscal Year (July 1 – June 30), e.g., FY 2022/23."""
    dt = pd.to_datetime(dates)
    start_yr = np.where(dt.dt.month >= 7, dt.dt.year, dt.dt.year - 1)
    end_yr_2d = (start_yr + 1) % 100
    return pd.Series(
        [f"FY {y}/{e:02d}" for y, e in zip(start_yr, end_yr_2d)],
        index=dates.index,
        dtype="object",
    )


def _compute_regime(hours: pd.Series) -> pd.Series:
    """Official EEHC hourly load regime classification."""
    h = hours.to_numpy()
    regime = np.where(
        (h >= 18) & (h <= 22),
        "Evening Peak",
        np.where((h >= 7) & (h <= 17), "Daytime", "Off-Peak"),
    )
    return pd.Series(regime, index=hours.index, dtype="object")


def _normalize_fy_label(fy: str) -> str:
    """Normalize 'FY 2025/2026' -> 'FY 2025/26'."""
    s = str(fy).strip()
    if len(s) == 12 and "/" in s:  # e.g. FY 2025/2026
        parts = s.split("/")
        return f"{parts[0]}/{parts[1][-2:]}"
    return s


def build_governorate_cache(force: bool = False) -> None:
    """Compile the unified Actual + AI Forecast Parquet store for sub-20ms queries."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    has_hourly = HOURLY_PQ.exists() or (HOURLY_DIR.exists() and len(list(HOURLY_DIR.glob("*.parquet"))) >= 27)
    if (
        not force
        and DIR_PQ.exists()
        and has_hourly
        and DAILY_PQ.exists()
        and WEEKLY_PQ.exists()
        and YEARLY_PQ.exists()
    ):
        return

    # 1. Load Dimensions & Coordinates
    dim_gov = pd.read_csv(DIM_GOV_CSV)
    dim_cust = pd.read_csv(DIM_CUST_CSV)
    gov_coords = pd.read_csv(GOV_COORDS_CSV)[["Governorate", "Latitude", "Longitude"]]
    gov_map = dict(zip(dim_gov["GovernorateKey"], dim_gov["Governorate"]))
    cust_map = dict(zip(dim_cust["CustomerTypeKey"], dim_cust["Customer_Type"]))

    # 2. Load Historical Actuals (2.13M rows -> 710k hourly + exact sector breakdown per gov)
    fact_raw = pd.read_csv(
        FACT_CSV,
        usecols=[
            "Date",
            "TimeKey",
            "GovernorateKey",
            "CustomerTypeKey",
            "ElectricityConsumptionKWh",
        ],
        dtype={
            "Date": "object",
            "TimeKey": "int32",
            "GovernorateKey": "int16",
            "CustomerTypeKey": "int8",
            "ElectricityConsumptionKWh": "float64",
        },
    )
    fact_raw["Governorate"] = fact_raw["GovernorateKey"].map(gov_map)
    fact_raw["Customer_Type"] = fact_raw["CustomerTypeKey"].map(cust_map)

    # Exact Sector Breakdown (%) per Governorate from Historical Actuals
    sector_piv = (
        fact_raw.groupby(["Governorate", "Customer_Type"], observed=True)["ElectricityConsumptionKWh"]
        .sum()
        .unstack(fill_value=0.0)
    )
    sector_tot = sector_piv.sum(axis=1).replace(0, np.nan)
    sector_pct = pd.DataFrame(
        {
            "Governorate": sector_piv.index,
            "Residential_Pct": (sector_piv.get("Residential", 0.0) / sector_tot * 100.0).round(2).values,
            "Industrial_Pct": (sector_piv.get("Industrial", 0.0) / sector_tot * 100.0).round(2).values,
            "Commercial_Pct": (sector_piv.get("Commercial", 0.0) / sector_tot * 100.0).round(2).values,
        }
    )

    # Aggregate Historical Actuals to Hourly per Governorate
    fact_hourly = (
        fact_raw.groupby(["Governorate", "Date", "TimeKey"], sort=False, observed=True)["ElectricityConsumptionKWh"]
        .sum()
        .reset_index()
    )
    del fact_raw

    fact_hourly["Hour"] = (fact_hourly["TimeKey"] // 100).astype("int8")
    fact_hourly["Load_MW"] = (fact_hourly["ElectricityConsumptionKWh"] / 1000.0).astype("float32")
    fact_hourly["Consumption_GWh"] = (fact_hourly["ElectricityConsumptionKWh"] / 1_000_000.0).astype("float32")
    fact_hourly["Timestamp"] = (
        fact_hourly["Date"] + " " + fact_hourly["Hour"].astype(str).str.zfill(2) + ":00"
    )
    fact_hourly["Fiscal_Year"] = _compute_fiscal_year(fact_hourly["Date"])
    fact_hourly["Period_Type"] = "Actual"
    fact_hourly["Regime"] = _compute_regime(fact_hourly["Hour"])
    fact_hourly = fact_hourly[
        [
            "Governorate",
            "Timestamp",
            "Date",
            "Hour",
            "Fiscal_Year",
            "Period_Type",
            "Load_MW",
            "Consumption_GWh",
            "Regime",
        ]
    ]

    # 3. Load AI Forecast Hourly Dataset (710,208 rows)
    pred_raw = pd.read_csv(
        PRED_CSV,
        usecols=[
            "Date_Only",
            "Hour",
            "Fiscal_Year",
            "Governorate",
            "Predicted_Electricity_Consumption_kWh",
        ],
        dtype={
            "Date_Only": "object",
            "Hour": "int8",
            "Fiscal_Year": "object",
            "Governorate": "object",
            "Predicted_Electricity_Consumption_kWh": "float64",
        },
    )
    pred_hourly = pd.DataFrame(
        {
            "Governorate": pred_raw["Governorate"],
            "Timestamp": pred_raw["Date_Only"] + " " + pred_raw["Hour"].astype(str).str.zfill(2) + ":00",
            "Date": pred_raw["Date_Only"],
            "Hour": pred_raw["Hour"].astype("int8"),
            "Fiscal_Year": pred_raw["Fiscal_Year"].map(_normalize_fy_label),
            "Period_Type": "AI Forecast",
            "Load_MW": (pred_raw["Predicted_Electricity_Consumption_kWh"] / 1000.0).astype("float32"),
            "Consumption_GWh": (pred_raw["Predicted_Electricity_Consumption_kWh"] / 1_000_000.0).astype("float32"),
            "Regime": _compute_regime(pred_raw["Hour"]),
        }
    )
    del pred_raw

    # 4. Combine into Continuous 6-FY Unified Hourly Table (1,420,416 rows)
    unified = pd.concat([fact_hourly, pred_hourly], ignore_index=True)
    del fact_hourly, pred_hourly
    unified = unified.sort_values(["Governorate", "Timestamp"], kind="mergesort").reset_index(drop=True)

    # Write Hourly Parquet with 1 row group per governorate (52,608 rows each) for instant pushdown
    table = pa.Table.from_pandas(unified, preserve_index=False)
    rows_per_gov = len(unified) // unified["Governorate"].nunique()
    pq.write_table(table, HOURLY_PQ, compression="snappy", row_group_size=rows_per_gov)

    # 5. Pre-Compute Daily Aggregation (59,184 rows)
    daily = (
        unified.groupby(["Governorate", "Date", "Fiscal_Year", "Period_Type"], sort=True, observed=True)
        .agg(
            Daily_Total_GWh=("Consumption_GWh", "sum"),
            Daily_Peak_MW=("Load_MW", "max"),
            Daily_Avg_MW=("Load_MW", "mean"),
        )
        .reset_index()
    )
    dt_daily = pd.to_datetime(daily["Date"])
    # Egypt weekend = Friday (4) & Saturday (5)
    daily["Day_Type"] = np.where(dt_daily.dt.dayofweek.isin([4, 5]), "Fri–Sat", "Weekday")
    daily["Daily_Total_GWh"] = daily["Daily_Total_GWh"].round(4)
    daily["Daily_Peak_MW"] = daily["Daily_Peak_MW"].round(2)
    daily["Daily_Avg_MW"] = daily["Daily_Avg_MW"].round(2)
    daily = daily[
        [
            "Governorate",
            "Date",
            "Day_Type",
            "Daily_Total_GWh",
            "Daily_Peak_MW",
            "Daily_Avg_MW",
            "Period_Type",
            "Fiscal_Year",
        ]
    ]
    daily.to_parquet(DAILY_PQ, index=False, compression="snappy")

    # 6. Pre-Compute Weekly Aggregation (~8,450 rows)
    iso = dt_daily.dt.isocalendar()
    daily_wk = daily.copy()
    daily_wk["Year_Week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    weekly = (
        daily_wk.groupby(["Governorate", "Year_Week", "Period_Type"], sort=True, observed=True)
        .agg(
            Week_Start=("Date", "min"),
            Week_End=("Date", "max"),
            Fiscal_Year=("Fiscal_Year", "first"),
            Weekly_Total_GWh=("Daily_Total_GWh", "sum"),
            Weekly_Peak_MW=("Daily_Peak_MW", "max"),
            Weekly_Avg_MW=("Daily_Avg_MW", "mean"),
        )
        .reset_index()
        .sort_values(["Governorate", "Week_Start"])
        .reset_index(drop=True)
    )
    weekly["WoW_Growth_Pct"] = (
        weekly.groupby("Governorate")["Weekly_Total_GWh"].pct_change() * 100.0
    ).round(2)
    weekly["Weekly_Total_GWh"] = weekly["Weekly_Total_GWh"].round(3)
    weekly["Weekly_Peak_MW"] = weekly["Weekly_Peak_MW"].round(2)
    weekly["Weekly_Avg_MW"] = weekly["Weekly_Avg_MW"].round(2)
    weekly = weekly[
        [
            "Governorate",
            "Year_Week",
            "Week_Start",
            "Week_End",
            "Weekly_Total_GWh",
            "Weekly_Peak_MW",
            "Weekly_Avg_MW",
            "WoW_Growth_Pct",
            "Period_Type",
            "Fiscal_Year",
        ]
    ]
    weekly.to_parquet(WEEKLY_PQ, index=False, compression="snappy")

    # 7. Pre-Compute Yearly Aggregation (162 rows = 27 govs × 6 FYs)
    yearly = (
        unified.groupby(["Governorate", "Fiscal_Year", "Period_Type"], sort=True, observed=True)
        .agg(
            Annual_Total_GWh=("Consumption_GWh", "sum"),
            Annual_Peak_MW=("Load_MW", "max"),
            Annual_Avg_MW=("Load_MW", "mean"),
            Hours_Count=("Load_MW", "count"),
        )
        .reset_index()
    )
    fy_rank = {fy: i for i, fy in enumerate(FISCAL_YEAR_ORDER)}
    yearly["_fy_ord"] = yearly["Fiscal_Year"].map(fy_rank).fillna(99)
    yearly = yearly.sort_values(["Governorate", "_fy_ord"]).drop(columns=["_fy_ord"]).reset_index(drop=True)
    yearly["YoY_Growth_Pct"] = (
        yearly.groupby("Governorate")["Annual_Total_GWh"].pct_change() * 100.0
    ).round(2)
    yearly["Annual_Total_GWh"] = yearly["Annual_Total_GWh"].round(2)
    yearly["Annual_Total_TWh"] = (yearly["Annual_Total_GWh"] / 1000.0).round(4)
    yearly["Annual_Peak_MW"] = yearly["Annual_Peak_MW"].round(2)
    yearly["Annual_Avg_MW"] = yearly["Annual_Avg_MW"].round(2)
    yearly.to_parquet(YEARLY_PQ, index=False, compression="snappy")

    # 8. Build 27-Governorate Executive Directory & Complete KPI Summary
    hist_df = unified[unified["Period_Type"] == "Actual"]
    fcst_df = unified[unified["Period_Type"] == "AI Forecast"]

    hist_agg = (
        hist_df.groupby("Governorate", observed=True)
        .agg(
            Hist_Total_GWh=("Consumption_GWh", "sum"),
            Hist_Avg_MW=("Load_MW", "mean"),
            Hist_Peak_MW=("Load_MW", "max"),
        )
        .reset_index()
    )
    hist_peak_idx = hist_df.groupby("Governorate", observed=True)["Load_MW"].idxmax()
    hist_peak_ts = hist_df.loc[hist_peak_idx, ["Governorate", "Timestamp"]].rename(
        columns={"Timestamp": "Hist_Peak_Timestamp"}
    )

    fcst_agg = (
        fcst_df.groupby("Governorate", observed=True)
        .agg(
            Forecast_Total_GWh=("Consumption_GWh", "sum"),
            Forecast_Avg_MW=("Load_MW", "mean"),
            Forecast_Peak_MW=("Load_MW", "max"),
        )
        .reset_index()
    )
    fcst_peak_idx = fcst_df.groupby("Governorate", observed=True)["Load_MW"].idxmax()
    fcst_peak_ts = fcst_df.loc[fcst_peak_idx, ["Governorate", "Timestamp"]].rename(
        columns={"Timestamp": "Forecast_Peak_Timestamp"}
    )

    comb_agg = (
        unified.groupby("Governorate", observed=True)
        .agg(
            Combined_Total_GWh=("Consumption_GWh", "sum"),
            Avg_Hourly_MW=("Load_MW", "mean"),
            AllTime_Peak_MW=("Load_MW", "max"),
        )
        .reset_index()
    )
    comb_peak_idx = unified.groupby("Governorate", observed=True)["Load_MW"].idxmax()
    comb_peak_ts = unified.loc[comb_peak_idx, ["Governorate", "Timestamp", "Period_Type"]].rename(
        columns={"Timestamp": "AllTime_Peak_Timestamp", "Period_Type": "AllTime_Peak_Type"}
    )

    directory = (
        dim_gov[["Governorate", "Population"]]
        .merge(gov_coords, on="Governorate", how="left")
        .merge(hist_agg, on="Governorate", how="left")
        .merge(hist_peak_ts, on="Governorate", how="left")
        .merge(fcst_agg, on="Governorate", how="left")
        .merge(fcst_peak_ts, on="Governorate", how="left")
        .merge(comb_agg, on="Governorate", how="left")
        .merge(comb_peak_ts, on="Governorate", how="left")
        .merge(sector_pct, on="Governorate", how="left")
    )

    nat_hist_total = float(directory["Hist_Total_GWh"].sum())
    directory["National_Share_Pct"] = (directory["Hist_Total_GWh"] / nat_hist_total * 100.0).round(2)
    directory["Hist_Total_TWh"] = (directory["Hist_Total_GWh"] / 1000.0).round(3)
    directory["Forecast_Total_TWh"] = (directory["Forecast_Total_GWh"] / 1000.0).round(3)
    directory["Combined_Total_TWh"] = (directory["Combined_Total_GWh"] / 1000.0).round(3)
    directory["Load_Factor_Pct"] = (
        directory["Avg_Hourly_MW"] / directory["AllTime_Peak_MW"].replace(0, np.nan) * 100.0
    ).round(2)
    directory["Hist_Load_Factor_Pct"] = (
        directory["Hist_Avg_MW"] / directory["Hist_Peak_MW"].replace(0, np.nan) * 100.0
    ).round(2)
    directory["Forecast_Growth_Pct"] = (
        (directory["Forecast_Total_GWh"] - directory["Hist_Total_GWh"])
        / directory["Hist_Total_GWh"].replace(0, np.nan)
        * 100.0
    ).round(2)

    for col in [
        "Hist_Total_GWh",
        "Forecast_Total_GWh",
        "Combined_Total_GWh",
        "Hist_Avg_MW",
        "Forecast_Avg_MW",
        "Avg_Hourly_MW",
        "Hist_Peak_MW",
        "Forecast_Peak_MW",
        "AllTime_Peak_MW",
    ]:
        directory[col] = directory[col].round(2)

    directory = directory.sort_values("Combined_Total_GWh", ascending=False).reset_index(drop=True)
    directory["Rank"] = np.arange(1, len(directory) + 1)
    directory.to_parquet(DIR_PQ, index=False, compression="snappy")


class GovernorateExplorerService:
    """Sub-20ms query service for the Single-Governorate Intelligence Explorer."""

    def __init__(self):
        build_governorate_cache(force=False)
        self.directory_df = pd.read_parquet(DIR_PQ)
        self.daily_df = pd.read_parquet(DAILY_PQ)
        self.weekly_df = pd.read_parquet(WEEKLY_PQ)
        self.yearly_df = pd.read_parquet(YEARLY_PQ)
        self.governorates: list[str] = self.directory_df["Governorate"].tolist()
        self._dir_map: dict[str, dict[str, Any]] = {
            row["Governorate"]: {
                k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else (int(v) if isinstance(v, (int, np.integer)) else v))
                for k, v in row.items()
            }
            for row in self.directory_df.to_dict(orient="records")
        }

    def get_directory(self) -> dict[str, Any]:
        """Return all 27 governorates sorted by total consumption plus national totals."""
        rows = [self._dir_map[g] for g in self.governorates]
        return {
            "count": len(rows),
            "national_hist_twh": round(float(self.directory_df["Hist_Total_GWh"].sum()) / 1000.0, 2),
            "national_forecast_twh": round(float(self.directory_df["Forecast_Total_GWh"].sum()) / 1000.0, 2),
            "national_combined_twh": round(float(self.directory_df["Combined_Total_GWh"].sum()) / 1000.0, 2),
            "fiscal_years": FISCAL_YEAR_ORDER,
            "date_min": "2022-07-01",
            "date_max": "2028-06-30",
            "governorates": rows,
        }

    def get_governorate_profile(self, governorate: str) -> dict[str, Any]:
        """Return full executive KPIs, peak timestamps, sector breakdown, and 6-FY summary."""
        if governorate not in self._dir_map:
            raise ValueError(f"Unknown governorate '{governorate}'. Valid: {self.governorates}")
        kpis = dict(self._dir_map[governorate])
        yr = self.yearly_df[self.yearly_df["Governorate"] == governorate].drop(columns=["Governorate"]).copy()
        return {
            "governorate": governorate,
            "kpis": kpis,
            "aliases": GOVERNORATE_ALIASES.get(governorate, []),
            "yearly_summary": self.df_to_json_records(yr),
            "fiscal_years": FISCAL_YEAR_ORDER,
        }

    @staticmethod
    def df_to_json_records(df: pd.DataFrame) -> list[dict[str, Any]]:
        """Convert DataFrame to strict JSON-safe records (no NaN/Inf/numpy scalars)."""
        records: list[dict[str, Any]] = []
        for row in df.to_dict(orient="records"):
            clean: dict[str, Any] = {}
            for k, v in row.items():
                if v is None or (isinstance(v, (float, np.floating)) and (np.isnan(v) or np.isinf(v))):
                    clean[k] = None
                elif isinstance(v, (float, np.floating)):
                    clean[k] = round(float(v), 5)
                elif isinstance(v, (int, np.integer)):
                    clean[k] = int(v)
                else:
                    clean[k] = v
            records.append(clean)
        return records

    def get_governorate_hourly_df(
        self,
        governorate: str,
        period: str = "all",
        fiscal_year: str = "All",
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        """Read a single governorate's hourly data via PyArrow predicate pushdown (<15ms)."""
        if governorate not in self._dir_map:
            raise ValueError(f"Unknown governorate '{governorate}'.")

        per_gov_pq = HOURLY_DIR / f"{governorate}.parquet"
        if per_gov_pq.exists():
            df = pd.read_parquet(per_gov_pq)
        else:
            df = pd.read_parquet(HOURLY_PQ, filters=[("Governorate", "==", governorate)])
        df = self._apply_filters(df, period=period, fiscal_year=fiscal_year, start_date=start_date, end_date=end_date)
        return df

    @staticmethod
    def _apply_filters(
        df: pd.DataFrame,
        period: str = "all",
        fiscal_year: str = "All",
        start_date: str | None = None,
        end_date: str | None = None,
        date_col: str = "Date",
    ) -> pd.DataFrame:
        mask = pd.Series(True, index=df.index)
        p = period.lower().strip()
        if p in ("actual", "actual only"):
            mask &= df["Period_Type"] == "Actual"
        elif p in ("forecast", "ai forecast", "ai forecast only"):
            mask &= df["Period_Type"] == "AI Forecast"

        if fiscal_year and fiscal_year not in ("All", "All Fiscal Years"):
            mask &= df["Fiscal_Year"] == fiscal_year

        if start_date and date_col in df.columns:
            mask &= df[date_col] >= str(start_date)
        if end_date and date_col in df.columns:
            mask &= df[date_col] <= str(end_date)

        return df.loc[mask].copy()

    def get_governorate_aggregated_df(
        self,
        governorate: str,
        granularity: str = "yearly",
        period: str = "all",
        fiscal_year: str = "All",
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> tuple[pd.DataFrame, dict[str, Any]]:
        """
        Return the filtered & aggregated DataFrame plus a pinned Grand Total summary dict
        for the active granularity (`hourly`, `daily`, `weekly`, `yearly`).
        """
        if governorate not in self._dir_map:
            raise ValueError(f"Unknown governorate '{governorate}'.")

        g = granularity.lower().strip()
        has_date_filter = bool(start_date or end_date)
        is_full_dates = (
            (not start_date or str(start_date) <= "2022-07-01")
            and (not end_date or str(end_date) >= "2028-06-30")
        )

        if g == "hourly":
            df = self.get_governorate_hourly_df(governorate, period, fiscal_year, start_date, end_date)
            out = df[["Timestamp", "Period_Type", "Load_MW", "Consumption_GWh", "Regime", "Fiscal_Year"]].copy()
            out["Load_MW"] = out["Load_MW"].round(2)
            out["Consumption_GWh"] = out["Consumption_GWh"].round(5)
            summary = self._summarize_from_hourly(df)
            return out, summary

        if g == "daily":
            sub = self.daily_df[self.daily_df["Governorate"] == governorate]
            df = self._apply_filters(sub, period=period, fiscal_year=fiscal_year, start_date=start_date, end_date=end_date, date_col="Date")
            out = df[["Date", "Day_Type", "Daily_Total_GWh", "Daily_Peak_MW", "Daily_Avg_MW", "Period_Type", "Fiscal_Year"]].copy()
            summary = self._summarize_from_daily(df)
            return out, summary

        if g == "weekly":
            if has_date_filter and not is_full_dates:
                # Re-aggregate cleanly from filtered daily rows (<5ms)
                sub = self.daily_df[self.daily_df["Governorate"] == governorate]
                ddf = self._apply_filters(sub, period=period, fiscal_year=fiscal_year, start_date=start_date, end_date=end_date, date_col="Date")
                if ddf.empty:
                    empty_cols = ["Year_Week", "Week_Start", "Week_End", "Weekly_Total_GWh", "Weekly_Peak_MW", "Weekly_Avg_MW", "WoW_Growth_Pct", "Period_Type"]
                    return pd.DataFrame(columns=empty_cols), self._empty_summary()
                dt_d = pd.to_datetime(ddf["Date"])
                iso = dt_d.dt.isocalendar()
                ddf["Year_Week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
                wdf = (
                    ddf.groupby(["Year_Week", "Period_Type"], sort=True, observed=True)
                    .agg(
                        Week_Start=("Date", "min"),
                        Week_End=("Date", "max"),
                        Weekly_Total_GWh=("Daily_Total_GWh", "sum"),
                        Weekly_Peak_MW=("Daily_Peak_MW", "max"),
                        Weekly_Avg_MW=("Daily_Avg_MW", "mean"),
                    )
                    .reset_index()
                    .sort_values("Week_Start")
                    .reset_index(drop=True)
                )
                wdf["WoW_Growth_Pct"] = (wdf["Weekly_Total_GWh"].pct_change() * 100.0).round(2)
                wdf["Weekly_Total_GWh"] = wdf["Weekly_Total_GWh"].round(3)
                wdf["Weekly_Peak_MW"] = wdf["Weekly_Peak_MW"].round(2)
                wdf["Weekly_Avg_MW"] = wdf["Weekly_Avg_MW"].round(2)
                out = wdf[["Year_Week", "Week_Start", "Week_End", "Weekly_Total_GWh", "Weekly_Peak_MW", "Weekly_Avg_MW", "WoW_Growth_Pct", "Period_Type"]]
                summary = self._summarize_from_daily(ddf)
                return out, summary

            sub = self.weekly_df[self.weekly_df["Governorate"] == governorate]
            wdf = self._apply_filters(sub, period=period, fiscal_year=fiscal_year, date_col="Week_Start")
            out = wdf[["Year_Week", "Week_Start", "Week_End", "Weekly_Total_GWh", "Weekly_Peak_MW", "Weekly_Avg_MW", "WoW_Growth_Pct", "Period_Type"]].copy()
            # Recompute WoW within filtered subset
            if not out.empty:
                out["WoW_Growth_Pct"] = (out["Weekly_Total_GWh"].pct_change() * 100.0).round(2)
            ddf_for_summary = self._apply_filters(
                self.daily_df[self.daily_df["Governorate"] == governorate],
                period=period,
                fiscal_year=fiscal_year,
                date_col="Date",
            )
            summary = self._summarize_from_daily(ddf_for_summary)
            return out, summary

        # Default: yearly
        if has_date_filter and not is_full_dates:
            sub = self.daily_df[self.daily_df["Governorate"] == governorate]
            ddf = self._apply_filters(sub, period=period, fiscal_year=fiscal_year, start_date=start_date, end_date=end_date, date_col="Date")
            if ddf.empty:
                empty_cols = ["Fiscal_Year", "Annual_Total_GWh", "Annual_Total_TWh", "Annual_Peak_MW", "Annual_Avg_MW", "YoY_Growth_Pct", "Period_Type"]
                return pd.DataFrame(columns=empty_cols), self._empty_summary()
            ydf = (
                ddf.groupby(["Fiscal_Year", "Period_Type"], sort=True, observed=True)
                .agg(
                    Annual_Total_GWh=("Daily_Total_GWh", "sum"),
                    Annual_Peak_MW=("Daily_Peak_MW", "max"),
                    Annual_Avg_MW=("Daily_Avg_MW", "mean"),
                )
                .reset_index()
            )
            fy_rank = {fy: i for i, fy in enumerate(FISCAL_YEAR_ORDER)}
            ydf["_ord"] = ydf["Fiscal_Year"].map(fy_rank).fillna(99)
            ydf = ydf.sort_values("_ord").drop(columns=["_ord"]).reset_index(drop=True)
            ydf["YoY_Growth_Pct"] = (ydf["Annual_Total_GWh"].pct_change() * 100.0).round(2)
            ydf["Annual_Total_GWh"] = ydf["Annual_Total_GWh"].round(2)
            ydf["Annual_Total_TWh"] = (ydf["Annual_Total_GWh"] / 1000.0).round(4)
            ydf["Annual_Peak_MW"] = ydf["Annual_Peak_MW"].round(2)
            ydf["Annual_Avg_MW"] = ydf["Annual_Avg_MW"].round(2)
            out = ydf[["Fiscal_Year", "Annual_Total_GWh", "Annual_Total_TWh", "Annual_Peak_MW", "Annual_Avg_MW", "YoY_Growth_Pct", "Period_Type"]]
            summary = self._summarize_from_daily(ddf)
            return out, summary

        sub = self.yearly_df[self.yearly_df["Governorate"] == governorate]
        ydf = self._apply_filters(sub, period=period, fiscal_year=fiscal_year)
        out = ydf[["Fiscal_Year", "Annual_Total_GWh", "Annual_Total_TWh", "Annual_Peak_MW", "Annual_Avg_MW", "YoY_Growth_Pct", "Period_Type"]].copy()
        if not out.empty:
            out["YoY_Growth_Pct"] = (out["Annual_Total_GWh"].pct_change() * 100.0).round(2)
        summary = self._summarize_from_yearly(ydf)
        return out, summary

    @staticmethod
    def _empty_summary() -> dict[str, Any]:
        return {
            "total_gwh": 0.0,
            "total_twh": 0.0,
            "peak_mw": 0.0,
            "avg_mw": 0.0,
            "load_factor_pct": 0.0,
            "actual_gwh": 0.0,
            "forecast_gwh": 0.0,
            "records": 0,
        }

    @staticmethod
    def _summarize_from_hourly(df: pd.DataFrame) -> dict[str, Any]:
        if df.empty:
            return GovernorateExplorerService._empty_summary()
        total_gwh = float(df["Consumption_GWh"].sum())
        peak_mw = float(df["Load_MW"].max())
        avg_mw = float(df["Load_MW"].mean())
        act_gwh = float(df.loc[df["Period_Type"] == "Actual", "Consumption_GWh"].sum())
        fcst_gwh = float(df.loc[df["Period_Type"] == "AI Forecast", "Consumption_GWh"].sum())
        return {
            "total_gwh": round(total_gwh, 2),
            "total_twh": round(total_gwh / 1000.0, 3),
            "peak_mw": round(peak_mw, 2),
            "avg_mw": round(avg_mw, 2),
            "load_factor_pct": round((avg_mw / peak_mw * 100.0) if peak_mw > 0 else 0.0, 2),
            "actual_gwh": round(act_gwh, 2),
            "forecast_gwh": round(fcst_gwh, 2),
            "records": int(len(df)),
        }

    @staticmethod
    def _summarize_from_daily(df: pd.DataFrame) -> dict[str, Any]:
        if df.empty:
            return GovernorateExplorerService._empty_summary()
        total_gwh = float(df["Daily_Total_GWh"].sum())
        peak_mw = float(df["Daily_Peak_MW"].max())
        avg_mw = float(df["Daily_Avg_MW"].mean())
        act_gwh = float(df.loc[df["Period_Type"] == "Actual", "Daily_Total_GWh"].sum())
        fcst_gwh = float(df.loc[df["Period_Type"] == "AI Forecast", "Daily_Total_GWh"].sum())
        return {
            "total_gwh": round(total_gwh, 2),
            "total_twh": round(total_gwh / 1000.0, 3),
            "peak_mw": round(peak_mw, 2),
            "avg_mw": round(avg_mw, 2),
            "load_factor_pct": round((avg_mw / peak_mw * 100.0) if peak_mw > 0 else 0.0, 2),
            "actual_gwh": round(act_gwh, 2),
            "forecast_gwh": round(fcst_gwh, 2),
            "records": int(len(df)),
        }

    @staticmethod
    def _summarize_from_yearly(df: pd.DataFrame) -> dict[str, Any]:
        if df.empty:
            return GovernorateExplorerService._empty_summary()
        total_gwh = float(df["Annual_Total_GWh"].sum())
        peak_mw = float(df["Annual_Peak_MW"].max())
        weights = df["Hours_Count"].to_numpy() if "Hours_Count" in df.columns else np.ones(len(df))
        avg_mw = float(np.average(df["Annual_Avg_MW"].to_numpy(), weights=weights))
        act_gwh = float(df.loc[df["Period_Type"] == "Actual", "Annual_Total_GWh"].sum())
        fcst_gwh = float(df.loc[df["Period_Type"] == "AI Forecast", "Annual_Total_GWh"].sum())
        return {
            "total_gwh": round(total_gwh, 2),
            "total_twh": round(total_gwh / 1000.0, 3),
            "peak_mw": round(peak_mw, 2),
            "avg_mw": round(avg_mw, 2),
            "load_factor_pct": round((avg_mw / peak_mw * 100.0) if peak_mw > 0 else 0.0, 2),
            "actual_gwh": round(act_gwh, 2),
            "forecast_gwh": round(fcst_gwh, 2),
            "records": int(len(df)),
        }
