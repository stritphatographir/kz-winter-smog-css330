#!/usr/bin/env python3
"""
Step 1: Fetch raw, uncleaned data from 3 open-source APIs.
Sources & Licenses:
  1. Open-Meteo Air Quality API (Copernicus CAMS) — CC-BY 4.0
  2. Open-Meteo Historical Weather Archive API (ECMWF ERA5) — CC-BY 4.0
  3. World Bank Open Data API v2 — CC-BY 4.0

Saves raw JSON responses unmodified into data/raw/ for full reproducibility.
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

CITIES = [
    {"city": "Almaty",          "region": "South-East", "lat": 43.2389, "lon": 76.8897, "population_m": 2.23, "topography": "Mountain Basin",  "heating_fuel": "Coal CHP + Private Coal/Gas"},
    {"city": "Astana",          "region": "North",      "lat": 51.1694, "lon": 71.4491, "population_m": 1.43, "topography": "Open Steppe",     "heating_fuel": "Coal CHP + Gas Conversion"},
    {"city": "Shymkent",        "region": "South",      "lat": 42.3417, "lon": 69.5901, "population_m": 1.22, "topography": "Semi-Arid Plain", "heating_fuel": "Natural Gas + Dust"},
    {"city": "Karaganda",       "region": "Central",    "lat": 49.8047, "lon": 73.1094, "population_m": 0.52, "topography": "Coal Basin Steppe","heating_fuel": "Heavy Coal CHP & Industry"},
    {"city": "Ust-Kamenogorsk", "region": "East",       "lat": 49.9483, "lon": 82.6289, "population_m": 0.35, "topography": "River Valley",    "heating_fuel": "Coal CHP + Metallurgy"},
    {"city": "Aktobe",          "region": "West",       "lat": 50.2839, "lon": 57.1670, "population_m": 0.56, "topography": "Western Steppe",  "heating_fuel": "Gas + Industrial"},
]

START_DATE = "2023-01-01"
END_DATE = "2025-12-31"

WB_COUNTRIES = ["KAZ", "UZB", "KGZ", "POL", "DEU", "NOR"]
WB_INDICATORS = {
    "EN.ATM.PM25.MC.M3": "pm25_annual_exposure_ugm3",
    "EG.ELC.COAL.ZS":    "coal_electricity_pct",
    "SP.URB.TOTL.IN.ZS": "urban_population_pct",
    "NY.GDP.PCAP.CD":    "gdp_per_capita_usd",
    "EG.FEC.RNEW.ZS":    "renewable_energy_pct",
}


def fetch_with_retry(url: str, params: dict, max_retries: int = 3) -> dict | list:
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(url, params=params, timeout=45)
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            if attempt == max_retries:
                raise
            print(f"  [retry {attempt}/{max_retries}] {exc}")
            time.sleep(2 * attempt)


def fetch_air_quality() -> dict:
    url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    hourly_vars = "pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone,dust,european_aqi"
    results = {}
    for c in CITIES:
        print(f"Fetching Air Quality (UTC): {c['city']} ({START_DATE} to {END_DATE})...")
        params = {
            "latitude": c["lat"],
            "longitude": c["lon"],
            "start_date": START_DATE,
            "end_date": END_DATE,
            "hourly": hourly_vars,
            "timezone": "GMT",
        }
        data = fetch_with_retry(url, params)
        results[c["city"]] = {"meta": c, "api_response": data}
        time.sleep(0.3)
    out_path = RAW_DIR / "open_meteo_air_quality_raw.json"
    out_path.write_text(json.dumps(results), encoding="utf-8")
    print(f"Saved {out_path} ({out_path.stat().st_size / 1e6:.2f} MB)")
    return results


def fetch_weather() -> dict:
    url = "https://archive-api.open-meteo.com/v1/archive"
    hourly_vars = (
        "temperature_2m,relative_humidity_2m,dew_point_2m,precipitation,"
        "snowfall,surface_pressure,cloud_cover,wind_speed_10m,"
        "wind_direction_10m,shortwave_radiation"
    )
    results = {}
    for c in CITIES:
        print(f"Fetching ERA5 Weather (UTC): {c['city']} ({START_DATE} to {END_DATE})...")
        params = {
            "latitude": c["lat"],
            "longitude": c["lon"],
            "start_date": START_DATE,
            "end_date": END_DATE,
            "hourly": hourly_vars,
            "timezone": "GMT",
        }
        data = fetch_with_retry(url, params)
        results[c["city"]] = {"meta": c, "api_response": data}
        time.sleep(0.3)
    out_path = RAW_DIR / "open_meteo_weather_raw.json"
    out_path.write_text(json.dumps(results), encoding="utf-8")
    print(f"Saved {out_path} ({out_path.stat().st_size / 1e6:.2f} MB)")
    return results


def fetch_world_bank() -> dict:
    countries_str = ";".join(WB_COUNTRIES)
    results = {}
    for code, alias in WB_INDICATORS.items():
        print(f"Fetching World Bank indicator: {code} ({alias})...")
        url = f"https://api.worldbank.org/v2/country/{countries_str}/indicator/{code}"
        params = {"format": "json", "date": "2010:2025", "per_page": 500}
        data = fetch_with_retry(url, params)
        results[code] = {"alias": alias, "api_response": data}
        time.sleep(0.2)
    out_path = RAW_DIR / "world_bank_raw.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved {out_path} ({out_path.stat().st_size / 1e3:.1f} KB)")
    return results


def main():
    aq = fetch_air_quality()
    wx = fetch_weather()
    wb = fetch_world_bank()

    manifest = {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "date_range": {"start": START_DATE, "end": END_DATE},
        "cities": [c["city"] for c in CITIES],
        "sources": [
            {
                "name": "Open-Meteo Air Quality API (Copernicus CAMS)",
                "url": "https://air-quality-api.open-meteo.com/v1/air-quality",
                "license": "CC-BY 4.0",
                "records_per_city": {k: len(v["api_response"]["hourly"]["time"]) for k, v in aq.items()},
            },
            {
                "name": "Open-Meteo Historical Weather Archive API (ECMWF ERA5)",
                "url": "https://archive-api.open-meteo.com/v1/archive",
                "license": "CC-BY 4.0",
                "records_per_city": {k: len(v["api_response"]["hourly"]["time"]) for k, v in wx.items()},
            },
            {
                "name": "World Bank Open Data API v2",
                "url": "https://api.worldbank.org/v2/",
                "license": "CC-BY 4.0",
                "indicators": list(WB_INDICATORS.keys()),
                "countries": WB_COUNTRIES,
            },
        ],
    }
    (RAW_DIR / "fetch_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("\nAll 3 raw open-source APIs fetched successfully!")


if __name__ == "__main__":
    main()
