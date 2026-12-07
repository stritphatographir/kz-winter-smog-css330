#!/usr/bin/env python3
"""
Step 2: Data Wrangling, Cleaning, Feature Engineering, and Multi-Source Integration.
Reads raw JSONs from data/raw/, audits every data-quality issue, applies documented
transformations, and exports clean hourly/daily/monthly datasets + Tableau Excel mart.
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)

# Kazakhstan unified its time zone to UTC+5 on 2024-03-01 00:00 (2024-02-29 18:00 UTC)
TZ_SHIFT_UTC = pd.Timestamp("2024-02-29 18:00:00", tz="UTC")
UTC6_PRE_SHIFT_CITIES = {"Almaty", "Astana", "Shymkent", "Karaganda", "Ust-Kamenogorsk"}


def load_open_meteo_json(path: Path, source_label: str) -> tuple[pd.DataFrame, dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    frames = []
    meta_records = []
    for city, payload in raw.items():
        meta = payload["meta"]
        api = payload["api_response"]
        df_c = pd.DataFrame(api["hourly"])
        df_c["city"] = city
        df_c["elevation_m"] = float(api.get("elevation", np.nan))
        frames.append(df_c)
        meta_records.append({
            **meta,
            "elevation_m": float(api.get("elevation", np.nan)),
            "grid_lat": api.get("latitude"),
            "grid_lon": api.get("longitude"),
            "raw_rows": len(df_c),
        })
    df = pd.concat(frames, ignore_index=True).rename(columns={"time": "timestamp_utc"})
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], utc=True)

    null_counts = {k: int(v) for k, v in df.isna().sum().items() if v > 0}
    dup_count = int(df.duplicated(subset=["city", "timestamp_utc"]).sum())

    audit = {
        "source": source_label,
        "raw_rows": int(len(df)),
        "raw_columns": list(df.columns),
        "duplicate_city_timestamp_rows": dup_count,
        "missing_values_by_column": null_counts,
        "city_metadata": meta_records,
    }
    return df, audit


def wrangle_world_bank(path: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for code, payload in raw.items():
        alias = payload["alias"]
        api_resp = payload["api_response"]
        records = api_resp[1] if isinstance(api_resp, list) and len(api_resp) > 1 and api_resp[1] else []
        for rec in records:
            rows.append({
                "country_iso3": rec["countryiso3code"],
                "country_name": rec["country"]["value"],
                "year": int(rec["date"]),
                "indicator_code": code,
                "indicator_alias": alias,
                "value": rec["value"],
            })
    wb_long = pd.DataFrame(rows)
    total_cells = len(wb_long)
    missing_cells = int(wb_long["value"].isna().sum())
    missing_by_ind = {
        str(ind): {
            "missing": int(s.isna().sum()),
            "total": int(len(s)),
            "pct_missing": round(100 * float(s.isna().mean()), 1),
        }
        for ind, s in wb_long.groupby("indicator_alias")["value"]
    }

    # Pivot to clean country-year panel
    wb_wide = wb_long.pivot_table(
        index=["country_iso3", "country_name", "year"],
        columns="indicator_alias",
        values="value",
        aggfunc="first",
    ).reset_index()
    wb_wide.columns.name = None

    # Latest available non-null value per country & indicator (avoids fabricating recent missing years)
    latest_rows = []
    for (iso, cname), grp in wb_long.dropna(subset=["value"]).groupby(["country_iso3", "country_name"]):
        row = {"country_iso3": iso, "country_name": cname}
        for ind, igrp in grp.groupby("indicator_alias"):
            top = igrp.sort_values("year").iloc[-1]
            row[ind] = round(float(top["value"]), 2)
            row[f"{ind}_year"] = int(top["year"])
        latest_rows.append(row)
    wb_latest = pd.DataFrame(latest_rows).sort_values("country_iso3").reset_index(drop=True)

    audit = {
        "raw_records": int(total_cells),
        "missing_values_total": missing_cells,
        "missing_pct_total": round(100 * missing_cells / max(total_cells, 1), 2),
        "missing_by_indicator": missing_by_ind,
        "handling_strategy": (
            "Retained exact nulls in the country-year panel (no fabricated imputation for unpublished "
            "2023-2025 World Bank macro indicators) and built a provenance-tracked latest-available benchmark table."
        ),
    }
    return wb_wide, wb_latest, audit


def main():
    print("1. Loading raw JSON files...")
    aq_df, aq_audit = load_open_meteo_json(RAW_DIR / "open_meteo_air_quality_raw.json", "Open-Meteo Air Quality (CAMS)")
    wx_df, wx_audit = load_open_meteo_json(RAW_DIR / "open_meteo_weather_raw.json", "Open-Meteo Weather Archive (ERA5)")
    wb_wide, wb_latest, wb_audit = wrangle_world_bank(RAW_DIR / "world_bank_raw.json")

    # Drop duplicate elevation_m before merge
    wx_cols = [c for c in wx_df.columns if c != "elevation_m"]
    print("2. Merging Air Quality + Weather Archive on (city, timestamp_utc)...")
    merged = pd.merge(
        aq_df,
        wx_df[wx_cols],
        on=["city", "timestamp_utc"],
        how="outer",
        indicator=True,
    )
    merge_counts = merged["_merge"].value_counts().to_dict()
    merged = (
        merged[merged["_merge"] == "both"]
        .drop(columns=["_merge"])
        .sort_values(["city", "timestamp_utc"])
        .reset_index(drop=True)
    )

    # Attach city metadata
    city_meta = pd.DataFrame(aq_audit["city_metadata"])[
        ["city", "region", "lat", "lon", "population_m", "topography", "heating_fuel"]
    ]
    merged = merged.merge(city_meta, on="city", how="left")

    # 3. Physical consistency & missing value checks
    print("3. Auditing physical consistency, negatives, and missing values...")
    pollutant_cols = ["pm10", "pm2_5", "carbon_monoxide", "nitrogen_dioxide", "sulphur_dioxide", "ozone", "dust"]
    neg_counts = {col: int((merged[col] < 0).sum()) for col in pollutant_cols if (merged[col] < 0).any()}
    for col in pollutant_cols:
        merged[col] = merged[col].clip(lower=0.0)

    # Check PM2.5 > PM10 physical impossibility
    pm_violation_mask = merged["pm2_5"] > merged["pm10"]
    pm_violations = int(pm_violation_mask.sum())
    merged["pm_consistency_fixed"] = pm_violation_mask.astype(int)
    if pm_violations > 0:
        merged.loc[pm_violation_mask, "pm10"] = merged.loc[pm_violation_mask, "pm2_5"]

    # Interpolate any isolated hourly gaps (limit=3 hours) per city
    numeric_cols = pollutant_cols + [
        "european_aqi", "temperature_2m", "relative_humidity_2m", "dew_point_2m",
        "precipitation", "snowfall", "surface_pressure", "cloud_cover",
        "wind_speed_10m", "wind_direction_10m", "shortwave_radiation",
    ]
    pre_interp_nulls = int(merged[numeric_cols].isna().sum().sum())
    if pre_interp_nulls > 0:
        merged[numeric_cols] = merged.groupby("city")[numeric_cols].transform(
            lambda s: s.interpolate(method="linear", limit=3)
        )
    post_interp_nulls = int(merged[numeric_cols].isna().sum().sum())

    # 4. Historical Kazakhstan Local Timezone Unification (UTC+6 -> UTC+5 on 2024-03-01)
    print("4. Applying Kazakhstan historical timezone unification (UTC+6 -> UTC+5 on 2024-03-01)...")
    is_pre_shift_utc6 = (merged["city"].isin(UTC6_PRE_SHIFT_CITIES)) & (merged["timestamp_utc"] < TZ_SHIFT_UTC)
    offset_hours = np.where(is_pre_shift_utc6, 6, 5)
    merged["utc_offset_hours"] = offset_hours
    merged["timestamp_local"] = (
        merged["timestamp_utc"].dt.tz_localize(None) + pd.to_timedelta(offset_hours, unit="h")
    )
    merged["date_local"] = merged["timestamp_local"].dt.date
    merged["year"] = merged["timestamp_local"].dt.year
    merged["month"] = merged["timestamp_local"].dt.month
    merged["hour_local"] = merged["timestamp_local"].dt.hour
    merged["day_of_week"] = merged["timestamp_local"].dt.day_of_week
    merged["is_weekend"] = (merged["day_of_week"] >= 5).astype(int)

    season_map = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
                  6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"}
    merged["season"] = merged["month"].map(season_map)

    # Official Kazakhstan municipal heating season: Oct 15 to Apr 15
    md = merged["month"] * 100 + merged["timestamp_local"].dt.day
    merged["is_heating_season"] = ((md >= 1015) | (md <= 415)).astype(int)

    # 5. Domain Feature Engineering
    print("5. Engineering atmospheric & heating features...")
    merged["wind_speed_ms"] = merged["wind_speed_10m"] / 3.6
    wind_rad = np.deg2rad(merged["wind_direction_10m"])
    merged["wind_u_ms"] = -merged["wind_speed_ms"] * np.sin(wind_rad)
    merged["wind_v_ms"] = -merged["wind_speed_ms"] * np.cos(wind_rad)
    merged["is_calm_wind"] = (merged["wind_speed_ms"] < 2.0).astype(int)

    # Heating Degree Hours (base 18 C) & Dew-Point Depression (moisture/inversion proxy)
    merged["heating_degree_c"] = np.maximum(0.0, 18.0 - merged["temperature_2m"])
    merged["dew_point_depression_c"] = merged["temperature_2m"] - merged["dew_point_2m"]

    # Pollutant Source Ratios
    merged["pm_fine_ratio"] = merged["pm2_5"] / merged["pm10"].clip(lower=0.5)
    merged["so2_no2_ratio"] = merged["sulphur_dioxide"] / merged["nitrogen_dioxide"].clip(lower=1.0)

    # Outlier / Regime Classification (never silently drop real smog crises!)
    # Distinguish Natural Dust Storms vs Combustion Smog vs Normal
    is_dust_storm = (merged["dust"] >= 50.0) | ((merged["pm10"] >= 60.0) & (merged["pm_fine_ratio"] < 0.35))
    is_severe_smog = (merged["pm2_5"] >= 35.0) & (~is_dust_storm)
    merged["pollution_regime"] = np.select(
        [is_dust_storm, is_severe_smog],
        ["Dust Event", "Combustion Smog", ],
        default="Background / Moderate",
    )
    regime_counts = merged["pollution_regime"].value_counts().to_dict()

    # Outlier audit via IQR (for documentation only — retained because extreme winter smog IS the story!)
    q1, q3 = merged["pm2_5"].quantile([0.25, 0.75])
    iqr_upper = float(q3 + 1.5 * (q3 - q1))
    iqr_outliers = int((merged["pm2_5"] > iqr_upper).sum())

    # 6. Build Daily Aggregated Panel (for Tableau, Statistical Tests & 24h Forecasting)
    print("6. Aggregating to daily city panel (respecting circular wind vectors)...")
    daily = merged.groupby(["city", "region", "topography", "heating_fuel", "lat", "lon", "elevation_m", "population_m", "date_local"], as_index=False).agg(
        pm2_5_mean=("pm2_5", "mean"),
        pm2_5_max=("pm2_5", "max"),
        pm10_mean=("pm10", "mean"),
        so2_mean=("sulphur_dioxide", "mean"),
        no2_mean=("nitrogen_dioxide", "mean"),
        co_mean=("carbon_monoxide", "mean"),
        o3_mean=("ozone", "mean"),
        dust_mean=("dust", "mean"),
        eaqi_mean=("european_aqi", "mean"),
        temp_mean_c=("temperature_2m", "mean"),
        temp_min_c=("temperature_2m", "min"),
        temp_max_c=("temperature_2m", "max"),
        rh_mean_pct=("relative_humidity_2m", "mean"),
        dew_dep_mean_c=("dew_point_depression_c", "mean"),
        pressure_mean_hpa=("surface_pressure", "mean"),
        precip_sum_mm=("precipitation", "sum"),
        snowfall_sum_cm=("snowfall", "sum"),
        cloud_mean_pct=("cloud_cover", "mean"),
        radiation_mean_wm2=("shortwave_radiation", "mean"),
        wind_speed_ms=("wind_speed_ms", "mean"),
        wind_u_mean=("wind_u_ms", "mean"),
        wind_v_mean=("wind_v_ms", "mean"),
        calm_hours=("is_calm_wind", "sum"),
        hdd_18c=("heating_degree_c", "mean"),
        pm_fine_ratio=("pm_fine_ratio", "mean"),
        so2_no2_ratio=("so2_no2_ratio", "mean"),
        is_heating_season=("is_heating_season", "max"),
        is_weekend=("is_weekend", "max"),
        dust_hours=("pollution_regime", lambda s: int((s == "Dust Event").sum())),
        smog_hours=("pollution_regime", lambda s: int((s == "Combustion Smog").sum())),
        hours_in_day=("pm2_5", "count"),
    )

    # Drop partial boundary days (<24 hours caused by UTC -> UTC+5/+6 shift on 2023-01-01 / 2026-01-01)
    partial_days_dropped = int((daily["hours_in_day"] < 24).sum())
    daily = daily[daily["hours_in_day"] == 24].copy()

    daily["date"] = pd.to_datetime(daily["date_local"])
    daily["year"] = daily["date"].dt.year
    daily["month"] = daily["date"].dt.month
    daily["year_month"] = daily["date"].dt.strftime("%Y-%m")
    daily["day_of_week"] = daily["date"].dt.day_of_week
    daily["season"] = daily["month"].map(season_map)

    # Reconstruct true vector-averaged wind direction (0-360 deg)
    daily["wind_vec_speed_ms"] = np.hypot(daily["wind_u_mean"], daily["wind_v_mean"])
    daily["wind_vec_dir_deg"] = (np.rad2deg(np.arctan2(-daily["wind_u_mean"], -daily["wind_v_mean"])) + 360) % 360

    # WHO 2021 Daily PM2.5 Threshold Flags
    daily["exceeds_who_15"] = (daily["pm2_5_mean"] > 15.0).astype(int)
    daily["exceeds_severe_35"] = (daily["pm2_5_mean"] > 35.0).astype(int)
    daily["exceeds_hazardous_75"] = (daily["pm2_5_mean"] > 75.0).astype(int)
    daily["who_category"] = pd.cut(
        daily["pm2_5_mean"],
        bins=[-0.01, 15.0, 35.0, 55.0, 75.0, 1000.0],
        labels=["Good (<=15)", "Moderate (15-35)", "Unhealthy-SG (35-55)", "Unhealthy (55-75)", "Hazardous (>75)"],
    )

    # Monthly City Summary
    monthly = daily.groupby(["city", "region", "topography", "year", "month", "year_month", "season"], as_index=False).agg(
        pm2_5_mean=("pm2_5_mean", "mean"),
        pm2_5_median=("pm2_5_mean", "median"),
        pm2_5_p90=("pm2_5_mean", lambda s: np.percentile(s, 90)),
        pm10_mean=("pm10_mean", "mean"),
        so2_mean=("so2_mean", "mean"),
        no2_mean=("no2_mean", "mean"),
        temp_mean_c=("temp_mean_c", "mean"),
        wind_speed_ms=("wind_speed_ms", "mean"),
        hdd_18c=("hdd_18c", "mean"),
        days_over_who_15=("exceeds_who_15", "sum"),
        days_severe_35=("exceeds_severe_35", "sum"),
        total_days=("pm2_5_mean", "count"),
    )
    monthly["pct_days_over_who"] = (100 * monthly["days_over_who_15"] / monthly["total_days"]).round(1)

    # Save cleaned datasets
    print("7. Exporting cleaned CSVs, Tableau Excel mart, and wrangling audit log...")
    merged.to_csv(PROC_DIR / "kz_air_quality_hourly_clean.csv", index=False)
    daily.to_csv(PROC_DIR / "kz_air_quality_daily_clean.csv", index=False)
    monthly.to_csv(PROC_DIR / "kz_city_monthly_summary.csv", index=False)
    wb_wide.to_csv(PROC_DIR / "world_bank_kazakhstan_clean.csv", index=False)
    wb_latest.to_csv(PROC_DIR / "world_bank_peer_latest.csv", index=False)

    # Multi-sheet Excel mart for Tableau Desktop / Public
    with pd.ExcelWriter(PROC_DIR / "kz_smog_tableau_mart.xlsx", engine="openpyxl") as writer:
        daily.to_excel(writer, sheet_name="Daily_Air_Quality", index=False)
        monthly.to_excel(writer, sheet_name="Monthly_Summary", index=False)
        city_meta.to_excel(writer, sheet_name="City_Metadata", index=False)
        wb_latest.to_excel(writer, sheet_name="World_Bank_Peers", index=False)

    audit_log = {
        "air_quality_raw": aq_audit,
        "weather_raw": wx_audit,
        "world_bank_raw": wb_audit,
        "merge_audit": {str(k): int(v) for k, v in merge_counts.items()},
        "cleaning_actions": {
            "negative_concentrations_clipped": neg_counts,
            "pm25_gt_pm10_physical_violations_fixed": pm_violations,
            "missing_values_before_interpolation": pre_interp_nulls,
            "missing_values_after_interpolation": post_interp_nulls,
            "kazakhstan_tz_shift_rows_utc6_to_utc5": int(is_pre_shift_utc6.sum()),
            "partial_boundary_days_dropped_from_daily": partial_days_dropped,
            "iqr_upper_fence_pm25_ugm3": round(iqr_upper, 2),
            "iqr_outlier_hours_retained_as_real_smog": iqr_outliers,
            "pollution_regime_hours": {str(k): int(v) for k, v in regime_counts.items()},
        },
        "final_outputs": {
            "hourly_rows": int(len(merged)),
            "hourly_cols": int(merged.shape[1]),
            "daily_rows": int(len(daily)),
            "daily_cols": int(daily.shape[1]),
            "monthly_rows": int(len(monthly)),
            "wb_panel_rows": int(len(wb_wide)),
        },
    }
    (PROC_DIR / "wrangling_audit_log.json").write_text(json.dumps(audit_log, indent=2), encoding="utf-8")

    print("\n--- WRANGLING SUMMARY ---")
    print(f"Hourly merged rows: {len(merged):,} x {merged.shape[1]} cols")
    print(f"Daily complete rows: {len(daily):,} x {daily.shape[1]} cols (dropped {partial_days_dropped} partial TZ-boundary days)")
    print(f"PM2.5 > PM10 violations fixed: {pm_violations:,}")
    print(f"TZ-shifted rows (pre-2024-03-01 UTC+6): {int(is_pre_shift_utc6.sum()):,}")
    print(f"World Bank raw missing cells: {wb_audit['missing_values_total']} / {wb_audit['raw_records']} ({wb_audit['missing_pct_total']}%)")
    print("Regime breakdown:", regime_counts)


if __name__ == "__main__":
    main()
