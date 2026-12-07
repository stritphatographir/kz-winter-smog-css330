#!/usr/bin/env python3
"""
Step 9: Build the interactive, animated HTML defence deck
(slides/CSS330_Interactive_Presentation.html).

Method: "frontend-slides" fixed-stage architecture
(https://github.com/zarazhangrui/frontend-slides):
  * one self-contained HTML file, inline CSS/JS, no chart libraries
  * every slide authored on a fixed 1920x1080 stage, scaled as a whole
  * slide switching by .active/.visible (visibility/opacity), never display:none
  * prefers-reduced-motion support, keyboard/touch/wheel navigation

Data rule: every number on every slide is read or computed here from
data/processed/*. Static text numbers are injected through {{tokens}};
live demos read the JSON payload (__PAYLOAD__). The build fails if a
token is not resolved.
"""

import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = ROOT / "slides" / "CSS330_Interactive_Presentation.html"

CITY_ORDER_FALLBACK = ["Almaty", "Shymkent", "Karaganda", "Ust-Kamenogorsk", "Astana", "Aktobe"]


# ---------------------------------------------------------------- helpers
def f(v, d=1):
    """Format a number with thousands separators and fixed decimals."""
    return f"{float(v):,.{d}f}"


def n(v):
    return f"{int(round(float(v))):,}"


def p_fmt(p):
    """Readable p-value string."""
    p = float(p)
    if p == 0:
        return "&lt; 10<sup>−300</sup>"
    if p < 1e-3:
        exp = int(np.floor(np.log10(p)))
        mant = p / 10 ** exp
        return f"{mant:.1f}×10<sup>−{abs(exp)}</sup>"
    return f"{p:.3f}"


def vif_tables(daily, city_order):
    """Recompute the OLS VIF table twice: raw pressure vs city-centred pressure.
    Mirrors the design matrix in src/03_eda_and_stats.py exactly."""
    import statsmodels.api as sm
    from statsmodels.stats.outliers_influence import variance_inflation_factor

    out = {}
    d = daily.copy()
    d["pressure_anom_hpa"] = d["pressure_mean_hpa"] - d.groupby("city")["pressure_mean_hpa"].transform("mean")
    for label, pcol in (("raw", "pressure_mean_hpa"), ("centred", "pressure_anom_hpa")):
        X = pd.DataFrame(index=d.index)
        for col in ["hdd_18c", "wind_speed_ms", "rh_mean_pct", pcol, "precip_sum_mm"]:
            X[col] = (d[col] - d[col].mean()) / d[col].std()
        X["is_heating_season"] = d["is_heating_season"].astype(float)
        X["is_weekend"] = d["is_weekend"].astype(float)
        for c in city_order:
            if c != "Astana":
                X[f"city_{c}"] = (d["city"] == c).astype(float)
        Xc = sm.add_constant(X)
        rows = []
        for i, col in enumerate(Xc.columns):
            if col == "const":
                continue
            name = "pressure (raw hPa)" if col == "pressure_mean_hpa" else (
                "pressure (city-centred)" if col == "pressure_anom_hpa" else col)
            rows.append({"feature": name, "vif": round(float(variance_inflation_factor(Xc.values, i)), 2)})
        out[label] = rows
    return out


def alert_stats(actual, pred, thr, event=35.0):
    y = actual > event
    p = pred > thr
    tp = int((y & p).sum()); fp = int((~y & p).sum()); fn = int((y & ~p).sum())
    rec = tp / (tp + fn) if tp + fn else 0.0
    prec = tp / (tp + fp) if tp + fp else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "recall": rec, "precision": prec, "f1": f1}


