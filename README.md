# The Winter Smog Trap: Weather, Coal Heating, and Urban PM2.5 Across Kazakhstan (2023–2025)

**CSS 330 Final Project — From Raw Data to Data Story**  
**Author:** Tukhtakhunov Amir (Solo Project)  
**Repository:** https://github.com/stritphatographir/kz-winter-smog-css330  
**Target Audience:** Municipal Ecology & Public Health Planners (Almaty & Astana Akimats)

---

## Executive Summary

Every winter, Almaty and southern Kazakhstan experience severe fine-particulate (PM2.5) air pollution. By integrating **157,824 raw hourly records** across **6 major Kazakhstan cities** (Almaty, Astana, Shymkent, Karaganda, Ust-Kamenogorsk, Aktobe) from **3 live open-source APIs** (2023–2025), this project quantifies the physical and human drivers of winter smog and delivers a 24-hour early-warning forecasting system:

- **Massive Spatial Inequality:** Almaty exceeds the WHO 24-hour PM2.5 guideline (`15 µg/m³`) on **69.9% of all days** (winter mean **35.39 µg/m³**, `2.47×` summer), while colder Astana exceeds it on only **9.2%** (winter mean **8.18 µg/m³**).
- **Coal Heating + Basin Trap (Not Just Rush Hour):** Weekday vs. weekend PM2.5 is statistically indistinguishable (`12.26` vs. `12.32 µg/m³`, Mann-Whitney `p = 0.458`). Almaty's mean SO2 (`60.65 µg/m³`, `4.6×` Astana) surges after 18:00 local time under calm mountain-basin winds (`1.44 m/s` vs. Astana's `3.79 m/s`).
- **24-Hour ML Early-Warning System:** Trained strictly on 2023–2024 and tested on unseen 2025 (`n = 2,190` city-days), `HistGradientBoostingRegressor` reduces forecast MAE by **21.7%** vs. persistence (`2.90` vs. `3.70 µg/m³`, `R² = 0.810`, Severe-Smog `ROC-AUC = 0.980`; Almaty Recall = `75.0%`).
- **Unsupervised Smog Anomalies:** Per-city `IsolationForest` flags **174 extreme compound smog days**—**98.9%** occur during the official municipal heating season (Oct 15 – Apr 15).

---

## Data Sources & Licenses

All raw datasets were fetched live from public APIs and stored unmodified in `data/raw/`:

| # | Source | Scope | License |
| :-: | :--- | :--- | :--- |
| 1 | [Open-Meteo Air Quality API (Copernicus CAMS)](https://air-quality-api.open-meteo.com) | 157,824 hourly rows (PM2.5, PM10, SO2, NO2, CO, O3, Dust, eAQI) across 6 KZ cities, 2023–2025 | CC-BY 4.0 |
| 2 | [Open-Meteo Historical Weather Archive (ECMWF ERA5)](https://archive-api.open-meteo.com) | 157,824 hourly rows (temp, humidity, dew point, pressure, precip, snow, wind speed/dir, radiation, elevation) | CC-BY 4.0 |
| 3 | [World Bank Open Data API v2](https://api.worldbank.org/v2/) | Annual PM2.5 exposure, coal electricity share, urbanization, GDP/capita, renewables (KAZ + 5 peers, 2010–2025) | CC-BY 4.0 |

---

## Deliverables Map

| Rubric Deliverable | File Path |
| :--- | :--- |
| **Reproducible Pipeline** | `run_all.sh` runs `src/01_fetch_raw_data.py` → `src/10_build_tableau_cwtwb.py` (about 90 s; tested end-to-end) |
| **Executed Jupyter Notebook** | `notebooks/01_full_analysis_pipeline.ipynb` |
| **Tableau Dashboard (2 dashboards, filters, actions, slider)** | `dashboard/kz_winter_smog_dashboard.twbx` (data packaged inside), built by `src/10_build_tableau_cwtwb.py`; guide: `dashboard/TABLEAU_GUIDE.md` |
| **Interactive Web Dashboard (Demo)** | `dashboard/interactive_dashboard.html` |
| **Short Report (5 Pages, PDF + MD)** | `report/CSS330_Final_Report_Winter_Smog_Kazakhstan.pdf` |
| **Presentation Slides (PPTX + HTML)** | `slides/CSS330_Defence_Presentation.pptx` & `slides/CSS330_Interactive_Presentation.html` (live animated keynote) |
| **Defence Script & 18 Q&As** | `slides/DEFENCE_SCRIPT_AND_QA.md` |
| **Tableau build notes (fields, shelves, why)** | `dashboard/TABLEAU_BUILD_NOTES.md` |
| **Dashboard demo video (84 s, captions)** | `dashboard/kz_winter_smog_tableau_demo.mp4` |

### Tableau dashboards

![Dashboard 1 - Executive Overview](figures/tableau_dashboard1_executive_overview.png)

![Dashboard 2 - ML Alert Simulator & Map](figures/tableau_dashboard2_alert_simulator_map.png)

---

## How to Reproduce End-to-End

```bash
# Tested with Python 3.11
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
chmod +x run_all.sh
./run_all.sh
```
