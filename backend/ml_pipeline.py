"""
EEHC Global Panel Machine Learning Forecasting Engine.

Implements the exact leakage-free `PanelDetrendedForecaster` architecture
and winning `XGBoost Global Panel` regressor from `eehc_forecasting_pipeline.ipynb`:
  1. Per-Governorate closed-form OLS log-linear trend: log(y_{g,t}) = alpha_g + beta_g * t
  2. Global XGBoost regressor (`tree_method="hist"`, `enable_categorical=True`) on
     detrended log-residuals across all 27 Egyptian governorates simultaneously (29 features)
  3. Per-Governorate Duan smearing reconstruction + Split-Conformal 95% Prediction Intervals.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin, clone

APP_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = APP_DIR.parent
MODELS_DIR = APP_DIR / "models"
MODEL_PATH = MODELS_DIR / "eehc_xgb_panel_forecaster.joblib"
META_PATH = MODELS_DIR / "ml_metadata.json"

ORIGIN_TS = pd.Timestamp("2022-07-01 00:00:00")
SPLIT_DATE = pd.Timestamp("2024-07-01 00:00:00")
RANDOM_STATE = 42

# Exact winning hyperparameters from RandomizedSearchCV + PanelTimeSeriesSplit (5 folds)
WINNING_XGB_PARAMS = {
    "n_estimators": 600,
    "max_depth": 8,
    "learning_rate": 0.08,
    "subsample": 0.8,
    "colsample_bytree": 1.0,
    "reg_alpha": 0.1,
    "reg_lambda": 1.0,
    "tree_method": "hist",
    "enable_categorical": True,
    "random_state": RANDOM_STATE,
    "n_jobs": -1,
    "verbosity": 0,
}

# Exact 27 Egyptian Governorates in alphabetical category order
GOVERNORATES = [
    "Alexandria", "Aswan", "Asyut", "Beheira", "Beni Suef", "Cairo",
    "Dakahlia", "Damietta", "Fayoum", "Gharbia", "Giza", "Ismailia",
    "Kafr El Sheikh", "Luxor", "Matrouh", "Minya", "Monufia", "New Valley",
    "North Sinai", "Port Said", "Qalyubia", "Qena", "Red Sea", "Sharqia",
    "Sohag", "South Sinai", "Suez",
]
GOV_TO_CODE = {g: i for i, g in enumerate(GOVERNORATES)}


class PanelDetrendedForecaster(BaseEstimator, RegressorMixin):
    """
    Leakage-free Global Panel Forecaster:
      1. Fits vectorized per-Governorate log-linear trends strictly on the training fold.
      2. Fits a single Global ML regressor across all Governorates on detrended log-residuals.
      3. Reconstructs kWh predictions with per-Governorate Duan smearing factors.
    """

    def __init__(self, base_estimator=None, feature_cols=None):
        self.base_estimator = base_estimator
        self.feature_cols = feature_cols

    def fit(self, X: pd.DataFrame, y):
        y_arr = np.asarray(y, dtype=np.float64)
        log_y = np.log(np.clip(y_arr, 1e-6, None))
        t = X["time_idx"].to_numpy(dtype=np.float64)
        gcodes = X["gov_code"].to_numpy(dtype=np.int32)
        n_gov = int(gcodes.max()) + 1

        # 1. Vectorized per-Governorate OLS using np.bincount: log_y = alpha_g + beta_g * t
        counts = np.bincount(gcodes, minlength=n_gov).astype(np.float64)
        sum_t = np.bincount(gcodes, weights=t, minlength=n_gov)
        sum_y = np.bincount(gcodes, weights=log_y, minlength=n_gov)
        sum_tt = np.bincount(gcodes, weights=t * t, minlength=n_gov)
        sum_ty = np.bincount(gcodes, weights=t * log_y, minlength=n_gov)

        mean_t = np.divide(sum_t, counts, out=np.zeros(n_gov), where=counts > 0)
        mean_y = np.divide(sum_y, counts, out=np.zeros(n_gov), where=counts > 0)
        var_t = sum_tt - counts * (mean_t ** 2)
        cov_ty = sum_ty - counts * mean_t * mean_y

        self.beta_ = np.divide(cov_ty, var_t, out=np.zeros(n_gov), where=var_t > 0)
        self.alpha_ = mean_y - self.beta_ * mean_t
        trend_pred = self.alpha_[gcodes] + self.beta_[gcodes] * t

        # 2. Fit Global ML model on detrended log-residuals across all 27 Governorates
        residuals = log_y - trend_pred
        self.cols_ = (
            self.feature_cols
            if self.feature_cols is not None
            else [c for c in X.columns if c != "time_idx"]
        )
        self.estimator_ = clone(self.base_estimator)
        self.estimator_.fit(X[self.cols_], residuals)

        # 3. Per-Governorate Duan smearing correction
        in_sample_err = residuals - self.estimator_.predict(X[self.cols_])
        exp_err_sum = np.bincount(gcodes, weights=np.exp(in_sample_err), minlength=n_gov)
        self.smearing_ = np.divide(exp_err_sum, counts, out=np.ones(n_gov), where=counts > 0)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        t = X["time_idx"].to_numpy(dtype=np.float64)
        gcodes = X["gov_code"].to_numpy(dtype=np.int32)
        trend_pred = self.alpha_[gcodes] + self.beta_[gcodes] * t
        resid_pred = self.estimator_.predict(X[self.cols_])
        return np.exp(trend_pred + resid_pred) * self.smearing_[gcodes]


def build_panel_features(df_in: pd.DataFrame) -> pd.DataFrame:
    """
    Build 100% future-known panel features from (Date, Governorate, Population, Energy_Share_%).
    Preserves exact Governorate category ordering across train, val, and future grids.
    """
    dt = pd.to_datetime(df_in["Date"])
    f = pd.DataFrame(index=df_in.index)

    # Entity & static hierarchy columns
    f["Governorate"] = pd.Categorical(
        df_in["Governorate"], categories=GOVERNORATES, ordered=False
    )
    f["gov_code"] = df_in["Governorate"].map(GOV_TO_CODE).astype(np.int16)
    f["Population"] = df_in["Population"].astype(np.float64)
    f["Energy_Share_%"] = df_in["Energy_Share_%"].astype(np.float64)

    # Continuous time index (hours since 2022-07-01 00:00:00)
    f["time_idx"] = ((dt - ORIGIN_TS).dt.total_seconds() / 3600.0).astype(np.float64)

    # Calendar features
    f["hour"] = dt.dt.hour.astype(np.int8)
    f["dayofweek"] = dt.dt.dayofweek.astype(np.int8)
    f["day"] = dt.dt.day.astype(np.int8)
    f["month"] = dt.dt.month.astype(np.int8)
    f["quarter"] = dt.dt.quarter.astype(np.int8)
    f["dayofyear"] = dt.dt.dayofyear.astype(np.int16)

    # Egyptian weekend: Friday (4) and Saturday (5)
    f["is_weekend"] = dt.dt.dayofweek.isin([4, 5]).astype(np.int8)

    # Load regimes (0=Off-Peak 0-6, 1=Daytime 7-17, 2=Evening Peak 18-23)
    f["load_regime"] = np.select(
        [f["hour"] <= 6, f["hour"] <= 17], [0, 1], default=2
    ).astype(np.int8)
    f["is_evening_peak"] = (f["hour"] >= 18).astype(np.int8)
    f["is_off_peak"] = (f["hour"] <= 6).astype(np.int8)

    # Cyclical encodings (sin/cos)
    f["hour_sin"] = np.sin(2 * np.pi * f["hour"] / 24.0)
    f["hour_cos"] = np.cos(2 * np.pi * f["hour"] / 24.0)
    f["dow_sin"] = np.sin(2 * np.pi * f["dayofweek"] / 7.0)
    f["dow_cos"] = np.cos(2 * np.pi * f["dayofweek"] / 7.0)
    f["month_sin"] = np.sin(2 * np.pi * f["month"] / 12.0)
    f["month_cos"] = np.cos(2 * np.pi * f["month"] / 12.0)
    f["doy_sin"] = np.sin(2 * np.pi * f["dayofyear"] / 365.25)
    f["doy_cos"] = np.cos(2 * np.pi * f["dayofyear"] / 365.25)

    # Higher-order Fourier harmonics
    for k in (2, 3):
        f[f"hour_sin_{k}"] = np.sin(2 * np.pi * k * f["hour"] / 24.0)
        f[f"hour_cos_{k}"] = np.cos(2 * np.pi * k * f["hour"] / 24.0)
        f[f"doy_sin_{k}"] = np.sin(2 * np.pi * k * f["dayofyear"] / 365.25)
        f[f"doy_cos_{k}"] = np.cos(2 * np.pi * k * f["dayofyear"] / 365.25)

    return f


BASE_SEASONAL_COLS = [
    "Population", "Energy_Share_%",
    "hour", "dayofweek", "day", "month", "quarter", "dayofyear",
    "is_weekend", "load_regime", "is_evening_peak", "is_off_peak",
    "hour_sin", "hour_cos", "dow_sin", "dow_cos", "month_sin", "month_cos",
    "doy_sin", "doy_cos",
    "hour_sin_2", "hour_cos_2", "doy_sin_2", "doy_cos_2",
    "hour_sin_3", "hour_cos_3", "doy_sin_3", "doy_cos_3",
]
CAT_FEATURE_COLS = ["Governorate"] + BASE_SEASONAL_COLS


def _load_gov_metadata() -> pd.DataFrame:
    gov_dim = pd.read_csv(WORKSPACE_DIR / "EEHC_Dim_Governorate.csv")
    gov_dim = gov_dim.rename(columns={"EnergySharePct": "Energy_Share_%"})
    return gov_dim[["GovernorateKey", "Governorate", "Population", "Energy_Share_%"]]


def train_and_save_artifacts(force: bool = False) -> dict[str, Any]:
    """
    Train the winning XGBoost Global Panel model on the historical panel
    (EEHC_Fact_Energy.csv) and persist both the model artifact and rich
    metadata (validation curves, feature importance, monthly trajectories, q95).
    """
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    if MODEL_PATH.exists() and META_PATH.exists() and not force:
        return json.loads(META_PATH.read_text(encoding="utf-8"))

    import xgboost as xgb

    print("[ML] Loading historical panel from EEHC_Fact_Energy.csv ...")
    gov_dim = _load_gov_metadata()
    fact = pd.read_csv(
        WORKSPACE_DIR / "EEHC_Fact_Energy.csv",
        usecols=["Date", "TimeKey", "GovernorateKey", "ElectricityConsumptionKWh"],
    )
    fact["Hour"] = (fact["TimeKey"] // 100).astype(np.int8)
    panel = (
        fact.groupby(["Date", "Hour", "GovernorateKey"], as_index=False)["ElectricityConsumptionKWh"]
        .sum()
    )
    panel["Date"] = pd.to_datetime(panel["Date"]) + pd.to_timedelta(panel["Hour"], unit="h")
    panel = panel.merge(gov_dim, on="GovernorateKey", how="left")
    panel = panel.rename(columns={"ElectricityConsumptionKWh": "Electricity_Consumption_kWh"})
    panel = panel.sort_values(["Date", "Governorate"]).reset_index(drop=True)
    print(f"[ML] Panel assembled: {len(panel):,} rows ({panel['Date'].min()} -> {panel['Date'].max()})")

    X_all = build_panel_features(panel)
    y_all = panel["Electricity_Consumption_kWh"].astype(np.float64)

    # 1. Temporal Train/Validation split (FY 22/23-23/24 -> FY 24/25) for conformal q95 + validation curves
    train_mask = panel["Date"] < SPLIT_DATE
    val_mask = panel["Date"] >= SPLIT_DATE

    print("[ML] Fitting validation XGBoost Global Panel model (FY 22/23–23/24 -> FY 24/25) ...")
    val_model = PanelDetrendedForecaster(
        base_estimator=xgb.XGBRegressor(**WINNING_XGB_PARAMS),
        feature_cols=CAT_FEATURE_COLS,
    )
    val_model.fit(X_all.loc[train_mask].reset_index(drop=True), y_all.loc[train_mask].reset_index(drop=True))
    val_preds = val_model.predict(X_all.loc[val_mask].reset_index(drop=True))

    val_df = panel.loc[val_mask, ["Date", "Governorate", "Electricity_Consumption_kWh"]].copy()
    val_df["Predicted_kWh"] = val_preds
    val_df["abs_log_resid"] = np.abs(
        np.log(val_df["Electricity_Consumption_kWh"]) - np.log(val_df["Predicted_kWh"])
    )
    gov_q95 = {
        k: float(v)
        for k, v in val_df.groupby("Governorate")["abs_log_resid"].quantile(0.95).to_dict().items()
    }

    # Validation metrics summary
    y_v = val_df["Electricity_Consumption_kWh"].to_numpy()
    p_v = val_df["Predicted_kWh"].to_numpy()
    val_mae = float(np.mean(np.abs(y_v - p_v)))
    val_rmse = float(np.sqrt(np.mean((y_v - p_v) ** 2)))
    val_mape = float(np.mean(np.abs((y_v - p_v) / y_v)) * 100.0)
    val_r2 = float(1.0 - np.sum((y_v - p_v) ** 2) / np.sum((y_v - np.mean(y_v)) ** 2))
    print(f"[ML] Validation FY 24/25 -> MAE={val_mae:,.0f} | RMSE={val_rmse:,.0f} | MAPE={val_mape:.3f}% | R2={val_r2:.5f}")

    # Daily national validation series (Actual vs Predicted)
    val_df["Day"] = val_df["Date"].dt.strftime("%Y-%m-%d")
    nat_val_daily = (
        val_df.groupby("Day", as_index=False)[["Electricity_Consumption_kWh", "Predicted_kWh"]]
        .sum()
    )
    nat_val_daily["Actual_GWh"] = (nat_val_daily["Electricity_Consumption_kWh"] / 1e6).round(3)
    nat_val_daily["Predicted_GWh"] = (nat_val_daily["Predicted_kWh"] / 1e6).round(3)
    validation_daily = nat_val_daily[["Day", "Actual_GWh", "Predicted_GWh"]].to_dict(orient="records")

    # 2-week zoomed hourly validation for top governorates (Jul 1 - Jul 14, 2024)
    z_start, z_end = pd.Timestamp("2024-07-01 00:00:00"), pd.Timestamp("2024-07-14 23:00:00")
    zoom_df = val_df[
        val_df["Governorate"].isin(["Cairo", "Giza", "Beheira", "Alexandria"])
        & val_df["Date"].between(z_start, z_end)
    ].copy()
    zoom_df["Timestamp"] = zoom_df["Date"].dt.strftime("%Y-%m-%d %H:%M")
    zoom_df["Actual_MW"] = (zoom_df["Electricity_Consumption_kWh"] / 1e3).round(2)
    zoom_df["Predicted_MW"] = (zoom_df["Predicted_kWh"] / 1e3).round(2)
    validation_zoom = zoom_df[["Timestamp", "Governorate", "Actual_MW", "Predicted_MW"]].to_dict(orient="records")

    # 2. Refit Final Production Model on ALL 3 Historical Fiscal Years (710,208 rows)
    print("[ML] Refitting final XGBoost Global Panel model on all 710,208 rows ...")
    final_model = PanelDetrendedForecaster(
        base_estimator=xgb.XGBRegressor(**WINNING_XGB_PARAMS),
        feature_cols=CAT_FEATURE_COLS,
    )
    final_model.fit(X_all, y_all)

    # Feature importances (%)
    raw_imp = final_model.estimator_.feature_importances_
    imp_pct = (raw_imp / raw_imp.sum()) * 100.0
    feature_importance = sorted(
        [{"feature": col, "importance_pct": round(float(val), 3)} for col, val in zip(CAT_FEATURE_COLS, imp_pct)],
        key=lambda d: d["importance_pct"],
        reverse=True,
    )

    # Annualized log-linear growth rates per governorate (8760 hours/yr)
    gov_growth_rates = {
        gov: round(float((np.exp(final_model.beta_[GOV_TO_CODE[gov]] * 8760.0) - 1.0) * 100.0), 2)
        for gov in GOVERNORATES
    }

    # Monthly historical + 2025-2028 forecast trajectories per governorate for instant UI charts
    print("[ML] Building monthly historical & 2025–2028 forecast summary ...")
    panel["Month"] = panel["Date"].dt.strftime("%Y-%m")
    hist_monthly = (
        panel.groupby(["Month", "Governorate"], as_index=False)["Electricity_Consumption_kWh"]
        .sum()
    )
    hist_monthly["GWh"] = (hist_monthly["Electricity_Consumption_kWh"] / 1e6).round(3)
    hist_monthly["Data_Type"] = "Historical"

    pred_csv = WORKSPACE_DIR / "eehc_hourly_predictions_by_gov_2025_2028.csv"
    if pred_csv.exists():
        fut_chunks = []
        for chunk in pd.read_csv(
            pred_csv,
            usecols=[
                "Date_Only", "Governorate",
                "Predicted_Electricity_Consumption_kWh", "Lower_95_PI_kWh", "Upper_95_PI_kWh",
            ],
            chunksize=200_000,
        ):
            chunk["Month"] = chunk["Date_Only"].str.slice(0, 7)
            agg = chunk.groupby(["Month", "Governorate"], as_index=False)[
                ["Predicted_Electricity_Consumption_kWh", "Lower_95_PI_kWh", "Upper_95_PI_kWh"]
            ].sum()
            fut_chunks.append(agg)
        fut_monthly = (
            pd.concat(fut_chunks, ignore_index=True)
            .groupby(["Month", "Governorate"], as_index=False)
            .sum()
        )
        fut_monthly["GWh"] = (fut_monthly["Predicted_Electricity_Consumption_kWh"] / 1e6).round(3)
        fut_monthly["Lower_GWh"] = (fut_monthly["Lower_95_PI_kWh"] / 1e6).round(3)
        fut_monthly["Upper_GWh"] = (fut_monthly["Upper_95_PI_kWh"] / 1e6).round(3)
        fut_monthly["Data_Type"] = "Forecast"
    else:
        fut_monthly = pd.DataFrame(columns=["Month", "Governorate", "GWh", "Lower_GWh", "Upper_GWh", "Data_Type"])

    hist_monthly["Lower_GWh"] = hist_monthly["GWh"]
    hist_monthly["Upper_GWh"] = hist_monthly["GWh"]
    combined_monthly = pd.concat(
        [
            hist_monthly[["Month", "Governorate", "GWh", "Lower_GWh", "Upper_GWh", "Data_Type"]],
            fut_monthly[["Month", "Governorate", "GWh", "Lower_GWh", "Upper_GWh", "Data_Type"]],
        ],
        ignore_index=True,
    )
    monthly_trajectory = combined_monthly.to_dict(orient="records")

    gov_static = gov_dim.set_index("Governorate")[["Population", "Energy_Share_%"]].to_dict(orient="index")

    artifact = {
        "estimator": final_model.estimator_,
        "alpha": final_model.alpha_,
        "beta": final_model.beta_,
        "smearing": final_model.smearing_,
        "cols": list(final_model.cols_),
    }
    joblib.dump(artifact, MODEL_PATH, compress=3)
    metadata = {
        "model_name": "XGBoost Global Panel (PanelDetrendedForecaster)",
        "architecture": {
            "stage_1": "Vectorized Per-Governorate OLS Log-Linear Trend: log(y_{g,t}) = alpha_g + beta_g * t",
            "stage_2": "Global XGBoost Regressor (tree_method='hist', enable_categorical=True) on 29 features",
            "stage_3": "Per-Governorate Duan Smearing + Split-Conformal 95% Prediction Intervals",
            "validation": "Strict Temporal Split (Train: FY 22/23–23/24 [473,688 rows] | Val: FY 24/25 [236,520 rows]) + 5-Fold PanelTimeSeriesSplit",
            "full_training_rows": int(len(panel)),
            "governorates_count": len(GOVERNORATES),
            "feature_count": len(CAT_FEATURE_COLS),
            "features": CAT_FEATURE_COLS,
            "hyperparameters": {k: v for k, v in WINNING_XGB_PARAMS.items() if k not in ("n_jobs", "verbosity")},
        },
        "validation_metrics": {
            "mae_kwh": round(val_mae, 1),
            "rmse_kwh": round(val_rmse, 1),
            "mape_pct": round(val_mape, 3),
            "r2": round(val_r2, 5),
            "validation_period": "FY 2024/25 (Jul 2024 – Jun 2025)",
        },
        "gov_q95": gov_q95,
        "gov_growth_rates_pct": gov_growth_rates,
        "gov_static": gov_static,
        "feature_importance": feature_importance,
        "validation_daily": validation_daily,
        "validation_zoom": validation_zoom,
        "monthly_trajectory": monthly_trajectory,
    }
    META_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"[ML] Saved model -> {MODEL_PATH} ({MODEL_PATH.stat().st_size / 1e6:.2f} MB)")
    print(f"[ML] Saved metadata -> {META_PATH} ({META_PATH.stat().st_size / 1e6:.2f} MB)")
    return metadata


class ForecastEngine:
    """Thread-safe runtime wrapper for serving live XGBoost Global Panel predictions."""

    def __init__(self):
        if not MODEL_PATH.exists() or not META_PATH.exists():
            train_and_save_artifacts(force=False)
        loaded = joblib.load(MODEL_PATH)
        if isinstance(loaded, dict):
            m = PanelDetrendedForecaster(feature_cols=loaded["cols"])
            m.estimator_ = loaded["estimator"]
            m.alpha_ = loaded["alpha"]
            m.beta_ = loaded["beta"]
            m.smearing_ = loaded["smearing"]
            m.cols_ = loaded["cols"]
            self.model = m
        else:
            self.model = loaded
        self.meta: dict[str, Any] = json.loads(META_PATH.read_text(encoding="utf-8"))
        self.gov_q95: dict[str, float] = self.meta["gov_q95"]
        self.gov_static: dict[str, dict[str, float]] = self.meta["gov_static"]

    def predict(
        self,
        governorate: str = "All Egypt",
        start_date: str = "2026-07-01",
        horizon_hours: int = 168,
        growth_shock_pct: float = 0.0,
        heatwave_uplift_pct: float = 0.0,
    ) -> dict[str, Any]:
        """Run live hourly XGBoost Global Panel prediction with optional scenario shocks."""
        horizon_hours = int(np.clip(horizon_hours, 24, 720))
        start_ts = pd.Timestamp(start_date)
        future_hours = pd.date_range(start_ts, periods=horizon_hours, freq="h")

        target_govs = GOVERNORATES if governorate == "All Egypt" else [governorate]
        if any(g not in GOV_TO_CODE for g in target_govs):
            raise ValueError(f"Unknown governorate: {governorate}")

        grid = pd.MultiIndex.from_product(
            [future_hours, target_govs], names=["Date", "Governorate"]
        ).to_frame(index=False)
        grid["Population"] = grid["Governorate"].map(lambda g: self.gov_static[g]["Population"])
        grid["Energy_Share_%"] = grid["Governorate"].map(lambda g: self.gov_static[g]["Energy_Share_%"])

        X_fut = build_panel_features(grid)
        base_pred_kwh = self.model.predict(X_fut)

        # Apply optional user-controlled What-If scenario multipliers
        hours_arr = X_fut["hour"].to_numpy()
        # Growth shock shifts baseline uniformly; heatwave surge concentrates on daytime/evening cooling hours (12:00-22:00)
        growth_mult = 1.0 + (growth_shock_pct / 100.0)
        heat_weight = np.where((hours_arr >= 12) & (hours_arr <= 22), 1.0, 0.35)
        heat_mult = 1.0 + (heatwave_uplift_pct / 100.0) * heat_weight
        scenario_pred_kwh = base_pred_kwh * growth_mult * heat_mult

        q95_vec = grid["Governorate"].map(self.gov_q95).to_numpy(dtype=np.float64)
        lower_kwh = scenario_pred_kwh * np.exp(-q95_vec)
        upper_kwh = scenario_pred_kwh * np.exp(+q95_vec)

        grid["Baseline_kWh"] = base_pred_kwh
        grid["Predicted_kWh"] = scenario_pred_kwh
        grid["Lower_95_kWh"] = lower_kwh
        grid["Upper_95_kWh"] = upper_kwh
        grid["Hour"] = hours_arr

        # Aggregate across governorates if All Egypt
        agg = (
            grid.groupby("Date", as_index=False)[
                ["Baseline_kWh", "Predicted_kWh", "Lower_95_kWh", "Upper_95_kWh"]
            ]
            .sum()
        )
        agg["Hour"] = agg["Date"].dt.hour
        agg["Regime"] = np.select(
            [agg["Hour"] <= 6, agg["Hour"] <= 17],
            ["Off-Peak (00–06)", "Daytime (07–17)"],
            default="Evening Peak (18–23)",
        )

        # Convert kWh/h -> MW (since 1 MWh/h = 1 MW = 1,000 kWh/h)
        agg["Baseline_MW"] = (agg["Baseline_kWh"] / 1e3).round(2)
        agg["Predicted_MW"] = (agg["Predicted_kWh"] / 1e3).round(2)
        agg["Lower_95_MW"] = (agg["Lower_95_kWh"] / 1e3).round(2)
        agg["Upper_95_MW"] = (agg["Upper_95_kWh"] / 1e3).round(2)
        agg["Timestamp"] = agg["Date"].dt.strftime("%Y-%m-%d %H:%M")

        total_gwh = float(agg["Predicted_kWh"].sum() / 1e6)
        baseline_gwh = float(agg["Baseline_kWh"].sum() / 1e6)
        peak_idx = int(agg["Predicted_MW"].idxmax())
        peak_row = agg.loc[peak_idx]
        avg_mw = float(agg["Predicted_MW"].mean())
        min_mw = float(agg["Predicted_MW"].min())
        evening_share_pct = float(
            agg.loc[agg["Hour"].between(18, 22), "Predicted_kWh"].sum()
            / max(agg["Predicted_kWh"].sum(), 1.0)
            * 100.0
        )

        # National effective available capacity assumption from project documentation (~29,350 MW)
        effective_capacity_mw = 29350.0 if governorate == "All Egypt" else None
        reserve_margin_pct = (
            round(((effective_capacity_mw - float(peak_row["Predicted_MW"])) / effective_capacity_mw) * 100.0, 2)
            if effective_capacity_mw
            else None
        )

        regime_summary = (
            agg.groupby("Regime", as_index=False)
            .agg(Total_GWh=("Predicted_kWh", lambda s: round(float(s.sum() / 1e6), 3)),
                 Avg_MW=("Predicted_MW", lambda s: round(float(s.mean()), 2)),
                 Peak_MW=("Predicted_MW", lambda s: round(float(s.max()), 2)))
            .to_dict(orient="records")
        )

        # Per-governorate breakdown when All Egypt is selected
        gov_breakdown = []
        if governorate == "All Egypt":
            gb = (
                grid.groupby("Governorate", as_index=False)
                .agg(
                    Total_GWh=("Predicted_kWh", lambda s: round(float(s.sum() / 1e6), 3)),
                    Peak_MW=("Predicted_kWh", lambda s: round(float(s.max() / 1e3), 2)),
                    Avg_MW=("Predicted_kWh", lambda s: round(float(s.mean() / 1e3), 2)),
                )
                .sort_values("Total_GWh", ascending=False)
            )
            gov_breakdown = gb.to_dict(orient="records")

        return {
            "request": {
                "governorate": governorate,
                "start_date": start_date,
                "horizon_hours": horizon_hours,
                "growth_shock_pct": growth_shock_pct,
                "heatwave_uplift_pct": heatwave_uplift_pct,
            },
            "summary": {
                "total_gwh": round(total_gwh, 3),
                "baseline_gwh": round(baseline_gwh, 3),
                "scenario_delta_pct": round(((total_gwh / max(baseline_gwh, 1e-6)) - 1.0) * 100.0, 2),
                "peak_mw": round(float(peak_row["Predicted_MW"]), 2),
                "peak_timestamp": str(peak_row["Timestamp"]),
                "avg_mw": round(avg_mw, 2),
                "min_mw": round(min_mw, 2),
                "load_factor_pct": round((avg_mw / max(float(peak_row["Predicted_MW"]), 1e-6)) * 100.0, 1),
                "evening_peak_share_pct": round(evening_share_pct, 1),
                "effective_capacity_mw": effective_capacity_mw,
                "reserve_margin_pct": reserve_margin_pct,
            },
            "regime_summary": regime_summary,
            "governorate_breakdown": gov_breakdown,
            "series": agg[
                ["Timestamp", "Hour", "Regime", "Baseline_MW", "Predicted_MW", "Lower_95_MW", "Upper_95_MW"]
            ].to_dict(orient="records"),
        }


if __name__ == "__main__":
    train_and_save_artifacts(force=True)
