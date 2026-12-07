# The Winter Smog Trap: Weather, Coal Heating, and Urban PM2.5 Across Kazakhstan (2023–2025)

**Course:** CSS 330 Data Wrangling and Visualization | **Author:** Tukhtakhunov Amir (Solo Project)  
**Target Audience:** Municipal Ecology & Public Health Planners (Almaty & Astana Akimats)

## Executive Summary
Using **157,824 raw hourly records** across 6 major Kazakhstan cities (2023–2025) from **3 live open APIs** (Open-Meteo CAMS, ECMWF ERA5, World Bank), we show that Almaty exceeds the WHO 24-hour PM2.5 guideline (15 µg/m³) on **69.9% of all days** (winter mean **35.39 µg/m³**), while colder Astana exceeds it on only **9.2%** (winter mean **8.18 µg/m³**). Weekday and weekend PM2.5 are statistically indistinguishable (**p = 0.458**), pointing to 24/7 coal heating trapped under calm mountain-basin winds (**1.44 m/s** in Almaty vs. **3.79 m/s** in Astana). Our leakage-free 24-hour HistGradientBoosting forecaster cuts 2025 test MAE by **21.7%** vs. persistence (**R² = 0.810**, Severe-Smog **ROC-AUC = 0.980**), and Isolation Forest flags **174 extreme compound smog days** (**98.9%** in the heating season).

## Key Findings & Deliverables
- Full 5-page formatted PDF report: `report/CSS330_Final_Report_Winter_Smog_Kazakhstan.pdf`
- Interactive Dashboard: `dashboard/interactive_dashboard.html` and Tableau packaged workbook `dashboard/kz_winter_smog_dashboard.twbx` (2 dashboards)
- Executed Notebook: `notebooks/01_full_analysis_pipeline.ipynb`
- Defence Slides: `slides/CSS330_Defence_Presentation.pptx`
