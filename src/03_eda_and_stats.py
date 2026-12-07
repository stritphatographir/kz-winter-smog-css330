#!/usr/bin/env python3
"""
Step 3: Exploratory Data Analysis, Statistical Hypothesis Testing, OLS Diagnostics,
and Publication-Grade Visualizations.
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.diagnostic import het_breuschpagan
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Clean editorial styling
plt.rcParams.update({
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#F8FAFC",
    "axes.edgecolor": "#CBD5E1",
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linestyle": "--",
    "grid.alpha": 0.7,
    "font.family": "DejaVu Sans",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9,
})

CITY_COLORS = {
    "Almaty": "#DC2626",
    "Karaganda": "#EA580C",
    "Ust-Kamenogorsk": "#D97706",
    "Shymkent": "#7C3AED",
    "Astana": "#2563EB",
    "Aktobe": "#0D9488",
}


def save_fig(fig, name: str):
    path = FIG_DIR / name
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  Saved {path.name}")


def main():
    print("Loading cleaned datasets...")
    hourly = pd.read_csv(PROC_DIR / "kz_air_quality_hourly_clean.csv", parse_dates=["timestamp_utc", "timestamp_local"])
    daily = pd.read_csv(PROC_DIR / "kz_air_quality_daily_clean.csv", parse_dates=["date"])
    monthly = pd.read_csv(PROC_DIR / "kz_city_monthly_summary.csv")
    wb_latest = pd.read_csv(PROC_DIR / "world_bank_peer_latest.csv")

    # Sort cities by mean PM2.5 descending
    city_order = daily.groupby("city")["pm2_5_mean"].mean().sort_values(ascending=False).index.tolist()

    # 1. Summary Statistics Table (City-level)
    print("Computing summary statistics and pivot tables...")
    city_summary = daily.groupby("city").agg(
        days=("pm2_5_mean", "count"),
        pm25_mean=("pm2_5_mean", "mean"),
        pm25_median=("pm2_5_mean", "median"),
        pm25_std=("pm2_5_mean", "std"),
        pm25_p90=("pm2_5_mean", lambda s: np.percentile(s, 90)),
        pm25_max=("pm2_5_mean", "max"),
        pm10_mean=("pm10_mean", "mean"),
        so2_mean=("so2_mean", "mean"),
        no2_mean=("no2_mean", "mean"),
        wind_ms_mean=("wind_speed_ms", "mean"),
        temp_c_mean=("temp_mean_c", "mean"),
        pct_over_who15=("exceeds_who_15", lambda s: 100 * s.mean()),
        pct_severe35=("exceeds_severe_35", lambda s: 100 * s.mean()),
        pct_hazardous75=("exceeds_hazardous_75", lambda s: 100 * s.mean()),
    ).loc[city_order].round(2)
    city_summary.to_csv(PROC_DIR / "summary_by_city.csv")

    # Pivot table: City x Season mean PM2.5
    season_order = ["Winter", "Spring", "Summer", "Autumn"]
    pivot_season = daily.pivot_table(index="city", columns="season", values="pm2_5_mean", aggfunc="mean").loc[city_order, season_order].round(2)
    pivot_season["Winter_to_Summer_Ratio"] = (pivot_season["Winter"] / pivot_season["Summer"]).round(2)
    pivot_season.to_csv(PROC_DIR / "pivot_city_season_pm25.csv")

    # 2. Statistical Hypothesis Tests
    print("Running statistical hypothesis tests...")
    heat = daily[daily["is_heating_season"] == 1]["pm2_5_mean"]
    non_heat = daily[daily["is_heating_season"] == 0]["pm2_5_mean"]
    t_stat, t_p = stats.ttest_ind(heat, non_heat, equal_var=False)
    u_stat, u_p = stats.mannwhitneyu(heat, non_heat, alternative="two-sided")
    pooled_sd = np.sqrt(((len(heat) - 1) * heat.var() + (len(non_heat) - 1) * non_heat.var()) / (len(heat) + len(non_heat) - 2))
    cohens_d_heat = float((heat.mean() - non_heat.mean()) / pooled_sd)

    # Chi-square: Heating season vs WHO 15 ug/m3 exceedance
    ct_who = pd.crosstab(daily["is_heating_season"], daily["exceeds_who_15"])
    chi2_stat, chi2_p, chi2_dof, _ = stats.chi2_contingency(ct_who)
    cramers_v = float(np.sqrt(chi2_stat / len(daily)))

    # Kruskal-Wallis across 6 cities
    city_groups = [daily[daily["city"] == c]["pm2_5_mean"].values for c in city_order]
    kw_stat, kw_p = stats.kruskal(*city_groups)

    # Weekday vs Weekend test (Almaty vs All cities)
    wkday = daily[daily["is_weekend"] == 0]["pm2_5_mean"]
    wkend = daily[daily["is_weekend"] == 1]["pm2_5_mean"]
    wk_u, wk_p = stats.mannwhitneyu(wkday, wkend, alternative="two-sided")

    # Almaty vs Astana winter comparison (Mountain Basin vs Open Steppe)
    alm_win = daily[(daily["city"] == "Almaty") & (daily["season"] == "Winter")]["pm2_5_mean"]
    ast_win = daily[(daily["city"] == "Astana") & (daily["season"] == "Winter")]["pm2_5_mean"]
    aa_u, aa_p = stats.mannwhitneyu(alm_win, ast_win, alternative="two-sided")

    # Spearman correlations with PM2.5
    corr_vars = ["pm2_5_mean", "pm10_mean", "so2_mean", "no2_mean", "co_mean", "o3_mean",
                 "temp_mean_c", "hdd_18c", "wind_speed_ms", "calm_hours", "rh_mean_pct", "pressure_mean_hpa", "precip_sum_mm"]
    spearman_corr = daily[corr_vars].corr(method="spearman").round(3)
    pearson_corr = daily[corr_vars].corr(method="pearson").round(3)

    # 3. Multivariate OLS Regression on log1p(PM2.5) with City Fixed Effects & Assumption Checks
    print("Fitting OLS regression with HC3 robust SEs & assumption diagnostics...")
    reg_df = daily.copy()
    reg_df["log_pm25"] = np.log1p(reg_df["pm2_5_mean"])
    # Center surface pressure by city mean to remove elevation-driven multicollinearity (Almaty ~800m vs Aktobe ~220m)
    reg_df["pressure_anom_hpa"] = reg_df["pressure_mean_hpa"] - reg_df.groupby("city")["pressure_mean_hpa"].transform("mean")
    # Standardize continuous predictors for comparable standardized betas (drop calm_hours to avoid wind collinearity)
    num_preds = ["hdd_18c", "wind_speed_ms", "rh_mean_pct", "pressure_anom_hpa", "precip_sum_mm", "is_heating_season", "is_weekend"]
    X = pd.DataFrame(index=reg_df.index)
    for col in num_preds:
        if col in ["is_heating_season", "is_weekend"]:
            X[col] = reg_df[col].astype(float)
        else:
            X[col] = (reg_df[col] - reg_df[col].mean()) / reg_df[col].std()

    # City fixed effects (reference = Astana, the windy steppe capital)
    for c in city_order:
        if c != "Astana":
            X[f"city_{c}"] = (reg_df["city"] == c).astype(float)
    X_const = sm.add_constant(X)
    y = reg_df["log_pm25"]

    ols_model = sm.OLS(y, X_const).fit(cov_type="HC3")

    # VIF check on continuous + dummy predictors
    vif_table = []
    for i, col in enumerate(X_const.columns):
        if col != "const":
            vif_table.append({"feature": col, "vif": round(float(variance_inflation_factor(X_const.values, i)), 2)})

    # Breusch-Pagan test for heteroskedasticity (why we use HC3 robust SEs!)
    bp_lm, bp_p, bp_f, bp_fp = het_breuschpagan(ols_model.resid, X_const)
    # Jarque-Bera normality of residuals
    jb_stat, jb_p = stats.jarque_bera(ols_model.resid)
    # Durbin-Watson autocorrelation check
    dw_stat = float(sm.stats.stattools.durbin_watson(ols_model.resid))

    ols_coefs = pd.DataFrame({
        "feature": ols_model.params.index,
        "coef": ols_model.params.values,
        "se_hc3": ols_model.bse.values,
        "t_stat": ols_model.tvalues.values,
        "p_value": ols_model.pvalues.values,
        "ci_low": ols_model.conf_int()[0].values,
        "ci_high": ols_model.conf_int()[1].values,
    }).round(4)
    ols_coefs.to_csv(PROC_DIR / "ols_regression_summary.csv", index=False)

    # Save metrics JSON
    metrics = {
        "city_order_by_pm25": city_order,
        "city_summary": city_summary.to_dict(orient="index"),
        "pivot_city_season_pm25": pivot_season.to_dict(orient="index"),
        "hypothesis_tests": {
            "heating_vs_nonheating_pm25": {
                "heating_mean": round(float(heat.mean()), 2),
                "heating_median": round(float(heat.median()), 2),
                "nonheating_mean": round(float(non_heat.mean()), 2),
                "nonheating_median": round(float(non_heat.median()), 2),
                "fold_change_mean": round(float(heat.mean() / non_heat.mean()), 2),
                "welch_t": round(float(t_stat), 2),
                "welch_p": float(t_p),
                "mann_whitney_u": float(u_stat),
                "mann_whitney_p": float(u_p),
                "cohens_d": round(cohens_d_heat, 3),
            },
            "heating_vs_who_exceedance_chi2": {
                "heating_exceed_pct": round(float(100 * daily[daily["is_heating_season"] == 1]["exceeds_who_15"].mean()), 1),
                "nonheating_exceed_pct": round(float(100 * daily[daily["is_heating_season"] == 0]["exceeds_who_15"].mean()), 1),
                "chi2_stat": round(float(chi2_stat), 2),
                "p_value": float(chi2_p),
                "cramers_v": round(cramers_v, 3),
            },
            "city_differences_kruskal": {"H_stat": round(float(kw_stat), 2), "p_value": float(kw_p)},
            "weekday_vs_weekend_pm25": {
                "weekday_mean": round(float(wkday.mean()), 2),
                "weekend_mean": round(float(wkend.mean()), 2),
                "mann_whitney_p": round(float(wk_p), 4),
            },
            "almaty_vs_astana_winter": {
                "almaty_winter_mean": round(float(alm_win.mean()), 2),
                "astana_winter_mean": round(float(ast_win.mean()), 2),
                "almaty_winter_wind_ms": round(float(daily[(daily["city"] == "Almaty") & (daily["season"] == "Winter")]["wind_speed_ms"].mean()), 2),
                "astana_winter_wind_ms": round(float(daily[(daily["city"] == "Astana") & (daily["season"] == "Winter")]["wind_speed_ms"].mean()), 2),
                "mann_whitney_p": float(aa_p),
            },
        },
        "spearman_with_pm25": spearman_corr["pm2_5_mean"].to_dict(),
        "ols_log_pm25": {
            "r2": round(float(ols_model.rsquared), 4),
            "adj_r2": round(float(ols_model.rsquared_adj), 4),
            "n_obs": int(ols_model.nobs),
            "breusch_pagan_lm": round(float(bp_lm), 2),
            "breusch_pagan_p": float(bp_p),
            "jarque_bera_stat": round(float(jb_stat), 2),
            "jarque_bera_p": float(jb_p),
            "durbin_watson": round(dw_stat, 3),
            "max_vif": max(v["vif"] for v in vif_table),
            "vif_table": vif_table,
            "coefficients": ols_coefs.to_dict(orient="records"),
        },
    }
    (PROC_DIR / "eda_stats_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # ================== GENERATE 7 PUBLICATION-GRADE CHARTS ==================
    print("Generating publication-grade charts...")

    # FIG 1: City PM2.5 Distribution + WHO Exceedance Burden
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.15, 1]})
    sns.boxplot(
        data=daily, y="city", x="pm2_5_mean", order=city_order,
        palette=CITY_COLORS, showfliers=False, width=0.55, ax=ax1, hue="city", legend=False
    )
    means = daily.groupby("city")["pm2_5_mean"].mean().loc[city_order]
    ax1.scatter(means.values, range(len(city_order)), color="#0F172A", s=45, zorder=5, label="Daily Mean")
    ax1.axvline(15, color="#16A34A", ls="--", lw=1.6, label="WHO 24h Guideline (15 µg/m³)")
    ax1.axvline(35, color="#DC2626", ls=":", lw=1.6, label="Severe Smog (35 µg/m³)")
    ax1.set_title("A. Daily PM2.5 Distribution by City (2023–2025)")
    ax1.set_xlabel("Daily Mean PM2.5 (µg/m³)")
    ax1.set_ylabel("")
    ax1.legend(loc="lower right", frameon=True, facecolor="white")

    y_pos = np.arange(len(city_order))
    who_pct = city_summary["pct_over_who15"].values
    sev_pct = city_summary["pct_severe35"].values
    ax2.barh(y_pos - 0.18, who_pct, height=0.35, color="#F59E0B", label="> 15 µg/m³ (Exceeds WHO)")
    ax2.barh(y_pos + 0.18, sev_pct, height=0.35, color="#B91C1C", label="> 35 µg/m³ (Severe Smog)")
    for i, (w, s) in enumerate(zip(who_pct, sev_pct)):
        ax2.text(w + 1.0, i - 0.18, f"{w:.1f}%", va="center", fontsize=8.5, fontweight="bold", color="#92400E")
        ax2.text(s + 1.0, i + 0.18, f"{s:.1f}%", va="center", fontsize=8.5, fontweight="bold", color="#991B1B")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(city_order)
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(who_pct) + 16)
    ax2.set_title("B. Share of Days Exceeding Health Thresholds")
    ax2.set_xlabel("% of Days (n = 1,095 days/city)")
    ax2.legend(loc="lower right", frameon=True, facecolor="white")
    fig.suptitle("Kazakhstan Urban PM2.5 Burden: Mountain Basins & Coal Hubs Lead Exceedances", fontsize=14.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    save_fig(fig, "fig01_city_pm25_overview.png")

    # FIG 2: City x Month Seasonality Heatmap
    month_piv = daily.pivot_table(index="city", columns="month", values="pm2_5_mean", aggfunc="mean").loc[city_order]
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    month_piv.columns = month_names
    fig, ax = plt.subplots(figsize=(12, 4.8))
    sns.heatmap(
        month_piv, annot=True, fmt=".1f", cmap="YlOrRd", linewidths=0.6, linecolor="white",
        cbar_kws={"label": "Mean Daily PM2.5 (µg/m³)"}, ax=ax
    )
    ax.set_title("The Winter Smog Wall: Mean PM2.5 (µg/m³) by City and Calendar Month (2023–2025)", pad=12)
    ax.set_xlabel("Month (Official Heating Season: Oct 15 – Apr 15)")
    ax.set_ylabel("")
    save_fig(fig, "fig02_monthly_seasonality_heatmap.png")

    # FIG 3: Heating Season vs Non-Heating Season (PM2.5 & SO2)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    h_piv_pm = daily.pivot_table(index="city", columns="is_heating_season", values="pm2_5_mean", aggfunc="mean").loc[city_order]
    h_piv_so2 = daily.pivot_table(index="city", columns="is_heating_season", values="so2_mean", aggfunc="mean").loc[city_order]
    x = np.arange(len(city_order))
    w = 0.36
    ax1.bar(x - w/2, h_piv_pm[0], width=w, color="#60A5FA", label="Non-Heating (Apr 16–Oct 14)")
    ax1.bar(x + w/2, h_piv_pm[1], width=w, color="#DC2626", label="Heating Season (Oct 15–Apr 15)")
    for i, c in enumerate(city_order):
        ratio = h_piv_pm.loc[c, 1] / max(h_piv_pm.loc[c, 0], 0.1)
        ax1.text(i + w/2, h_piv_pm.loc[c, 1] + 0.8, f"{ratio:.1f}x", ha="center", fontsize=8.5, fontweight="bold", color="#991B1B")
    ax1.axhline(15, color="#16A34A", ls="--", lw=1.3, label="WHO 15 µg/m³")
    ax1.set_xticks(x)
    ax1.set_xticklabels(city_order, rotation=20, ha="right")
    ax1.set_ylabel("Mean Daily PM2.5 (µg/m³)")
    ax1.set_title(f"A. PM2.5 Surge in Heating Season (Overall {metrics['hypothesis_tests']['heating_vs_nonheating_pm25']['fold_change_mean']}x, p < 0.001)")
    ax1.legend(frameon=True, facecolor="white")

    ax2.bar(x - w/2, h_piv_so2[0], width=w, color="#93C5FD", label="Non-Heating")
    ax2.bar(x + w/2, h_piv_so2[1], width=w, color="#B45309", label="Heating Season")
    for i, c in enumerate(city_order):
        ratio = h_piv_so2.loc[c, 1] / max(h_piv_so2.loc[c, 0], 0.1)
        ax2.text(i + w/2, h_piv_so2.loc[c, 1] + 1.2, f"{ratio:.1f}x", ha="center", fontsize=8.5, fontweight="bold", color="#78350F")
    ax2.set_xticks(x)
    ax2.set_xticklabels(city_order, rotation=20, ha="right")
    ax2.set_ylabel("Mean Daily SO2 (µg/m³)")
    ax2.set_title("B. Coal Combustion Signature: Sulfur Dioxide (SO2) Surge")
    ax2.legend(frameon=True, facecolor="white")
    plt.tight_layout()
    save_fig(fig, "fig03_heating_vs_nonheating.png")

    # FIG 4: Diurnal Chemical Fingerprint (Almaty) + Pollution Regimes by City
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0))
    alm_win_h = hourly[(hourly["city"] == "Almaty") & (hourly["season"] == "Winter")].groupby("hour_local")[["pm2_5", "sulphur_dioxide", "nitrogen_dioxide"]].mean()
    # Normalize each to its daily mean (= 100%) to compare diurnal shape cleanly
    alm_norm = alm_win_h / alm_win_h.mean() * 100
    ax1.plot(alm_norm.index, alm_norm["pm2_5"], color="#DC2626", lw=2.5, marker="o", ms=4, label="PM2.5 (Fine Particles)")
    ax1.plot(alm_norm.index, alm_norm["sulphur_dioxide"], color="#D97706", lw=2.2, ls="--", marker="s", ms=3.5, label="SO2 (Coal Heating)")
    ax1.plot(alm_norm.index, alm_norm["nitrogen_dioxide"], color="#2563EB", lw=2.2, ls="-.", marker="^", ms=3.5, label="NO2 (Traffic + Heating)")
    ax1.axhline(100, color="#64748B", lw=1, ls=":")
    ax1.axvspan(18, 23, color="#FEE2E2", alpha=0.5, label="Evening Inversion & Heating Peak")
    ax1.set_xticks(range(0, 24, 3))
    ax1.set_xlabel("Local Clock Hour (Adjusted for Mar 2024 UTC+6 → UTC+5 Shift)")
    ax1.set_ylabel("Relative Concentration (% of 24h Mean)")
    ax1.set_title("A. Almaty Winter Diurnal Cycle: Overnight Trapping vs. Midday Mixing")
    ax1.legend(loc="lower left", frameon=True, facecolor="white", fontsize=8.3)

    reg_ct = pd.crosstab(hourly["city"], hourly["pollution_regime"], normalize="index").loc[city_order] * 100
    for col in ["Background / Moderate", "Combustion Smog", "Dust Event"]:
        if col not in reg_ct.columns:
            reg_ct[col] = 0.0
    reg_ct = reg_ct[["Combustion Smog", "Dust Event", "Background / Moderate"]]
    reg_ct.plot(kind="barh", stacked=True, color=["#DC2626", "#F59E0B", "#CBD5E1"], ax=ax2, edgecolor="white")
    ax2.invert_yaxis()
    ax2.set_xlabel("% of All Hours (2023–2025)")
    ax2.set_ylabel("")
    ax2.set_title("B. Source Regime Separation: Combustion Smog vs. Desert Dust")
    ax2.legend(loc="lower right", frameon=True, facecolor="white")
    plt.tight_layout()
    save_fig(fig, "fig04_diurnal_chemical_fingerprint.png")

    # FIG 5: Wind Stagnation Trap (Almaty vs Astana) + Spearman Correlation Heatmap
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.05, 1.1]})
    win_aa = daily[(daily["season"] == "Winter") & (daily["city"].isin(["Almaty", "Astana", "Karaganda"]))].copy()
    for c in ["Almaty", "Karaganda", "Astana"]:
        sub = win_aa[win_aa["city"] == c]
        ax1.scatter(sub["wind_speed_ms"], sub["pm2_5_mean"], alpha=0.35, s=22, color=CITY_COLORS[c], label=f"{c} (wind={sub['wind_speed_ms'].mean():.1f} m/s)")
        # Smooth binned trend line
        bins = np.linspace(sub["wind_speed_ms"].min(), np.percentile(sub["wind_speed_ms"], 95), 8)
        sub_b = sub.groupby(pd.cut(sub["wind_speed_ms"], bins), observed=True)[["wind_speed_ms", "pm2_5_mean"]].mean().dropna()
        ax1.plot(sub_b["wind_speed_ms"], sub_b["pm2_5_mean"], color=CITY_COLORS[c], lw=2.5)
    ax1.axvline(2.0, color="#0F172A", ls="--", lw=1.3, label="Calm Trap Threshold (2.0 m/s)")
    ax1.set_xlabel("Daily Mean Wind Speed (m/s)")
    ax1.set_ylabel("Daily Mean PM2.5 (µg/m³)")
    ax1.set_title("A. Winter Wind Shield: Astana Ventilates, Almaty Traps")
    ax1.legend(frameon=True, facecolor="white", fontsize=8.3)

    corr_sub_cols = ["pm2_5_mean", "so2_mean", "no2_mean", "hdd_18c", "wind_speed_ms", "calm_hours", "rh_mean_pct", "pressure_mean_hpa"]
    corr_labels = ["PM2.5", "SO2", "NO2", "Heating\nDeg. Days", "Wind\nSpeed", "Calm\nHours", "Rel.\nHumidity", "Surface\nPressure"]
    cmat = daily[corr_sub_cols].corr(method="spearman")
    mask = np.triu(np.ones_like(cmat, dtype=bool), k=1)
    sns.heatmap(
        cmat, mask=mask, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1,
        xticklabels=corr_labels, yticklabels=corr_labels, linewidths=0.5, ax=ax2, cbar_kws={"shrink": 0.8}
    )
    ax2.set_title("B. Spearman Correlation Matrix (All 6 Cities, n = 6,570 days)")
    plt.tight_layout()
    save_fig(fig, "fig05_wind_temp_stagnation.png")

    # FIG 6: OLS Regression Standardized Coefficients & Residual Assumption Diagnostics
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))
    plot_coefs = ols_coefs[ols_coefs["feature"] != "const"].sort_values("coef")
    label_map = {
        "hdd_18c": "Heating Degree Days (1 SD)",
        "wind_speed_ms": "Wind Speed (1 SD)",
        "calm_hours": "Calm Hours/Day (1 SD)",
        "rh_mean_pct": "Relative Humidity (1 SD)",
        "pressure_anom_hpa": "Pressure Anomaly (1 SD)",
        "precip_sum_mm": "Precipitation (1 SD)",
        "is_heating_season": "Heating Season (Dummy)",
        "is_weekend": "Weekend (Dummy)",
        "city_Almaty": "City FE: Almaty (vs Astana)",
        "city_Karaganda": "City FE: Karaganda (vs Astana)",
        "city_Ust-Kamenogorsk": "City FE: Ust-Kamenogorsk",
        "city_Shymkent": "City FE: Shymkent (vs Astana)",
        "city_Aktobe": "City FE: Aktobe (vs Astana)",
    }
    ylabels = [label_map.get(f, f) for f in plot_coefs["feature"]]
    colors = ["#DC2626" if v > 0 else "#2563EB" for v in plot_coefs["coef"]]
    ax1.barh(ylabels, plot_coefs["coef"], xerr=1.96 * plot_coefs["se_hc3"], color=colors, alpha=0.85, capsize=3)
    ax1.axvline(0, color="#0F172A", lw=1)
    ax1.set_xlabel("Effect on log(1 + PM2.5) with 95% HC3 Robust CI")
    ax1.set_title(f"A. Multivariate OLS Drivers (Adj. R² = {ols_model.rsquared_adj:.3f}, max VIF = {metrics['ols_log_pm25']['max_vif']})")

    # Residuals vs Fitted diagnostic
    fitted = ols_model.fittedvalues
    resid = ols_model.resid
    ax2.scatter(fitted, resid, alpha=0.18, s=12, color="#334155")
    ax2.axhline(0, color="#DC2626", ls="--", lw=1.4)
    ax2.set_xlabel("Fitted log(1 + PM2.5)")
    ax2.set_ylabel("OLS Residuals")
    ax2.set_title(f"B. Assumption Check: Residuals vs Fitted\n(Breusch-Pagan p < 0.001 → HC3 Robust SEs; DW = {dw_stat:.2f} → Needs ML Time-Series)")
    plt.tight_layout()
    save_fig(fig, "fig06_ols_diagnostics.png")

    # FIG 7: World Bank International Benchmark
    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    wb_plot = wb_latest.dropna(subset=["pm25_annual_exposure_ugm3"]).copy()
    wb_plot = wb_plot.sort_values("pm25_annual_exposure_ugm3", ascending=True)
    bar_colors = ["#DC2626" if iso == "KAZ" else ("#F59E0B" if iso in ["UZB", "KGZ"] else "#3B82F6") for iso in wb_plot["country_iso3"]]
    bars = ax.barh(wb_plot["country_name"], wb_plot["pm25_annual_exposure_ugm3"], color=bar_colors, height=0.58)
    for bar, (_, row) in zip(bars, wb_plot.iterrows()):
        coal = row.get("coal_electricity_pct", np.nan)
        coal_txt = f" | Coal Elec: {coal:.0f}% ({int(row['coal_electricity_pct_year'])})" if pd.notna(coal) else ""
        yr = int(row["pm25_annual_exposure_ugm3_year"])
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                f"{row['pm25_annual_exposure_ugm3']:.1f} µg/m³ ({yr}){coal_txt}",
                va="center", fontsize=9, fontweight="bold" if row["country_iso3"] == "KAZ" else "normal")
    ax.axvline(5, color="#16A34A", ls="--", lw=1.5, label="WHO Annual Guideline (5 µg/m³)")
    ax.set_xlim(0, wb_plot["pm25_annual_exposure_ugm3"].max() + 22)
    ax.set_xlabel("Population-Weighted Annual PM2.5 Exposure (µg/m³) — World Bank Latest Valid Year")
    ax.set_title("Global Benchmark: Kazakhstan vs. Central Asian & European Peers (World Bank API)")
    ax.legend(loc="lower right", frameon=True, facecolor="white")
    plt.tight_layout()
    save_fig(fig, "fig07_world_bank_benchmark.png")

    print("\n--- KEY EDA & STATISTICAL RESULTS ---")
    print(city_summary[["pm25_mean", "pm25_median", "pct_over_who15", "pct_severe35", "so2_mean", "wind_ms_mean"]])
    print(f"\nHeating vs Non-Heating PM2.5: {heat.mean():.2f} vs {non_heat.mean():.2f} ({heat.mean()/non_heat.mean():.2f}x), Cohen's d={cohens_d_heat:.2f}, p={u_p:.2e}")
    print(f"OLS Adj R2 = {ols_model.rsquared_adj:.3f}, DW = {dw_stat:.3f}, max VIF = {metrics['ols_log_pm25']['max_vif']}")


if __name__ == "__main__":
    main()