# ---------------------------------------------------------------- main
def main():
    eda = json.loads((PROC / "eda_stats_metrics.json").read_text(encoding="utf-8"))
    ml = json.loads((PROC / "ml_advanced_metrics.json").read_text(encoding="utf-8").replace("NaN", "null"))
    audit = json.loads((PROC / "wrangling_audit_log.json").read_text(encoding="utf-8"))
    wb = pd.read_csv(PROC / "world_bank_peer_latest.csv")
    daily = pd.read_csv(PROC / "kz_daily_with_ml_predictions.csv", parse_dates=["date"])
    hourly = pd.read_csv(
        PROC / "kz_air_quality_hourly_clean.csv",
        usecols=["timestamp_utc", "city", "pm2_5", "sulphur_dioxide", "nitrogen_dioxide",
                 "season", "hour_local", "utc_offset_hours", "date_local"],
    )

    city_order = eda.get("city_order_by_pm25", CITY_ORDER_FALLBACK)
    cs = eda["city_summary"]
    piv = eda["pivot_city_season_pm25"]
    ht = eda["hypothesis_tests"]
    ols = eda["ols_log_pm25"]
    models = ml["test_2025_models"]
    meta = {m["city"]: m for m in audit["air_quality_raw"]["city_metadata"]}
    clean = audit["cleaning_actions"]
    per_city_ml = {r["city"]: r for r in ml["per_city_test_2025"]}

    # ---- 1. city cards (explorer)
    cities = []
    for c in city_order:
        m = meta[c]
        cities.append({
            "city": c, "topo": m["topography"], "fuel": m["heating_fuel"], "elev": m["elevation_m"],
            "pop": m["population_m"], "region": m["region"],
            "pm25": cs[c]["pm25_mean"], "who": cs[c]["pct_over_who15"], "sev": cs[c]["pct_severe35"],
            "so2": cs[c]["so2_mean"], "no2": cs[c]["no2_mean"], "wind": cs[c]["wind_ms_mean"],
            "p90": cs[c]["pm25_p90"], "max": cs[c]["pm25_max"],
            "seasons": [piv[c][s] for s in ("Winter", "Spring", "Summer", "Autumn")],
            "ratio": piv[c]["Winter_to_Summer_Ratio"],
        })

    # ---- 2. monthly heatmap (city x month)
    hm = daily.pivot_table(index="city", columns="month", values="pm2_5_mean", aggfunc="mean").loc[city_order].round(1)

    # ---- 3. Almaty winter diurnal profile (normalised % of daily mean)
    hourly["season"] = hourly["season"].astype(str)
    aw = hourly[(hourly["city"] == "Almaty") & (hourly["season"] == "Winter")]
    prof = aw.groupby("hour_local")[["pm2_5", "sulphur_dioxide", "nitrogen_dioxide"]].mean()
    prof = (prof / prof.mean() * 100).round(1)
    diurnal = {"pm25": prof["pm2_5"].tolist(), "so2": prof["sulphur_dioxide"].tolist(),
               "no2": prof["nitrogen_dioxide"].tolist()}

    # ---- 4. Timezone demo: Almaty winter 2023-24 (UTC+6) vs 2024-25 (UTC+5)
    alm = hourly[hourly["city"] == "Almaty"].copy()
    ts = pd.to_datetime(alm["timestamp_utc"], utc=True)
    alm["utc_h"] = ts.dt.hour
    dl = pd.to_datetime(alm["date_local"])
    w1 = (dl >= "2023-12-01") & (dl < "2024-03-01")
    w2 = (dl >= "2024-12-01") & (dl < "2025-03-01")
    tz = {}
    for key, mask in (("w1", w1), ("w2", w2)):
        sub = alm[mask]
        correct = sub.groupby((sub["utc_h"] + sub["utc_offset_hours"]) % 24)["pm2_5"].mean().reindex(range(24))
        naive = sub.groupby((sub["utc_h"] + 5) % 24)["pm2_5"].mean().reindex(range(24))
        tz[key] = {"correct": correct.round(2).tolist(), "naive": naive.round(2).tolist(),
                   "offset": int(sub["utc_offset_hours"].mode().iloc[0])}

    # ---- 5. winter wind vs PM2.5 scatter (Almaty & Astana)
    win = daily[(daily["season"] == "Winter") & daily["city"].isin(["Almaty", "Astana"])]
    scatter = {c: win[win["city"] == c][["wind_speed_ms", "pm2_5_mean"]].round(2).values.tolist()
               for c in ("Almaty", "Astana")}

    # ---- 6. Almaty 2025 held-out forecast (alert simulator)
    a25 = daily[(daily["city"] == "Almaty") & (daily["year"] == 2025) & daily["pred_hgb"].notna()].sort_values("date")
    alm25 = {"dates": a25["date"].dt.strftime("%Y-%m-%d").tolist(),
             "actual": a25["pm2_5_mean"].round(4).tolist(),
             "pred": a25["pred_hgb"].round(4).tolist()}
    # stats on exactly the values the browser simulator uses
    act, prd = np.array(alm25["actual"]), np.array(alm25["pred"])
    s35 = alert_stats(act, prd, 35.0)
    s28 = alert_stats(act, prd, 28.0)
    ref = per_city_ml["Almaty"]
    assert abs(s35["recall"] - ref["alert35_recall"]) < 1e-3, "Almaty recall mismatch vs ml_advanced_metrics.json"
    assert abs(s35["precision"] - ref["alert35_precision"]) < 1e-3, "Almaty precision mismatch"

    # ---- 7. VIF tables
    vifs = vif_tables(daily, city_order)
    vif_raw_max = max(r["vif"] for r in vifs["raw"])
    vif_raw_top = max(vifs["raw"], key=lambda r: r["vif"])
    vif_cent_max = max(r["vif"] for r in vifs["centred"])
    assert abs(vif_cent_max - ols["max_vif"]) < 0.01, "centred VIF does not match eda_stats_metrics.json"

    # ---- 8. World Bank peers
    wb_rows = wb.to_dict(orient="records")
    kaz = wb[wb["country_iso3"] == "KAZ"].iloc[0]

    # ---- 9. anomalies
    iso = ml["isolation_forest_anomalies"]
    anom = sorted(iso["by_city"], key=lambda r: -r["anom_pm25_mean"])

    payload = {
        "cities": cities,
        "heatmap": {"cities": city_order, "values": hm.values.tolist()},
        "diurnal": diurnal,
        "tz": tz,
        "scatter": scatter,
        "alm25": alm25,
        "vif": vifs,
        "coefs": [c for c in ols["coefficients"] if c["feature"] != "const"],
        "models": models,
        "features": ml["top_10_features"][:7],
        "cv": ml["expanding_window_cv"],
        "wb": wb_rows,
        "anom": anom,
        "regimes": clean["pollution_regime_hours"],
        "winterWind": {"Almaty": ht["almaty_vs_astana_winter"]["almaty_winter_wind_ms"],
                       "Astana": ht["almaty_vs_astana_winter"]["astana_winter_wind_ms"]},
        "winterPM": {"Almaty": ht["almaty_vs_astana_winter"]["almaty_winter_mean"],
                     "Astana": ht["almaty_vs_astana_winter"]["astana_winter_mean"]},
    }

    # ---- tokens (all static numbers on slides)
    hdd = ht["heating_vs_nonheating_pm25"]
    chi = ht["heating_vs_who_exceedance_chi2"]
    wk = ht["weekday_vs_weekend_pm25"]
    aa = ht["almaty_vs_astana_winter"]
    hgb, rdg, per = models["HistGradientBoosting_LogPM25"], models["Ridge_LogPM25"], models["Persistence_Baseline"]
    coef = {c["feature"]: c for c in ols["coefficients"]}
    regimes = clean["pollution_regime_hours"]
    days_max = max(cs[c]["days"] for c in city_order)

    T = {
        "raw_rows": n(audit["air_quality_raw"]["raw_rows"]),
        "wx_rows": n(audit["weather_raw"]["raw_rows"]),
        "city_rows": n(meta["Almaty"]["raw_rows"]),
        "n_cities": str(len(city_order)),
        "days_max": n(days_max),
        "merge_both": n(audit["merge_audit"]["both"]),
        "merge_left": n(audit["merge_audit"]["left_only"]),
        "merge_right": n(audit["merge_audit"]["right_only"]),
        "wb_records": n(audit["world_bank_raw"]["raw_records"]),
        "wb_missing": n(audit["world_bank_raw"]["missing_values_total"]),
        "wb_missing_pct": f(audit["world_bank_raw"]["missing_pct_total"], 2),
        "hourly_cols": n(audit["final_outputs"]["hourly_cols"]),
        "daily_rows": n(audit["final_outputs"]["daily_rows"]),
        "daily_cols": n(audit["final_outputs"]["daily_cols"]),
        "monthly_rows": n(audit["final_outputs"]["monthly_rows"]),
        "wb_panel_rows": n(audit["final_outputs"]["wb_panel_rows"]),
        "tz_rows": n(clean["kazakhstan_tz_shift_rows_utc6_to_utc5"]),
        "pm_fix": n(clean["pm25_gt_pm10_physical_violations_fixed"]),
        "partial_days": n(clean["partial_boundary_days_dropped_from_daily"]),
        "iqr_fence": f(clean["iqr_upper_fence_pm25_ugm3"], 2),
        "iqr_kept": n(clean["iqr_outlier_hours_retained_as_real_smog"]),
        "reg_bg": n(regimes["Background / Moderate"]),
        "reg_smog": n(regimes["Combustion Smog"]),
        "reg_dust": n(regimes["Dust Event"]),
        "reg_bg_raw": str(int(regimes["Background / Moderate"])),
        "reg_smog_raw": str(int(regimes["Combustion Smog"])),
        "reg_dust_raw": str(int(regimes["Dust Event"])),
        "alm_who": f(cs["Almaty"]["pct_over_who15"], 1),
        "ast_who": f(cs["Astana"]["pct_over_who15"], 1),
        "alm_sev": f(cs["Almaty"]["pct_severe35"], 2),
        "alm_mean": f(cs["Almaty"]["pm25_mean"], 2),
        "alm_win": f(aa["almaty_winter_mean"], 2),
        "ast_win": f(aa["astana_winter_mean"], 2),
        "win_gap": f(aa["almaty_winter_mean"] / aa["astana_winter_mean"], 1),
        "alm_wind": f(aa["almaty_winter_wind_ms"], 2),
        "ast_wind": f(aa["astana_winter_wind_ms"], 2),
        "aa_p": p_fmt(aa["mann_whitney_p"]),
        "alm_ratio": f(piv["Almaty"]["Winter_to_Summer_Ratio"], 2),
        "ast_ratio": f(piv["Astana"]["Winter_to_Summer_Ratio"], 2),
        "shy_ratio": f(piv["Shymkent"]["Winter_to_Summer_Ratio"], 2),
        "kw_h": f(ht["city_differences_kruskal"]["H_stat"], 2),
        "wk_day": f(wk["weekday_mean"], 2),
        "wk_end": f(wk["weekend_mean"], 2),
        "wk_p": f(wk["mann_whitney_p"], 3),
        "alm_so2": f(cs["Almaty"]["so2_mean"], 2),
        "ast_so2": f(cs["Astana"]["so2_mean"], 2),
        "so2_x": f(cs["Almaty"]["so2_mean"] / cs["Astana"]["so2_mean"], 1),
        "heat_mean": f(hdd["heating_mean"], 2),
        "nonheat_mean": f(hdd["nonheating_mean"], 2),
        "heat_fold": f(hdd["fold_change_mean"], 2),
        "welch_p": p_fmt(hdd["welch_p"]),
        "mw_p": p_fmt(hdd["mann_whitney_p"]),
        "cohen_d": f(hdd["cohens_d"], 3),
        "chi_heat": f(chi["heating_exceed_pct"], 1),
        "chi_non": f(chi["nonheating_exceed_pct"], 1),
        "chi_v": f(chi["cramers_v"], 3),
        "sp_wind": f(eda["spearman_with_pm25"]["wind_speed_ms"], 3),
        "sp_calm": f(eda["spearman_with_pm25"]["calm_hours"], 3),
        "vif_raw": f(vif_raw_max, 2),
        "vif_raw_feat": vif_raw_top["feature"],
        "vif_cent": f(vif_cent_max, 2),
        "dw": f(ols["durbin_watson"], 3),
        "bp": f(ols["breusch_pagan_lm"], 2),
        "bp_p": p_fmt(ols["breusch_pagan_p"]),
        "jb": f(ols["jarque_bera_stat"], 2),
        "adj_r2": f(ols["adj_r2"], 3),
        "ols_n": n(ols["n_obs"]),
        "c_wind": f(coef["wind_speed_ms"]["coef"], 4),
        "c_heat": f(coef["is_heating_season"]["coef"], 4),
        "c_alm": f(coef["city_Almaty"]["coef"], 4),
        "c_alm_x": f(np.exp(coef["city_Almaty"]["coef"]), 2),
        "c_wknd_p": f(coef["is_weekend"]["p_value"], 3),
        "train_years": ml["split"]["train_years"].replace("-", "–"),
        "test_year": ml["split"]["test_year"],
        "train_rows": n(ml["split"]["train_rows"]),
        "test_rows": n(ml["split"]["test_rows"]),
        "mae_per": f(per["mae"], 3), "mae_rdg": f(rdg["mae"], 3), "mae_hgb": f(hgb["mae"], 3),
        "r2_per": f(per["r2"], 3), "r2_rdg": f(rdg["r2"], 3), "r2_hgb": f(hgb["r2"], 3),
        "auc_hgb": f(hgb["alert35_roc_auc"], 3),
        "mae_cut": f(ml["mae_reduction_hgb_vs_persistence_pct"], 1),
        "rmse_cut": f(ml["rmse_reduction_hgb_vs_persistence_pct"], 1),
        "alm_recall": f(ref["alert35_recall"] * 100, 1),
        "alm_prec": f(ref["alert35_precision"] * 100, 1),
        "alm_f1": f(ref["alert35_f1"], 3),
        "alm_auc": f(ref["alert35_roc_auc"], 3),
        "r28_recall": f(s28["recall"] * 100, 1),
        "r28_prec": f(s28["precision"] * 100, 1),
        "r28_tp": n(s28["tp"]), "r28_fn": n(s28["fn"]), "r35_fn": n(s35["fn"]),
        "events25": n(s35["tp"] + s35["fn"]),
        "anom_total": n(iso["total_smog_anomaly_days"]),
        "anom_heat": f(iso["pct_in_heating_season"], 1),
        "tail_n": n(ml["validity_audit"]["extreme_days_gt50_count"]),
        "tail_bias": f(ml["validity_audit"]["extreme_days_mean_bias_ugm3"], 2),
        "tail_bias1": f(ml["validity_audit"]["extreme_days_mean_bias_ugm3"], 1),
        "norm_bias": f(ml["validity_audit"]["normal_days_mean_bias_ugm3"], 2),
        "kaz_coal": f(kaz["coal_electricity_pct"], 2),
        "kaz_coal_y": str(int(kaz["coal_electricity_pct_year"])),
        "kaz_pm": f(kaz["pm25_annual_exposure_ugm3"], 1),
        "kaz_pm_y": str(int(kaz["pm25_annual_exposure_ugm3_year"])),
        "kaz_ren": f(kaz["renewable_energy_pct"], 1),
        "kaz_ren_y": str(int(kaz["renewable_energy_pct_year"])),
        "kaz_gdp": n(kaz["gdp_per_capita_usd"]),
    }
    # ---- extra tokens for the story deck
    import base64, io
    from PIL import Image
    def img_uri(path, max_w=1600):
        im = Image.open(path).convert("RGB")
        if im.width > max_w:
            im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=86, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    wk_max = max(wk["weekday_mean"], wk["weekend_mean"])
    alm_heat_so2 = daily[(daily["city"] == "Almaty") & (daily["is_heating_season"] == 1)]["so2_mean"].mean()
    T.update({
        "alm_ast_x": f(cs["Almaty"]["pm25_mean"] / cs["Astana"]["pm25_mean"], 1),
        "chi_stat": f(chi["chi2_stat"], 2),
        "wk_day_h": f(wk["weekday_mean"] / wk_max * 100, 2),
        "wk_end_h": f(wk["weekend_mean"] / wk_max * 100, 2),
        "ukg_mean": f(cs["Ust-Kamenogorsk"]["pm25_mean"], 2),
        "alm_so2_heat": f(alm_heat_so2, 1),
        "alm_wind_all": f(cs["Almaty"]["wind_ms_mean"], 2),
        "img_d1": img_uri(ROOT / "figures" / "tableau_dashboard1_executive_overview.png"),
        "img_d2": img_uri(ROOT / "figures" / "tableau_dashboard2_alert_simulator_map.png"),
        "vid_demo": "data:video/mp4;base64," + base64.b64encode((ROOT / "dashboard" / "kz_winter_smog_tableau_demo.mp4").read_bytes()).decode(),
    })
    for c in city_order:
        T[f"anom_{c}"] = n(next(r["anomaly_days"] for r in iso["by_city"] if r["city"] == c))

    html = TEMPLATE
    payload_json = json.dumps(payload, separators=(",", ":"), allow_nan=False)
    build_id = hashlib.sha1((payload_json + TEMPLATE).encode()).hexdigest()[:10]

    def sub(m):
        k = m.group(1)
        if k not in T:
            raise KeyError(f"Unresolved token {{{{{k}}}}} in template")
        return str(T[k])

    html = re.sub(r"\{\{(\w+)\}\}", sub, html)
    html = html.replace("__PAYLOAD__", payload_json).replace("__BUILD__", build_id)
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB, build {build_id})")
    print(f"  raw-pressure max VIF = {vif_raw_max:.2f} ({vif_raw_top['feature']}) -> centred {vif_cent_max:.2f}")
    print(f"  Almaty 2025 alert @35: recall {s35['recall']:.3f} precision {s35['precision']:.3f} | @28: recall {s28['recall']:.3f}")


TEMPLATE = (Path(__file__).with_name("09_presentation_template.html")).read_text(encoding="utf-8")

if __name__ == "__main__":
    main()
