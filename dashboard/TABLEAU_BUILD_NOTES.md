# Tableau Workbook: How It Is Built and Why

Workbook: `dashboard/kz_winter_smog_dashboard.twbx` (Tableau packaged workbook, data inside).
Data source: `data/processed/kz_daily_with_ml_predictions.csv` (one row = one city-day, 6 cities, 2023-2025,
with the 24-hour forecast `pred_hgb` for the 2025 test year).

The workbook file is written by `src/10_build_tableau_cwtwb.py` (Python library `cwtwb`), so it rebuilds
with `./run_all.sh` together with the rest of the project. Every sheet uses only normal Tableau features, and
you can rebuild each sheet by hand in Tableau Desktop with the steps below. The defence must show that I
understand each choice, so each sheet lists the shelves and the reason.

## 1. Data source setup

| Field | Setting | Why |
|---|---|---|
| `year`, `month`, `day_of_week` | Dimension, discrete integer | Used as categories, not summed. |
| `month` | Aliases 1-12 shown as Jan-Dec | Readable labels, but the numeric order is kept (Dec is last, not alphabetical). |
| `lat`, `lon` | Geographic role Latitude / Longitude | Tableau draws the cities on a background map with the real coordinates. No guessing of city names (Ust-Kamenogorsk has several spellings). |
| `pm2_5_mean`, `so2_mean` | Number format 1 decimal | Same precision as the report. |
| `city` palette | Almaty #C2410C, Shymkent #D97706, Karaganda #64748B, Ust-Kamenogorsk #475569, Astana #1D4ED8, Aktobe #0F766E | Same colours as the slides and report, so the audience sees one system. |

## 2. Calculated fields

| Name | Formula | Purpose |
|---|---|---|
| WHO Exceedance Rate (%) | `100 * AVG([exceeds_who_15])` | Share of days above the WHO 24h guideline (15 µg/m³). `exceeds_who_15` is 0/1, so the average is a rate. |
| Severe Smog Rate (%) | `100 * AVG([exceeds_severe_35])` | Same for the severe level (35 µg/m³). |
| Heating Season Label | `IF [is_heating_season] = 1 THEN "Heating season (15 Oct-15 Apr)" ELSE "Non-heating season" END` | Official Kazakhstan heating period, used to colour the SO2 bars. |
| Actual PM2.5 | `IF [year] = 2025 THEN [pm2_5_mean] END` | Actual values only for the held-out test year. |
| 24h Forecast PM2.5 | `IF [year] = 2025 THEN [pred_hgb] END` | Model forecast, only defined for 2025 (no training-year predictions are shown). |
| Alert Threshold (ug/m3) | Parameter, real, range 20-40, step 1, default 28 | The planner's decision variable. |
| Alert Recall (%) | `100 * SUM(IF [year]=2025 AND [pm2_5_mean]>35 AND [pred_hgb]>=[Alert Threshold] THEN 1 ELSE 0 END) / SUM(IF [year]=2025 AND [pm2_5_mean]>35 THEN 1 ELSE 0 END)` | Of all real severe days, how many got an alert. |
| Alert Precision (%) | same numerator `/ SUM(IF [year]=2025 AND [pred_hgb]>=[Alert Threshold] THEN 1 ELSE 0 END)` | Of all alerts, how many were real severe days. |
| Alerts Issued (days) | `SUM(IF [year]=2025 AND [pred_hgb]>=[Alert Threshold] THEN 1 ELSE 0 END)` | Cost side: how often the city would warn the public. |
| Alert Threshold Line | `[Alert Threshold]` | Value for the dashed reference line, so the line moves with the slider. |
| Alert Outcome | `IF [year]=2025 THEN (IF [pm2_5_mean]>35 AND [pred_hgb]>=[Alert Threshold] THEN "Caught (alert on a severe day)" ELSEIF [pm2_5_mean]>35 THEN "Missed severe day" ELSEIF [pred_hgb]>=[Alert Threshold] THEN "False alarm" END) END` | Labels each 2025 city-day as a confusion-matrix cell (true negatives stay empty). |
| Outcome Days | `IF [year]=2025 AND ([pm2_5_mean]>35 OR [pred_hgb]>=[Alert Threshold]) THEN 1 ELSE 0 END` | Counts the days for the outcome bars. |

