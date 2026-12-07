#!/usr/bin/env python3
"""
Step 5: Build Interactive Multi-View Dashboard + Tableau Workbook (.twb) + Tableau Guide.
Outputs:
  1. dashboard/interactive_dashboard.html  (standalone interactive multi-view Plotly/JS dashboard)
  2. dashboard/kz_winter_smog_dashboard.twb (Tableau XML workbook linked to processed CSV)
  3. dashboard/TABLEAU_GUIDE.md            (exact steps to open/package as .twbx in Tableau)
"""

import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
DASH_DIR = ROOT / "dashboard"
DASH_DIR.mkdir(parents=True, exist_ok=True)


def build_interactive_html(daily: pd.DataFrame, wb_latest: pd.DataFrame):
    # Prepare compact JSON payload for client-side instant filtering across all 6 cities & seasons
    cols = [
        "city", "region", "topography", "lat", "lon", "population_m",
        "date", "year", "month", "season", "is_heating_season",
        "pm2_5_mean", "pm10_mean", "so2_mean", "no2_mean",
        "temp_mean_c", "wind_speed_ms", "hdd_18c",
        "exceeds_who_15", "exceeds_severe_35", "is_anomaly", "pred_hgb",
    ]
    d = daily[cols].copy()
    d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")
    for c in ["pm2_5_mean", "pm10_mean", "so2_mean", "no2_mean", "temp_mean_c", "wind_speed_ms", "hdd_18c", "pred_hgb"]:
        d[c] = d[c].round(2)

    records_json = d.to_json(orient="records")
    wb_json = wb_latest.to_json(orient="records")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>The Winter Smog Trap — Kazakhstan Air Quality Dashboard (2023–2025)</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
  :root {{
    --bg: #EEF2F5; --panel: #FFFFFF; --border: #C8D4E0;
    --text: #132230; --muted: #4E6071; --accent: #1D4ED8;
    --danger: #C2410C; --warn: #D97706; --good: #15803D;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: var(--bg); color: var(--text); padding: 20px; }}
  .container {{ max-width: 1440px; margin: 0 auto; }}
  header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; border-bottom: 2px solid var(--text); padding-bottom: 16px; margin-bottom: 20px; }}
  h1 {{ font-family: Georgia, serif; font-size: 1.65rem; letter-spacing: -0.02em; color: var(--text); }}
  .subtitle {{ color: var(--muted); font-size: 0.9rem; margin-top: 4px; }}
  .filters {{ display: flex; flex-wrap: wrap; gap: 12px; align-items: center; }}
  label {{ font-size: 0.8rem; color: var(--muted); font-weight: 600; display: flex; flex-direction: column; gap: 4px; }}
  select {{ background: var(--panel); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 8px 12px; font-size: 0.9rem; cursor: pointer; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 20px; }}
  .kpi {{ background: var(--panel); border: 1px solid var(--border); border-top: 3px solid var(--accent); border-radius: 12px; padding: 16px 18px; }}
  .kpi-label {{ font-size: 0.78rem; font-weight: 600; color: var(--muted); }}
  .kpi-val {{ font-family: Georgia, serif; font-size: 1.9rem; font-weight: 700; margin-top: 6px; font-variant-numeric: tabular-nums; }}
  .kpi-sub {{ font-size: 0.8rem; color: var(--muted); margin-top: 4px; }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(560px, 1fr)); gap: 16px; margin-bottom: 16px; }}
  .card {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }}
  .card-title {{ font-size: 0.98rem; font-weight: 700; margin-bottom: 8px; color: var(--text); }}
  .chart {{ width: 100%; height: 370px; }}
  .chart-wide {{ width: 100%; height: 390px; }}
  footer {{ margin-top: 20px; text-align: center; color: var(--muted); font-size: 0.8rem; border-top: 1px solid var(--border); padding-top: 14px; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1>The Winter Smog Trap: Kazakhstan Urban Air Quality (2023–2025)</h1>
      <div class="subtitle">CSS 330 Interactive Multi-View Dashboard · Sources: Open-Meteo CAMS &amp; ERA5 + World Bank (CC-BY 4.0)</div>
    </div>
    <div class="filters">
      <label>City
        <select id="cityFilter">
          <option value="ALL">All 6 Cities</option>
          <option value="Almaty">Almaty (Mountain Basin)</option>
          <option value="Shymkent">Shymkent (Semi-Arid Plain)</option>
          <option value="Karaganda">Karaganda (Coal Basin)</option>
          <option value="Ust-Kamenogorsk">Ust-Kamenogorsk (River Valley)</option>
          <option value="Astana">Astana (Open Steppe)</option>
          <option value="Aktobe">Aktobe (Western Steppe)</option>
        </select>
      </label>
      <label>Season
        <select id="seasonFilter">
          <option value="ALL">All Seasons</option>
          <option value="Winter">Winter (Dec–Feb)</option>
          <option value="Spring">Spring (Mar–May)</option>
          <option value="Summer">Summer (Jun–Aug)</option>
          <option value="Autumn">Autumn (Sep–Nov)</option>
        </select>
      </label>
      <label>Year
        <select id="yearFilter">
          <option value="ALL">2023–2025</option>
          <option value="2023">2023</option>
          <option value="2024">2024</option>
          <option value="2025">2025 (ML Test Year)</option>
        </select>
      </label>
    </div>
  </header>

  <section class="kpis">
    <div class="kpi"><div class="kpi-label">Mean Daily PM2.5</div><div class="kpi-val" id="kpiPm25" style="color:var(--accent)">—</div><div class="kpi-sub">WHO 24h limit: 15.0 µg/m³</div></div>
    <div class="kpi"><div class="kpi-label">Days &gt; WHO (15 µg/m³)</div><div class="kpi-val" id="kpiWho" style="color:var(--warn)">—</div><div class="kpi-sub" id="kpiWhoSub">—</div></div>
    <div class="kpi"><div class="kpi-label">Severe Smog Days (&gt;35)</div><div class="kpi-val" id="kpiSev" style="color:var(--danger)">—</div><div class="kpi-sub">Unhealthy threshold</div></div>
    <div class="kpi"><div class="kpi-label">Mean SO2 (Coal Proxy)</div><div class="kpi-val" id="kpiSo2">—</div><div class="kpi-sub">µg/m³ daily mean</div></div>
    <div class="kpi"><div class="kpi-label">Mean Wind Speed</div><div class="kpi-val" id="kpiWind" style="color:var(--good)">—</div><div class="kpi-sub">Calm trap &lt; 2.0 m/s</div></div>
    <div class="kpi"><div class="kpi-label">Smog Anomalies Flagged</div><div class="kpi-val" id="kpiAnom" style="color:#f472b6">—</div><div class="kpi-sub">Isolation Forest (3% contam.)</div></div>
  </section>

  <div class="card" style="margin-bottom:16px;">
    <div class="card-title">1. Daily PM2.5 Trajectory, 24-Hour ML Forecast (2025), and Isolation Forest Smog Anomalies</div>
    <div id="chartTimeSeries" class="chart-wide"></div>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">2. Kazakhstan Geospatial Air Quality Map (Size = PM2.5, Color = SO2)</div>
      <div id="chartMap" class="chart"></div>
    </div>
    <div class="card">
      <div class="card-title">3. The Wind Shield vs. Mountain Trap (Wind Speed vs. PM2.5)</div>
      <div id="chartWind" class="chart"></div>
    </div>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">4. Monthly Seasonality Wall (City × Month Mean PM2.5)</div>
      <div id="chartHeatmap" class="chart"></div>
    </div>
    <div class="card">
      <div class="card-title">5. World Bank Global Benchmark: Annual PM2.5 Exposure vs. Coal Share</div>
      <div id="chartWB" class="chart"></div>
    </div>
  </div>

  <footer>
    Built for CSS 330 Final Project · All numbers computed directly from Open-Meteo (CAMS/ERA5) &amp; World Bank Open Data APIs.
  </footer>
</div>

<script>
const DATA = {records_json};
const WB = {wb_json};

const DARK_LAYOUT = {{
  paper_bgcolor: 'rgba(0,0,0,0)',
  plot_bgcolor: '#F8FAFC',
  font: {{ color: '#132230', family: 'system-ui, sans-serif', size: 11 }},
  margin: {{ l: 52, r: 20, t: 24, b: 44 }},
  xaxis: {{ gridcolor: '#E2E8F0', zerolinecolor: '#CBD5E1' }},
  yaxis: {{ gridcolor: '#E2E8F0', zerolinecolor: '#CBD5E1' }},
}};

function mean(arr) {{ return arr.length ? arr.reduce((a,b) => a+b, 0) / arr.length : 0; }}

function render() {{
  const city = document.getElementById('cityFilter').value;
  const season = document.getElementById('seasonFilter').value;
  const year = document.getElementById('yearFilter').value;

  const filtered = DATA.filter(r =>
    (city === 'ALL' || r.city === city) &&
    (season === 'ALL' || r.season === season) &&
    (year === 'ALL' || String(r.year) === year)
  );

  // KPIs
  const pm25 = mean(filtered.map(r => r.pm2_5_mean));
  const whoDays = filtered.filter(r => r.exceeds_who_15 === 1).length;
  const sevDays = filtered.filter(r => r.exceeds_severe_35 === 1).length;
  const so2 = mean(filtered.map(r => r.so2_mean));
  const wind = mean(filtered.map(r => r.wind_speed_ms));
  const anoms = filtered.filter(r => r.is_anomaly === 1).length;

  document.getElementById('kpiPm25').textContent = pm25.toFixed(1) + ' µg/m³';
  document.getElementById('kpiWho').textContent = (filtered.length ? (100*whoDays/filtered.length).toFixed(1) : '0.0') + '%';
  document.getElementById('kpiWhoSub').textContent = whoDays + ' of ' + filtered.length + ' city-days';
  document.getElementById('kpiSev').textContent = (filtered.length ? (100*sevDays/filtered.length).toFixed(1) : '0.0') + '%';
  document.getElementById('kpiSo2').textContent = so2.toFixed(1) + ' µg/m³';
  document.getElementById('kpiWind').textContent = wind.toFixed(2) + ' m/s';
  document.getElementById('kpiAnom').textContent = anoms + ' days';

  // 1. Time Series (daily mean across selected cities)
  const byDate = {{}};
  filtered.forEach(r => {{
    if (!byDate[r.date]) byDate[r.date] = {{ pm: [], pred: [], anom: 0 }};
    byDate[r.date].pm.push(r.pm2_5_mean);
    if (r.pred_hgb !== null) byDate[r.date].pred.push(r.pred_hgb);
    if (r.is_anomaly === 1) byDate[r.date].anom = 1;
  }});
  const dates = Object.keys(byDate).sort();
  const actuals = dates.map(d => mean(byDate[d].pm));
  const preds = dates.map(d => byDate[d].pred.length ? mean(byDate[d].pred) : null);
  const anomDates = dates.filter(d => byDate[d].anom === 1);
  const anomVals = anomDates.map(d => mean(byDate[d].pm));

  Plotly.newPlot('chartTimeSeries', [
    {{ x: dates, y: actuals, mode: 'lines', name: 'Actual Daily PM2.5', line: {{ color: '#38bdf8', width: 1.8 }} }},
    {{ x: dates, y: preds, mode: 'lines', name: '24h HGB Forecast (2025)', line: {{ color: '#f59e0b', width: 1.6, dash: 'dot' }} }},
    {{ x: anomDates, y: anomVals, mode: 'markers', name: 'Isolation Forest Anomaly', marker: {{ color: '#ef4444', size: 7, line: {{ color: '#fff', width: 1 }} }} }},
  ], {{
    ...DARK_LAYOUT,
    xaxis: {{ ...DARK_LAYOUT.xaxis, type: 'date' }},
    yaxis: {{ ...DARK_LAYOUT.yaxis, title: 'PM2.5 (µg/m³)' }},
    shapes: [
      {{ type: 'line', xref: 'paper', x0: 0, x1: 1, y0: 15, y1: 15, line: {{ color: '#22c55e', width: 1.2, dash: 'dash' }} }},
      {{ type: 'line', xref: 'paper', x0: 0, x1: 1, y0: 35, y1: 35, line: {{ color: '#ef4444', width: 1.2, dash: 'dot' }} }},
    ],
    legend: {{ orientation: 'h', y: 1.12 }}
  }}, {{ responsive: true }});

  // 2. Map (aggregated per city from current season/year filter)
  const mapSubset = DATA.filter(r => (season === 'ALL' || r.season === season) && (year === 'ALL' || String(r.year) === year));
  const cityAgg = {{}};
  mapSubset.forEach(r => {{
    if (!cityAgg[r.city]) cityAgg[r.city] = {{ lat: r.lat, lon: r.lon, pm: [], so2: [], wind: [], topo: r.topography }};
    cityAgg[r.city].pm.push(r.pm2_5_mean);
    cityAgg[r.city].so2.push(r.so2_mean);
    cityAgg[r.city].wind.push(r.wind_speed_ms);
  }});
  const cNames = Object.keys(cityAgg);
  Plotly.newPlot('chartMap', [{{
    type: 'scattergeo',
    lat: cNames.map(c => cityAgg[c].lat),
    lon: cNames.map(c => cityAgg[c].lon),
    text: cNames,
    hovertext: cNames.map(c => `${{c}} (${{cityAgg[c].topo}})<br>PM2.5: ${{mean(cityAgg[c].pm).toFixed(1)}} µg/m³<br>SO2: ${{mean(cityAgg[c].so2).toFixed(1)}} µg/m³<br>Wind: ${{mean(cityAgg[c].wind).toFixed(2)}} m/s`),
    hoverinfo: 'text',
    mode: 'markers+text',
    textposition: 'top center',
    textfont: {{ color: '#132230', size: 11 }},
    marker: {{
      size: cNames.map(c => Math.max(14, mean(cityAgg[c].pm) * 1.45)),
      color: cNames.map(c => mean(cityAgg[c].so2)),
      colorscale: 'YlOrRd',
      reversescale: true,
      showscale: true,
      colorbar: {{ title: 'SO2 (µg/m³)', thickness: 12 }},
      line: {{ color: '#132230', width: 1.2 }}
    }}
  }}], {{
    paper_bgcolor: 'rgba(0,0,0,0)',
    font: {{ color: '#132230' }},
    margin: {{ l: 0, r: 0, t: 8, b: 0 }},
    geo: {{
      scope: 'asia',
      center: {{ lat: 47.5, lon: 70.0 }},
      projection: {{ scale: 3.4 }},
      bgcolor: '#EEF2F5',
      landcolor: '#FFFFFF',
      countrycolor: '#94A3B8',
      showcountries: true,
      showlakes: true,
      lakecolor: '#DCE4EC',
    }}
  }}, {{ responsive: true }});

  // 3. Wind vs PM2.5 Scatter
  const citiesInView = [...new Set(filtered.map(r => r.city))];
  const palette = {{ Almaty: '#ef4444', Shymkent: '#a855f7', Karaganda: '#f97316', 'Ust-Kamenogorsk': '#eab308', Astana: '#3b82f6', Aktobe: '#14b8a6' }};
  const scatterTraces = citiesInView.map(c => {{
    const rows = filtered.filter(r => r.city === c);
    return {{
      x: rows.map(r => r.wind_speed_ms),
      y: rows.map(r => r.pm2_5_mean),
      mode: 'markers',
      name: c,
      marker: {{ color: palette[c] || '#38bdf8', size: 5, opacity: 0.48 }}
    }};
  }});
  Plotly.newPlot('chartWind', scatterTraces, {{
    ...DARK_LAYOUT,
    xaxis: {{ ...DARK_LAYOUT.xaxis, type: 'linear', title: 'Daily Mean Wind Speed (m/s)' }},
    yaxis: {{ ...DARK_LAYOUT.yaxis, title: 'Daily Mean PM2.5 (µg/m³)' }},
    shapes: [{{ type: 'line', yref: 'paper', y0: 0, y1: 1, x0: 2.0, x1: 2.0, line: {{ color: '#f8fafc', width: 1.2, dash: 'dash' }} }}],
    legend: {{ orientation: 'h', y: 1.12 }}
  }}, {{ responsive: true }});

  // 4. Monthly Heatmap
  const months = [1,2,3,4,5,6,7,8,9,10,11,12];
  const mLabels = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const cOrder = ['Almaty','Shymkent','Karaganda','Ust-Kamenogorsk','Astana','Aktobe'];
  const z = cOrder.map(c => months.map(m => {{
    const vals = DATA.filter(r => r.city === c && r.month === m && (year === 'ALL' || String(r.year) === year)).map(r => r.pm2_5_mean);
    return vals.length ? Number(mean(vals).toFixed(1)) : null;
  }}));
  Plotly.newPlot('chartHeatmap', [{{
    type: 'heatmap', x: mLabels, y: cOrder, z: z,
    colorscale: 'YlOrRd', reversescale: true, text: z, texttemplate: '%{{text}}',
    textfont: {{ size: 11 }}, xgap: 2, ygap: 2,
    colorbar: {{ title: 'PM2.5 (µg/m³)', thickness: 12 }}
  }}], {{
    ...DARK_LAYOUT,
    margin: {{ l: 115, r: 20, t: 16, b: 36 }},
    xaxis: {{ ...DARK_LAYOUT.xaxis, type: 'category', title: 'Month' }},
    yaxis: {{ autorange: 'reversed' }}
  }}, {{ responsive: true }});

  // 5. World Bank Benchmark
  const wbSorted = [...WB].filter(r => r.pm25_annual_exposure_ugm3 != null).sort((a,b) => a.pm25_annual_exposure_ugm3 - b.pm25_annual_exposure_ugm3);
  Plotly.newPlot('chartWB', [{{
    type: 'bar',
    orientation: 'h',
    y: wbSorted.map(r => r.country_name),
    x: wbSorted.map(r => r.pm25_annual_exposure_ugm3),
    text: wbSorted.map(r => `${{r.pm25_annual_exposure_ugm3.toFixed(1)}} µg/m³`),
    textposition: 'outside',
    marker: {{ color: wbSorted.map(r => r.country_iso3 === 'KAZ' ? '#ef4444' : (['UZB','KGZ'].includes(r.country_iso3) ? '#f59e0b' : '#3b82f6')) }}
  }}], {{
    ...DARK_LAYOUT,
    margin: {{ l: 120, r: 50, t: 16, b: 44 }},
    xaxis: {{ ...DARK_LAYOUT.xaxis, type: 'linear', title: 'Annual Mean PM2.5 Exposure (µg/m³)', range: [0, 42] }},
    shapes: [{{ type: 'line', yref: 'paper', y0: 0, y1: 1, x0: 5, x1: 5, line: {{ color: '#22c55e', width: 1.5, dash: 'dash' }} }}]
  }}, {{ responsive: true }});
}}

['cityFilter','seasonFilter','yearFilter'].forEach(id => document.getElementById(id).addEventListener('change', render));
render();
</script>
</body>
</html>
"""
    out = DASH_DIR / "interactive_dashboard.html"
    out.write_text(html, encoding="utf-8")
    print(f"Saved {out} ({out.stat().st_size / 1e3:.1f} KB)")


def build_tableau_twb():
    # Valid Tableau 2024.x XML workbook pointing to ../data/processed/kz_daily_with_ml_predictions.csv
    twb_xml = """<?xml version='1.0' encoding='utf-8' ?>
<workbook source-build='2024.2.0 (20242.24.0613.1930)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <preferences>
    <preference name='ui.encoding.shelf.height' value='24' />
    <preference name='ui.shelf.height' value='26' />
  </preferences>
  <datasources>
    <datasource caption='Kazakhstan Daily Air Quality &amp; ML Forecasts' inline='true' name='federated.kz_smog' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='kz_daily_with_ml_predictions' name='textscan.kz_smog'>
            <connection class='textscan' directory='../data/processed' filename='kz_daily_with_ml_predictions.csv' password='' server='' />
          </named-connection>
        </named-connections>
        <relation connection='textscan.kz_smog' name='kz_daily_with_ml_predictions.csv' table='[kz_daily_with_ml_predictions#csv]' type='table'>
          <columns character-set='UTF-8' header='yes' locale='en_US' separator=','>
            <column datatype='string' name='city' ordinal='0' />
            <column datatype='string' name='region' ordinal='1' />
            <column datatype='string' name='topography' ordinal='2' />
            <column datatype='string' name='heating_fuel' ordinal='3' />
            <column datatype='real' name='lat' ordinal='4' />
            <column datatype='real' name='lon' ordinal='5' />
            <column datatype='real' name='elevation_m' ordinal='6' />
            <column datatype='real' name='population_m' ordinal='7' />
            <column datatype='date' name='date_local' ordinal='8' />
            <column datatype='real' name='pm2_5_mean' ordinal='9' />
            <column datatype='real' name='pm2_5_max' ordinal='10' />
            <column datatype='real' name='pm10_mean' ordinal='11' />
            <column datatype='real' name='so2_mean' ordinal='12' />
            <column datatype='real' name='no2_mean' ordinal='13' />
            <column datatype='real' name='co_mean' ordinal='14' />
            <column datatype='real' name='o3_mean' ordinal='15' />
            <column datatype='real' name='dust_mean' ordinal='16' />
            <column datatype='real' name='eaqi_mean' ordinal='17' />
            <column datatype='real' name='temp_mean_c' ordinal='18' />
            <column datatype='real' name='wind_speed_ms' ordinal='28' />
            <column datatype='real' name='hdd_18c' ordinal='32' />
            <column datatype='integer' name='is_heating_season' ordinal='35' />
            <column datatype='string' name='season' ordinal='45' />
            <column datatype='integer' name='exceeds_who_15' ordinal='48' />
            <column datatype='integer' name='exceeds_severe_35' ordinal='49' />
            <column datatype='integer' name='is_anomaly' ordinal='52' />
            <column datatype='real' name='pred_hgb' ordinal='54' />
          </columns>
        </relation>
      </connection>
      <column caption='WHO Exceedance Rate (%)' datatype='real' name='[Calc_WHO_Pct]' role='measure' type='quantitative'>
        <calculation class='tableau' formula='100 * AVG([exceeds_who_15])' />
      </column>
      <column caption='Severe Smog Rate (%)' datatype='real' name='[Calc_Severe_Pct]' role='measure' type='quantitative'>
        <calculation class='tableau' formula='100 * AVG([exceeds_severe_35])' />
      </column>
      <column caption='Latitude' datatype='real' name='[lat]' role='measure' semantic-role='[Geographical].[Latitude]' type='quantitative' />
      <column caption='Longitude' datatype='real' name='[lon]' role='measure' semantic-role='[Geographical].[Longitude]' type='quantitative' />
      <column caption='City' datatype='string' name='[city]' role='dimension' type='nominal' />
      <column caption='Season' datatype='string' name='[season]' role='dimension' type='nominal' />
      <column caption='Date' datatype='date' name='[date_local]' role='dimension' type='ordinal' />
      <column caption='Daily PM2.5 (µg/m³)' datatype='real' name='[pm2_5_mean]' role='measure' type='quantitative' />
      <column caption='Daily SO2 (µg/m³)' datatype='real' name='[so2_mean]' role='measure' type='quantitative' />
      <column caption='Wind Speed (m/s)' datatype='real' name='[wind_speed_ms]' role='measure' type='quantitative' />
      <column caption='24h ML Forecast PM2.5' datatype='real' name='[pred_hgb]' role='measure' type='quantitative' />
    </datasource>
  </datasources>
  <worksheets>
    <worksheet name='1. City PM2.5 &amp; WHO Burden'>
      <table>
        <view>
          <datasources><datasource caption='Kazakhstan Daily Air Quality &amp; ML Forecasts' name='federated.kz_smog' /></datasources>
          <datasource-dependencies datasource='federated.kz_smog'>
            <column datatype='string' name='[city]' role='dimension' type='nominal' />
            <column datatype='real' name='[pm2_5_mean]' role='measure' type='quantitative' />
            <column-instance column='[city]' derivation='None' name='[none:city:nk]' pivot='key' type='nominal' />
            <column-instance column='[pm2_5_mean]' derivation='Avg' name='[avg:pm2_5_mean:qk]' pivot='key' type='quantitative' />
          </datasource-dependencies>
          <aggregation value='true' />
        </view>
        <rows>[federated.kz_smog].[none:city:nk]</rows>
        <cols>[federated.kz_smog].[avg:pm2_5_mean:qk]</cols>
      </table>
    </worksheet>
    <worksheet name='2. Daily PM2.5 &amp; Forecast Trend'>
      <table>
        <view>
          <datasources><datasource caption='Kazakhstan Daily Air Quality &amp; ML Forecasts' name='federated.kz_smog' /></datasources>
          <datasource-dependencies datasource='federated.kz_smog'>
            <column datatype='date' name='[date_local]' role='dimension' type='ordinal' />
            <column datatype='real' name='[pm2_5_mean]' role='measure' type='quantitative' />
            <column-instance column='[date_local]' derivation='Month-Trunc' name='[tmn:date_local:qk]' pivot='key' type='quantitative' />
            <column-instance column='[pm2_5_mean]' derivation='Avg' name='[avg:pm2_5_mean:qk]' pivot='key' type='quantitative' />
          </datasource-dependencies>
          <aggregation value='true' />
        </view>
        <rows>[federated.kz_smog].[avg:pm2_5_mean:qk]</rows>
        <cols>[federated.kz_smog].[tmn:date_local:qk]</cols>
      </table>
    </worksheet>
    <worksheet name='3. Wind Stagnation Trap'>
      <table>
        <view>
          <datasources><datasource caption='Kazakhstan Daily Air Quality &amp; ML Forecasts' name='federated.kz_smog' /></datasources>
          <datasource-dependencies datasource='federated.kz_smog'>
            <column datatype='real' name='[wind_speed_ms]' role='measure' type='quantitative' />
            <column datatype='real' name='[pm2_5_mean]' role='measure' type='quantitative' />
            <column-instance column='[wind_speed_ms]' derivation='None' name='[none:wind_speed_ms:qk]' pivot='key' type='quantitative' />
            <column-instance column='[pm2_5_mean]' derivation='None' name='[none:pm2_5_mean:qk]' pivot='key' type='quantitative' />
          </datasource-dependencies>
          <aggregation value='false' />
        </view>
        <rows>[federated.kz_smog].[none:pm2_5_mean:qk]</rows>
        <cols>[federated.kz_smog].[none:wind_speed_ms:qk]</cols>
      </table>
    </worksheet>
  </worksheets>
  <dashboards>
    <dashboard name='Kazakhstan Winter Smog Executive Dashboard'>
      <size maxheight='900' maxwidth='1400' minheight='700' minwidth='1000' />
      <zones>
        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>
          <zone h='48000' id='2' name='1. City PM2.5 &amp; WHO Burden' w='48000' x='1000' y='1000' />
          <zone h='48000' id='3' name='3. Wind Stagnation Trap' w='48000' x='50000' y='1000' />
          <zone h='48000' id='4' name='2. Daily PM2.5 &amp; Forecast Trend' w='97000' x='1000' y='50000' />
        </zone>
      </zones>
    </dashboard>
  </dashboards>
</workbook>
"""
    twb_path = DASH_DIR / "kz_winter_smog_dashboard.twb"
    twb_path.write_text(twb_xml, encoding="utf-8")
    print(f"Saved {twb_path}")


def build_tableau_guide():
    guide = """# Tableau & Interactive Dashboard Guide (CSS 330)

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
"""
    (DASH_DIR / "TABLEAU_GUIDE.md").write_text(guide, encoding="utf-8")
    print("Saved dashboard/TABLEAU_GUIDE.md")


def main():
    daily = pd.read_csv(PROC_DIR / "kz_daily_with_ml_predictions.csv")
    wb_latest = pd.read_csv(PROC_DIR / "world_bank_peer_latest.csv")
    build_interactive_html(daily, wb_latest)
    build_tableau_guide()


if __name__ == "__main__":
    main()
