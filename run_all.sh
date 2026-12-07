#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-.venv/bin/python}"

echo "=== Running CSS 330 End-to-End Pipeline ==="
"$PYTHON" src/01_fetch_raw_data.py
"$PYTHON" src/02_wrangle_and_clean.py
"$PYTHON" src/03_eda_and_stats.py
"$PYTHON" src/04_advanced_ml_and_anomalies.py
"$PYTHON" src/05_build_dashboard.py
"$PYTHON" src/06_generate_report.py
"$PYTHON" src/07_generate_slides.py
"$PYTHON" src/08_build_notebook.py
"$PYTHON" src/09_build_html_presentation.py
"$PYTHON" src/10_build_tableau_cwtwb.py
echo "=== Pipeline Complete! All deliverables regenerated. ==="