Why the KPIs are row-level `IF` inside `SUM`: the alert rule is decided per city-day, then counted. If I
aggregated first (for example `AVG(pred_hgb) >= threshold`) I would test the average day, which is wrong.

## 3. Sheets (shelves and reasons)

| Sheet | Columns | Rows | Marks | Why this chart |
|---|---|---|---|---|
| KPI - Mean PM2.5 / WHO % / SO2 / Wind | - | - | Text: caption + big number + unit | One number per question; they react to every filter. |
| City PM2.5 & WHO Burden | AVG(PM2.5) | city (sorted desc.) | Bar, colour = city, label = value | Ranking question (RQ1): a sorted bar is the easiest to compare. |
| Monthly Winter Smog Wall | month (Jan-Dec) | city | Square, colour = AVG(PM2.5) (orange sequential), label = value | City x month pivot table as a heatmap: shows the Nov-Feb wall (RQ2). |
| Wind Shield vs Basin Trap | AVG(wind) | AVG(PM2.5) | Circle, detail = day, colour = city | One dot per city-day: high PM2.5 only happens at low wind (RQ4). |
| Heating Season Coal SO2 | AVG(SO2) | city, Heating Season Label (header hidden) | Bar, colour = season | Side-by-side bars show the SO2 jump in the heating season = coal signal (RQ3). |
| 24h ML Forecast vs Actual | DAY(date), filter year = 2025 | AVG(Actual), AVG(Forecast), dual axis, synchronized | Two lines + dashed reference line = threshold | Shows forecast quality on unseen data and where the alert line sits (RQ5). |
| Kazakhstan Air Quality Map | AVG(lon) | AVG(lat) | Circle on map, size and colour = AVG(PM2.5), label = city | Geography: Almaty and Shymkent (south, mountain/basin) vs. steppe cities. |
| Alert Outcomes by City | SUM(Outcome Days) | city | Stacked bar, colour = Alert Outcome (green/orange/grey) | Turns recall/precision into days per city that a planner understands. |
| KPI - Alert Recall / Precision / Alerts Issued | - | - | Text | Live result of the slider. |

## 4. Dashboards

**1. Executive Overview - Winter Smog Trap** (1400 x 900). Audience: Almaty & Astana Akimat planners.
- Title + one-sentence story with the key numbers (Almaty 2.6x Astana; 69.9% of days above WHO).
- Left panel: City and Season filters (shared by all sheets) + "how to read" note + data caveat (CAMS = model data).
- KPI row, then city bar + heatmap, then wind scatter + SO2 bars.
- Filter action: click a city bar, all other sheets and KPIs filter to that city. Click empty space to clear.

**2. ML Alert Simulator & Map**
- Title + decision sentence: lower threshold = more severe days caught, more false alarms.
- Left panel: threshold slider + City filter + note.
- KPI row (recall, precision, alert days), forecast chart with moving threshold line, map + outcome bars.
- Filter action: click a city on the map, forecast, outcomes and KPIs filter to it.

## 5. Check numbers (2025 test year)

| Selection | Threshold | Recall | Precision |
|---|---|---|---|
| Almaty only | 35 | 75.0% | 65.2% |
| Almaty only | 28 | 93.3% | 46.7% |
| All 6 cities | 35 | 65.4% | 68.7% |
| All 6 cities | 28 | 88.5% | 48.7% |

These match `data/processed/ml_advanced_metrics.json` and the report.

## 6. Likely defence questions

- **Why Tableau and not only Python charts?** Planners need to filter by city and try thresholds themselves; Python figures are static.
- **Why the threshold slider?** The model under-predicts extreme days (bias -18.6 µg/m³ above 50), so the alert threshold is a policy choice, not a model output. The slider shows the trade-off.
- **Why 28 as default?** At 28, Almaty recall is 93.3%: missing a severe day is worse for health than a false alarm.
- **Why lat/lon and not city geocoding?** Exact coordinates from the API; no risk that Tableau places a city wrong.
- **Why does the forecast line only show 2025?** 2025 is the held-out test year. Showing training years would hide over-fitting.
- **What does the dashboard not show?** Street-level pollution (CAMS grid is about 10-40 km) and causal effects.
- **How is it reproducible?** `./run_all.sh` rebuilds the CSV and the workbook; the `.twbx` contains the data.
