#!/usr/bin/env python3
"""
Step 8: Build and EXECUTE the complete end-to-end Jupyter Notebook
(notebooks/01_full_analysis_pipeline.ipynb) so all outputs and figures are saved inline.
"""

from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent.parent
NB_DIR = ROOT / "notebooks"
NB_DIR.mkdir(parents=True, exist_ok=True)


def main():
    nb = nbf.v4.new_notebook()
    cells = []

    cells.append(nbf.v4.new_markdown_cell(
        "# CSS 330 Final Project: The Winter Smog Trap\n"
        "**Weather, Coal Heating, and Urban PM2.5 Across 6 Kazakhstan Cities (2023–2025)**\n\n"
        "- **Author:** Tukhtakhunov Amir (Solo Project)\n"
        "- **Target Audience:** Municipal Ecology & Public Health Planners (Almaty & Astana Akimats)\n"
        "- **Open Data Sources (All CC-BY 4.0):** Open-Meteo Air Quality (CAMS), Open-Meteo Historical Weather (ERA5), World Bank Open Data API v2.\n\n"
        "This notebook runs end-to-end from the processed artifacts produced by `src/01_fetch_raw_data.py` and `src/02_wrangle_and_clean.py`, "
        "verifying every wrangling audit metric, summary statistic, pivot table, hypothesis test, OLS assumption check, and 24-hour ML forecasting result."
    ))

    cells.append(nbf.v4.new_code_cell(
        "import json\n"
        "from pathlib import Path\n"
        "import numpy as np\n"
        "import pandas as pd\n"
        "from scipy import stats\n"
        "from IPython.display import display, Image\n\n"
        "ROOT = Path('..').resolve()\n"
        "PROC = ROOT / 'data' / 'processed'\n"
        "FIGS = ROOT / 'figures'\n\n"
        "daily = pd.read_csv(PROC / 'kz_daily_with_ml_predictions.csv', parse_dates=['date'])\n"
        "audit = json.loads((PROC / 'wrangling_audit_log.json').read_text())\n"
        "eda = json.loads((PROC / 'eda_stats_metrics.json').read_text())\n"
        "ml = json.loads((PROC / 'ml_advanced_metrics.json').read_text())\n"
        "print(f'Daily dataset shape: {daily.shape[0]:,} rows x {daily.shape[1]} columns')\n"
        "daily.head()"
    ))

    cells.append(nbf.v4.new_markdown_cell("## 1. Raw Data & Wrangling Audit (25% Rubric)"))
    cells.append(nbf.v4.new_code_cell(
        "print('=== WRANGLING AUDIT SUMMARY ===')\n"
        "for k, v in audit['cleaning_actions'].items():\n"
        "    print(f'  {k}: {v}')\n"
        "print('\\nWorld Bank missingness:', audit['world_bank_raw']['missing_values_total'], '/', audit['world_bank_raw']['raw_records'], f\"({audit['world_bank_raw']['missing_pct_total']}%)\")"
    ))

    cells.append(nbf.v4.new_markdown_cell("## 2. Summary Statistics, Group-By & Pivot Tables (20% Rubric)"))
    cells.append(nbf.v4.new_code_cell(
        "summary_city = pd.read_csv(PROC / 'summary_by_city.csv', index_col=0)\n"
        "pivot_season = pd.read_csv(PROC / 'pivot_city_season_pm25.csv', index_col=0)\n"
        "print('--- City-Level Air Quality & Meteorology Summary ---')\n"
        "display(summary_city[['days', 'pm25_mean', 'pm25_median', 'pct_over_who15', 'pct_severe35', 'so2_mean', 'wind_ms_mean']])\n"
        "print('\\n--- Pivot Table: Mean Daily PM2.5 (µg/m³) by City x Season ---')\n"
        "display(pivot_season)"
    ))

    cells.append(nbf.v4.new_code_cell(
        "display(Image(filename=str(FIGS / 'fig01_city_pm25_overview.png'), width=850))\n"
        "display(Image(filename=str(FIGS / 'fig02_monthly_seasonality_heatmap.png'), width=800))"
    ))

    cells.append(nbf.v4.new_markdown_cell("## 3. Statistical Hypothesis Tests & OLS Assumption Checks"))
    cells.append(nbf.v4.new_code_cell(
        "ht = eda['hypothesis_tests']\n"
        "print('1. Heating vs Non-Heating PM2.5:', ht['heating_vs_nonheating_pm25'])\n"
        "print('2. Heating vs WHO Exceedance Chi-Square:', ht['heating_vs_who_exceedance_chi2'])\n"
        "print('3. Kruskal-Wallis Across Cities:', ht['city_differences_kruskal'])\n"
        "print('4. Weekday vs Weekend PM2.5 (Traffic Check):', ht['weekday_vs_weekend_pm25'])\n"
        "print('5. Almaty vs Astana Winter (Wind Shield):', ht['almaty_vs_astana_winter'])\n\n"
        "ols = eda['ols_log_pm25']\n"
        "print(f\"\\nOLS log(1+PM2.5) Adj R² = {ols['adj_r2']}, Max VIF = {ols['max_vif']}, Breusch-Pagan p = {ols['breusch_pagan_p']:.2e}, Durbin-Watson = {ols['durbin_watson']}\")\n"
        "display(pd.read_csv(PROC / 'ols_regression_summary.csv'))"
    ))

    cells.append(nbf.v4.new_code_cell(
        "display(Image(filename=str(FIGS / 'fig04_diurnal_chemical_fingerprint.png'), width=850))\n"
        "display(Image(filename=str(FIGS / 'fig06_ols_diagnostics.png'), width=850))"
    ))

    cells.append(nbf.v4.new_markdown_cell("## 4. Advanced Part: 24-Hour ML Forecasting, Validity Audit & Isolation Forest Anomalies (10% Rubric)"))
    cells.append(nbf.v4.new_code_cell(
        "ml_comp = pd.DataFrame(ml['test_2025_models']).T\n"
        "print(f\"Chronological Split -> Train (2023-2024): {ml['split']['train_rows']:,} | Test (2025): {ml['split']['test_rows']:,}\")\n"
        "print(f\"HistGradientBoosting MAE reduction vs Persistence: {ml['mae_reduction_hgb_vs_persistence_pct']}%\")\n"
        "display(ml_comp)\n"
        "print('\\nValidity Audit (Extreme Tail Bias):', ml['validity_audit'])\n"
        "print('Isolation Forest Anomalies:', ml['isolation_forest_anomalies']['total_smog_anomaly_days'], 'days,', ml['isolation_forest_anomalies']['pct_in_heating_season'], '% in heating season')"
    ))

    cells.append(nbf.v4.new_code_cell(
        "display(Image(filename=str(FIGS / 'fig08_ml_model_comparison.png'), width=850))\n"
        "display(Image(filename=str(FIGS / 'fig09_forecast_almaty_2025.png'), width=850))\n"
        "display(Image(filename=str(FIGS / 'fig10_ml_error_and_alerts.png'), width=850))"
    ))

    nb["cells"] = cells
    nb["metadata"] = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11"},
    }

    nb_path = NB_DIR / "01_full_analysis_pipeline.ipynb"
    nbf.write(nb, nb_path)

    print("Executing notebook end-to-end with nbclient...")
    client = NotebookClient(nb, timeout=120, kernel_name="python3", resources={"metadata": {"path": str(NB_DIR)}})
    client.execute()
    nbf.write(nb, nb_path)
    print(f"Executed and saved notebook: {nb_path} ({nb_path.stat().st_size / 1e3:.1f} KB)")


if __name__ == "__main__":
    main()
