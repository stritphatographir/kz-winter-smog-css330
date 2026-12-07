# Tableau & Interactive Dashboard Guide (CSS 330)

## Main deliverable: Tableau packaged workbook
File: `dashboard/kz_winter_smog_dashboard.twbx` (data is packaged inside, so Tableau asks for no file).
It is built by `src/10_build_tableau_cwtwb.py` from `data/processed/kz_daily_with_ml_predictions.csv`.

Open it in **Tableau Desktop** or **Tableau Public** (free, Windows/macOS).

### Dashboard 1 - Executive Overview (Winter Smog Trap)
- Story caption for the audience (Almaty & Astana Akimat planners) under the title.
- 4 KPI tiles: mean PM2.5, % days above WHO 15 ug/m3, mean SO2, mean wind speed.
- 4 linked views: city PM2.5 bar (sorted, city colours), city x month heatmap (orange scale, Jan-Dec),
  wind vs PM2.5 scatter (one dot = one city-day), SO2 per city in heating season (orange) vs rest of year (blue).
- Filters: City and Season (drop-down cards, left panel).
- Action: click a city bar -> every other view and KPI filters to that city.

### Dashboard 2 - ML Alert Simulator & Map
- Decision caption for planners under the title.
- Slider parameter `Alert Threshold (ug/m3)` (20-40, default 28).
- 3 live KPI tiles: Recall, Precision, Alert days issued, for the 2025 held-out test year.
  With City = Almaty only: threshold 35 -> recall 75.0%, precision 65.2%; threshold 28 -> recall 93.3%, precision 46.7%.
  With all 6 cities: threshold 35 -> recall 65.4%, precision 68.7%; threshold 28 -> recall 88.5%, precision 48.7%.
- Daily 2025 actual PM2.5 vs. 24-hour HistGradientBoosting forecast (dual axis), with a dashed
  reference line at the alert threshold that moves with the slider.
- Map of the 6 cities on a Tableau basemap (lat/lon roles; size and colour = mean PM2.5).
  Click a city -> forecast, outcome bars and alert KPIs filter to it.
- Alert outcomes by city (2025 days): caught / missed severe day / false alarm. It changes with the slider.
- Screenshots of both dashboards: `figures/tableau_dashboard1_executive_overview.png`,
  `figures/tableau_dashboard2_alert_simulator_map.png`.

### Before you submit (5 minutes)
1. Open the `.twbx`, click both dashboard tabs, and check every view draws.
2. Optional: File -> Save to Tableau Public, and paste the public link into Moodle.
3. Record a 60-90 s screen video: Dashboard 1 (click Almaty, then Astana), Dashboard 2 (move the slider 35 -> 28).

## Backup: interactive HTML dashboard
`dashboard/interactive_dashboard.html` opens in any browser. It has 6 KPI cards, City/Season/Year filters,
and 5 linked views (forecast + anomalies, map, wind scatter, heatmap, World Bank benchmark).
Use it if Tableau is not available on the defence computer.
