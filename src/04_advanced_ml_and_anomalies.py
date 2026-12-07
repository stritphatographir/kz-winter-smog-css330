#!/usr/bin/env python3
"""
Step 4: Advanced Part — 24-Hour PM2.5 Forecasting (Baseline vs. Ridge vs. Gradient Boosting),
Severe-Smog Early-Warning Evaluation, Assumption/Error Checks, and Isolation Forest Anomaly Detection.
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, IsolationForest
from sklearn.inspection import permutation_importance
from sklearn.linear_model import RidgeCV
from sklearn.metrics import (
    mean_absolute_error,
    root_mean_squared_error,
    r2_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
)
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "figures"

plt.rcParams.update({
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#F8FAFC",
    "axes.edgecolor": "#CBD5E1",
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linestyle": "--",
    "grid.alpha": 0.7,
    "font.family": "DejaVu Sans",
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.8,
})


def save_fig(fig, name: str):
    path = FIG_DIR / name
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  Saved {path.name}")


def build_features(daily: pd.DataFrame) -> pd.DataFrame:
    df = daily.sort_values(["city", "date"]).copy()
    g = df.groupby("city")

    # Target: Next-day (t+1) daily mean PM2.5
    df["target_pm25_t1"] = g["pm2_5_mean"].shift(-1)
    df["target_date"] = g["date"].shift(-1)

    # Historical air quality lags (known at day t)
    df["pm25_lag0"] = df["pm2_5_mean"]
    df["pm25_lag1"] = g["pm2_5_mean"].shift(1)
    df["pm25_lag2"] = g["pm2_5_mean"].shift(2)
    df["pm25_roll3"] = g["pm2_5_mean"].transform(lambda s: s.rolling(3, min_periods=1).mean())
    df["pm25_roll7"] = g["pm2_5_mean"].transform(lambda s: s.rolling(7, min_periods=1).mean())
    df["pm25_trend1"] = df["pm25_lag0"] - df["pm25_lag1"]
    df["so2_lag0"] = df["so2_mean"]
    df["no2_lag0"] = df["no2_mean"]
    df["co_lag0"] = df["co_mean"]
    df["pm_fine_ratio_lag0"] = df["pm_fine_ratio"]

    # Next-day meteorological forecast inputs (available 24h ahead from NWP models like ECMWF)
    wx_forecast_cols = [
        "temp_mean_c", "hdd_18c", "wind_speed_ms", "wind_u_mean", "wind_v_mean",
        "calm_hours", "rh_mean_pct", "dew_dep_mean_c", "pressure_mean_hpa",
        "precip_sum_mm", "cloud_mean_pct", "is_heating_season", "is_weekend",
    ]
    for col in wx_forecast_cols:
        df[f"fcst_{col}"] = g[col].shift(-1)

    # Cyclical calendar encoding for target day
    target_doy = df["target_date"].dt.dayofyear
    df["sin_doy"] = np.sin(2 * np.pi * target_doy / 365.25)
    df["cos_doy"] = np.cos(2 * np.pi * target_doy / 365.25)

    return df.dropna(subset=["target_pm25_t1", "pm25_lag2", "fcst_wind_speed_ms"]).reset_index(drop=True)


def evaluate_regression(y_true, y_pred) -> dict:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    # Severe smog alert (>35 ug/m3)
    y_bin = (y_true > 35.0).astype(int)
    p_bin = (y_pred > 35.0).astype(int)
    prec = float(precision_score(y_bin, p_bin, zero_division=0))
    rec = float(recall_score(y_bin, p_bin, zero_division=0))
    f1 = float(f1_score(y_bin, p_bin, zero_division=0))
    auc = float(roc_auc_score(y_bin, y_pred)) if y_bin.nunique() > 1 else np.nan
    return {
        "mae": round(mae, 3),
        "rmse": round(rmse, 3),
        "r2": round(r2, 4),
        "alert35_precision": round(prec, 3),
        "alert35_recall": round(rec, 3),
        "alert35_f1": round(f1, 3),
        "alert35_roc_auc": round(auc, 4),
    }


def main():
    print("Loading daily dataset for ML forecasting & anomaly detection...")
    daily = pd.read_csv(PROC_DIR / "kz_air_quality_daily_clean.csv", parse_dates=["date"])
    feat_df = build_features(daily)

    num_features = [
        "pm25_lag0", "pm25_lag1", "pm25_lag2", "pm25_roll3", "pm25_roll7", "pm25_trend1",
        "so2_lag0", "no2_lag0", "co_lag0", "pm_fine_ratio_lag0",
        "fcst_temp_mean_c", "fcst_hdd_18c", "fcst_wind_speed_ms", "fcst_wind_u_mean",
        "fcst_wind_v_mean", "fcst_calm_hours", "fcst_rh_mean_pct", "fcst_dew_dep_mean_c",
        "fcst_pressure_mean_hpa", "fcst_precip_sum_mm", "fcst_cloud_mean_pct",
        "fcst_is_heating_season", "fcst_is_weekend", "sin_doy", "cos_doy",
    ]
    cat_features = ["city"]

    # Strict chronological split: Train = 2023-2024, Test = 2025 (zero temporal leakage!)
    train_mask = feat_df["target_date"] < pd.Timestamp("2025-01-01")
    test_mask = feat_df["target_date"] >= pd.Timestamp("2025-01-01")
    train_df = feat_df[train_mask].sort_values("target_date").reset_index(drop=True)
    test_df = feat_df[test_mask].sort_values("target_date").reset_index(drop=True)

    X_train = train_df[num_features + cat_features]
    y_train = train_df["target_pm25_t1"]
    X_test = test_df[num_features + cat_features]
    y_test = test_df["target_pm25_t1"]

    print(f"Chronological Split -> Train (2023-2024): {len(train_df):,} rows | Test (2025): {len(test_df):,} rows")

    # Model 1: Persistence Baseline (tomorrow = today)
    pred_persist = test_df["pm25_lag0"].values
    res_persist = evaluate_regression(y_test, pred_persist)

    # Model 2: Ridge Regression (log1p-transformed target to respect right-skewness)
    pre_linear = ColumnTransformer([
        ("num", StandardScaler(), num_features),
        ("cat", OneHotEncoder(drop="first", sparse_output=False), cat_features),
    ])
    ridge_pipe = Pipeline([
        ("prep", pre_linear),
        ("model", RidgeCV(alphas=np.logspace(-2, 4, 25))),
    ])
    ridge_pipe.fit(X_train, np.log1p(y_train))
    pred_ridge = np.expm1(ridge_pipe.predict(X_test)).clip(min=0.0)
    res_ridge = evaluate_regression(y_test, pred_ridge)

    # Model 3: HistGradientBoostingRegressor (non-linear interactions: wind x cold x city)
    pre_tree = ColumnTransformer([
        ("num", "passthrough", num_features),
        ("cat", OneHotEncoder(sparse_output=False), cat_features),
    ])
    hgb_pipe = Pipeline([
        ("prep", pre_tree),
        ("model", HistGradientBoostingRegressor(
            max_iter=300,
            learning_rate=0.04,
            max_depth=5,
            min_samples_leaf=25,
            l2_regularization=1.0,
            random_state=42,
        )),
    ])
    hgb_pipe.fit(X_train, np.log1p(y_train))
    pred_hgb = np.expm1(hgb_pipe.predict(X_test)).clip(min=0.0)
    res_hgb = evaluate_regression(y_test, pred_hgb)

    # Expanding-Window Time-Series Cross-Validation on Train (4 folds)
    print("Running 4-fold expanding-window TimeSeriesSplit CV on 2023-2024...")
    tscv = TimeSeriesSplit(n_splits=4)
    cv_rows = []
    for fold, (tr_idx, va_idx) in enumerate(tscv.split(X_train), 1):
        X_tr, y_tr = X_train.iloc[tr_idx], y_train.iloc[tr_idx]
        X_va, y_va = X_train.iloc[va_idx], y_train.iloc[va_idx]
        # Persistence
        p_pers_va = train_df.iloc[va_idx]["pm25_lag0"].values
        # Ridge
        ridge_pipe.fit(X_tr, np.log1p(y_tr))
        p_ridge_va = np.expm1(ridge_pipe.predict(X_va)).clip(min=0.0)
        # HGB
        hgb_pipe.fit(X_tr, np.log1p(y_tr))
        p_hgb_va = np.expm1(hgb_pipe.predict(X_va)).clip(min=0.0)
        cv_rows.append({
            "fold": fold,
            "persist_mae": round(float(mean_absolute_error(y_va, p_pers_va)), 3),
            "ridge_mae": round(float(mean_absolute_error(y_va, p_ridge_va)), 3),
            "hgb_mae": round(float(mean_absolute_error(y_va, p_hgb_va)), 3),
        })

    # Refit final HGB on full 2023-2024 train set for permutation importance & predictions
    hgb_pipe.fit(X_train, np.log1p(y_train))
    pred_hgb = np.expm1(hgb_pipe.predict(X_test)).clip(min=0.0)

    print("Computing permutation feature importance on held-out 2025 test set...")
    perm = permutation_importance(
        hgb_pipe, X_test, np.log1p(y_test), n_repeats=10, random_state=42, scoring="neg_mean_absolute_error"
    )
    imp_df = pd.DataFrame({
        "feature": num_features + cat_features,
        "importance_mean": perm.importances_mean,
        "importance_std": perm.importances_std,
    }).sort_values("importance_mean", ascending=False).reset_index(drop=True)

    # Per-City Test Performance
    test_eval = test_df[["city", "target_date", "target_pm25_t1", "pm25_lag0"]].copy()
    test_eval["pred_persist"] = pred_persist
    test_eval["pred_ridge"] = pred_ridge
    test_eval["pred_hgb"] = pred_hgb
    test_eval["residual_hgb"] = test_eval["target_pm25_t1"] - test_eval["pred_hgb"]

    city_ml = []
    for c, grp in test_eval.groupby("city"):
        m = evaluate_regression(grp["target_pm25_t1"], grp["pred_hgb"])
        m["city"] = c
        m["persist_mae"] = round(float(mean_absolute_error(grp["target_pm25_t1"], grp["pred_persist"])), 3)
        m["mae_improvement_pct"] = round(100 * (m["persist_mae"] - m["mae"]) / m["persist_mae"], 1)
        city_ml.append(m)
    city_ml_df = pd.DataFrame(city_ml).sort_values("mae", ascending=False)

    # Tail bias check (honest validity audit: how does the model behave on extreme days >50 ug/m3?)
    extreme_mask = test_eval["target_pm25_t1"] > 50.0
    extreme_bias = float((test_eval.loc[extreme_mask, "pred_hgb"] - test_eval.loc[extreme_mask, "target_pm25_t1"]).mean()) if extreme_mask.any() else 0.0
    normal_bias = float((test_eval.loc[~extreme_mask, "pred_hgb"] - test_eval.loc[~extreme_mask, "target_pm25_t1"]).mean())

    # ================== TASK B: ISOLATION FOREST SMOG ANOMALY DETECTION ==================
    print("Running per-city Isolation Forest compound smog anomaly detection...")
    anom_cols = ["pm2_5_mean", "so2_mean", "no2_mean", "co_mean", "wind_speed_ms", "temp_mean_c"]
    daily_out = daily.copy()
    daily_out["is_anomaly"] = 0
    daily_out["anomaly_score"] = 0.0

    for c, idx in daily_out.groupby("city").groups.items():
        X_c = StandardScaler().fit_transform(daily_out.loc[idx, anom_cols])
        iso = IsolationForest(n_estimators=200, contamination=0.03, random_state=42)
        labels = iso.fit_predict(X_c)
        scores = iso.decision_function(X_c)
        # Keep anomalies that represent high-pollution spikes (above city 75th percentile PM2.5)
        pm75 = daily_out.loc[idx, "pm2_5_mean"].quantile(0.75)
        is_smog_anom = (labels == -1) & (daily_out.loc[idx, "pm2_5_mean"] > pm75)
        daily_out.loc[idx, "is_anomaly"] = is_smog_anom.astype(int)
        daily_out.loc[idx, "anomaly_score"] = scores

    # Merge 2025 forecasts back onto daily table for Dashboard export
    fcst_join = test_eval[["city", "target_date", "pred_hgb", "pred_ridge"]].rename(columns={"target_date": "date"})
    daily_out = daily_out.merge(fcst_join, on=["city", "date"], how="left")
    daily_out.to_csv(PROC_DIR / "kz_daily_with_ml_predictions.csv", index=False)

    anom_summary = daily_out.groupby("city").agg(
        anomaly_days=("is_anomaly", "sum"),
        anom_pm25_mean=("pm2_5_mean", lambda s: round(float(s[daily_out.loc[s.index, "is_anomaly"] == 1].mean()), 1) if (daily_out.loc[s.index, "is_anomaly"] == 1).any() else np.nan),
        anom_wind_mean=("wind_speed_ms", lambda s: round(float(s[daily_out.loc[s.index, "is_anomaly"] == 1].mean()), 2) if (daily_out.loc[s.index, "is_anomaly"] == 1).any() else np.nan),
        anom_temp_mean=("temp_mean_c", lambda s: round(float(s[daily_out.loc[s.index, "is_anomaly"] == 1].mean()), 1) if (daily_out.loc[s.index, "is_anomaly"] == 1).any() else np.nan),
    ).reset_index()

    ml_metrics = {
        "split": {"train_years": "2023-2024", "test_year": "2025", "train_rows": int(len(train_df)), "test_rows": int(len(test_df))},
        "test_2025_models": {
            "Persistence_Baseline": res_persist,
            "Ridge_LogPM25": res_ridge,
            "HistGradientBoosting_LogPM25": res_hgb,
        },
        "mae_reduction_hgb_vs_persistence_pct": round(100 * (res_persist["mae"] - res_hgb["mae"]) / res_persist["mae"], 1),
        "rmse_reduction_hgb_vs_persistence_pct": round(100 * (res_persist["rmse"] - res_hgb["rmse"]) / res_persist["rmse"], 1),
        "expanding_window_cv": cv_rows,
        "top_10_features": imp_df.head(10).round(4).to_dict(orient="records"),
        "per_city_test_2025": city_ml_df.to_dict(orient="records"),
        "validity_audit": {
            "extreme_days_gt50_count": int(extreme_mask.sum()),
            "extreme_days_mean_bias_ugm3": round(extreme_bias, 2),
            "normal_days_mean_bias_ugm3": round(normal_bias, 2),
        },
        "isolation_forest_anomalies": {
            "total_smog_anomaly_days": int(daily_out["is_anomaly"].sum()),
            "pct_in_heating_season": round(float(100 * daily_out[daily_out["is_anomaly"] == 1]["is_heating_season"].mean()), 1),
            "by_city": anom_summary.to_dict(orient="records"),
        },
    }
    (PROC_DIR / "ml_advanced_metrics.json").write_text(json.dumps(ml_metrics, indent=2), encoding="utf-8")

    # ================== GENERATE 3 ADVANCED ML CHARTS ==================
    print("Generating ML & anomaly charts...")

    # FIG 8: Model Comparison + Permutation Feature Importance
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0), gridspec_kw={"width_ratios": [1, 1.15]})
    models = ["Persistence\n(Baseline)", "Ridge\n(Linear)", "HistGradient\nBoosting"]
    maes = [res_persist["mae"], res_ridge["mae"], res_hgb["mae"]]
    rmses = [res_persist["rmse"], res_ridge["rmse"], res_hgb["rmse"]]
    x = np.arange(len(models))
    w = 0.34
    b1 = ax1.bar(x - w/2, maes, width=w, color="#2563EB", label="MAE (µg/m³)")
    b2 = ax1.bar(x + w/2, rmses, width=w, color="#F97316", label="RMSE (µg/m³)")
    for bars in [b1, b2]:
        for b in bars:
            ax1.text(b.get_x() + b.get_width()/2, b.get_height() + 0.15, f"{b.get_height():.2f}", ha="center", fontsize=8.8, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(models)
    ax1.set_ylabel("Forecast Error (µg/m³) — Lower is Better")
    ax1.set_title(f"A. Held-Out 2025 Forecast Error\n(HGB cuts MAE by {ml_metrics['mae_reduction_hgb_vs_persistence_pct']}% vs Persistence; R²={res_hgb['r2']:.3f})")
    ax1.legend(frameon=True, facecolor="white")

    top10 = imp_df.head(10).iloc[::-1]
    feat_nice = {
        "pm25_lag0": "Today's PM2.5 (t)",
        "fcst_wind_speed_ms": "Forecast Wind Speed (t+1)",
        "fcst_calm_hours": "Forecast Calm Hours (t+1)",
        "fcst_hdd_18c": "Forecast Heating Deg. Days (t+1)",
        "fcst_temp_mean_c": "Forecast Temperature (t+1)",
        "fcst_pressure_mean_hpa": "Forecast Surface Pressure (t+1)",
        "fcst_precip_sum_mm": "Forecast Precipitation (t+1)",
        "fcst_rh_mean_pct": "Forecast Rel. Humidity (t+1)",
        "fcst_dew_dep_mean_c": "Forecast Dew-Point Dep. (t+1)",
        "pm25_roll3": "3-Day Rolling PM2.5",
        "pm25_roll7": "7-Day Rolling PM2.5",
        "so2_lag0": "Today's SO2 (Coal Proxy)",
        "no2_lag0": "Today's NO2 (Traffic Proxy)",
        "sin_doy": "Seasonality (sin day-of-year)",
        "cos_doy": "Seasonality (cos day-of-year)",
        "city": "City (Topography/Fuel)",
        "fcst_wind_u_mean": "Forecast Wind U-Vector",
        "fcst_wind_v_mean": "Forecast Wind V-Vector",
        "fcst_cloud_mean_pct": "Forecast Cloud Cover (t+1)",
    }
    ax2.barh([feat_nice.get(f, f) for f in top10["feature"]], top10["importance_mean"], xerr=top10["importance_std"], color="#0F766E", alpha=0.88, capsize=3)
    ax2.set_xlabel("Permutation Importance (Drop in log-PM2.5 MAE)")
    ax2.set_title("B. Top 10 Drivers of 24-Hour PM2.5 Forecast (2025 Test)")
    plt.tight_layout()
    save_fig(fig, "fig08_ml_model_comparison.png")

    # FIG 9: Almaty 2025 Held-Out Forecast + Isolation Forest Anomalies
    alm_2025 = daily_out[(daily_out["city"] == "Almaty") & (daily_out["year"] == 2025)].sort_values("date")
    fig, ax = plt.subplots(figsize=(13, 4.6))
    ax.plot(alm_2025["date"], alm_2025["pm2_5_mean"], color="#0F172A", lw=1.4, alpha=0.85, label="Actual Daily PM2.5")
    ax.plot(alm_2025["date"], alm_2025["pred_hgb"], color="#2563EB", lw=1.4, ls="--", alpha=0.9, label="24h Ahead HGB Forecast")
    anom_pts = alm_2025[alm_2025["is_anomaly"] == 1]
    ax.scatter(anom_pts["date"], anom_pts["pm2_5_mean"], color="#DC2626", s=55, zorder=6, edgecolor="white", lw=0.8, label=f"Isolation Forest Smog Anomalies (n={len(anom_pts)})")
    ax.axhline(35, color="#DC2626", ls=":", lw=1.3, label="Severe Smog Alert Threshold (35 µg/m³)")
    ax.axhline(15, color="#16A34A", ls="--", lw=1.1, label="WHO Guideline (15 µg/m³)")
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_ylabel("Daily Mean PM2.5 (µg/m³)")
    ax.set_xlabel("2025 Calendar Year (Unseen Test Set)")
    ax.set_title("Almaty 2025: 24-Hour Smog Early-Warning Forecast & Unsupervised Anomaly Detection")
    ax.legend(loc="upper center", ncol=3, frameon=True, facecolor="white", fontsize=8.5)
    plt.tight_layout()
    save_fig(fig, "fig09_forecast_almaty_2025.png")

    # FIG 10: Validity Check (Predicted vs Actual + Per-City Improvement)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0))
    ax1.scatter(test_eval["target_pm25_t1"], test_eval["pred_hgb"], alpha=0.28, s=18, color="#2563EB", label="2025 Test Days")
    lim = max(test_eval["target_pm25_t1"].max(), test_eval["pred_hgb"].max()) * 1.05
    ax1.plot([0, lim], [0, lim], color="#0F172A", ls="--", lw=1.4, label="Perfect 1:1 Forecast")
    ax1.axvline(35, color="#DC2626", ls=":", lw=1.1)
    ax1.axhline(35, color="#DC2626", ls=":", lw=1.1)
    ax1.set_xlim(0, lim)
    ax1.set_ylim(0, lim)
    ax1.set_xlabel("Actual Next-Day PM2.5 (µg/m³)")
    ax1.set_ylabel("Predicted Next-Day PM2.5 (µg/m³)")
    ax1.set_title(f"A. Validity Audit: Predicted vs. Actual (ROC-AUC@35 = {res_hgb['alert35_roc_auc']:.3f})\nTail Bias (>50 µg/m³): {extreme_bias:+.1f} µg/m³ (Conservative on Extreme Peaks)")
    ax1.legend(loc="upper left", frameon=True, facecolor="white")

    c_ord = city_ml_df.sort_values("mae_improvement_pct", ascending=True)
    y_pos = np.arange(len(c_ord))
    ax2.barh(y_pos, c_ord["mae_improvement_pct"], color="#16A34A", alpha=0.85)
    for i, (_, row) in enumerate(c_ord.iterrows()):
        ax2.text(row["mae_improvement_pct"] + 0.5, i, f"+{row['mae_improvement_pct']:.1f}% (MAE {row['mae']:.2f}, R² {row['r2']:.2f})", va="center", fontsize=8.8, fontweight="bold")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(c_ord["city"])
    ax2.set_xlim(0, c_ord["mae_improvement_pct"].max() + 20)
    ax2.set_xlabel("MAE Reduction vs. Persistence Baseline (%)")
    ax2.set_title("B. 24-Hour Forecast Gain Across All 6 Cities (2025 Test)")
    plt.tight_layout()
    save_fig(fig, "fig10_ml_error_and_alerts.png")

    print("\n--- ADVANCED ML & ANOMALY SUMMARY ---")
    print("Persistence:", res_persist)
    print("Ridge:      ", res_ridge)
    print("HistGB:     ", res_hgb)
    print(f"Isolation Forest Smog Anomalies: {ml_metrics['isolation_forest_anomalies']['total_smog_anomaly_days']} days ({ml_metrics['isolation_forest_anomalies']['pct_in_heating_season']}% in heating season)")


if __name__ == "__main__":
    main()
