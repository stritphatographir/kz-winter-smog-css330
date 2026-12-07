#!/usr/bin/env python3
"""
Step 6: Generate Publication-Grade 5-Page PDF Report (ReportLab) + Markdown Report.
Strictly adheres to the CSS 330 requirement: Short report (3-5 pages), clear narrative
for a named audience, documented wrangling, statistical tests, advanced ML + validity checks,
and cited sources & licenses.
"""

import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, HRFlowable
)

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "figures"
REP_DIR = ROOT / "report"
REP_DIR.mkdir(parents=True, exist_ok=True)

NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#1D4ED8")
RED = colors.HexColor("#B91C1C")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")


def build_styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("TitleCustom", parent=base["Title"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=NAVY, alignment=0, spaceAfter=4),
        "subtitle": ParagraphStyle("SubCustom", parent=base["Normal"], fontName="Helvetica", fontSize=10, leading=13, textColor=SLATE, spaceAfter=8),
        "h1": ParagraphStyle("H1Custom", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=12.5, leading=15, textColor=BLUE, spaceBefore=10, spaceAfter=4),
        "h2": ParagraphStyle("H2Custom", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=NAVY, spaceBefore=6, spaceAfter=3),
        "body": ParagraphStyle("BodyCustom", parent=base["Normal"], fontName="Helvetica", fontSize=9.0, leading=12.5, textColor=colors.HexColor("#1E293B"), spaceAfter=5),
        "bullet": ParagraphStyle("BulletCustom", parent=base["Normal"], fontName="Helvetica", fontSize=8.8, leading=12.0, leftIndent=12, bulletIndent=4, textColor=colors.HexColor("#1E293B"), spaceAfter=3),
        "caption": ParagraphStyle("CapCustom", parent=base["Italic"], fontName="Helvetica-Oblique", fontSize=7.8, leading=10, textColor=SLATE, alignment=1, spaceBefore=2, spaceAfter=6),
        "callout": ParagraphStyle("CalloutCustom", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.8, leading=12, textColor=NAVY, backColor=LIGHT_BG, borderPadding=6, spaceAfter=6),
    }


def make_table(data, col_widths, wrap_text=False):
    if wrap_text:
        hdr_style = ParagraphStyle("TblHdr", fontName="Helvetica-Bold", fontSize=7.8, leading=9.5, textColor=colors.white)
        cell_style = ParagraphStyle("TblCell", fontName="Helvetica", fontSize=7.6, leading=9.5, textColor=colors.HexColor("#1E293B"))
        wrapped = [[Paragraph(str(c), hdr_style) for c in data[0]]]
        for row in data[1:]:
            wrapped.append([Paragraph(str(c), cell_style) for c in row])
        data = wrapped
    t = Table(data, colWidths=col_widths, repeatRows=1)
    align_cmd = ("ALIGN", (0, 0), (-1, -1), "LEFT") if wrap_text else ("ALIGN", (1, 0), (-1, -1), "RIGHT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.8),
        align_cmd,
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)
    canvas.drawString(1.6 * cm, 1.0 * cm, "CSS 330 Final Project — The Winter Smog Trap (Kazakhstan, 2023–2025)")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"Page {doc.page}")
    canvas.restoreState()


def main():
    audit = json.loads((PROC_DIR / "wrangling_audit_log.json").read_text(encoding="utf-8"))
    eda = json.loads((PROC_DIR / "eda_stats_metrics.json").read_text(encoding="utf-8"))
    ml = json.loads((PROC_DIR / "ml_advanced_metrics.json").read_text(encoding="utf-8"))

    styles = build_styles()
    pdf_path = REP_DIR / "CSS330_Final_Report_Winter_Smog_Kazakhstan.pdf"
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.6 * cm,
    )

    W = A4[0] - 3.2 * cm  # usable width (~17.8 cm)
    story = []

    # ==================== PAGE 1: TITLE, AUDIENCE, EXECUTIVE SUMMARY & WRANGLING ====================
    story.append(Paragraph("The Winter Smog Trap: Weather, Coal Heating, and Urban PM2.5 Across Kazakhstan (2023–2025)", styles["title"]))
    story.append(Paragraph(
        "<b>Course:</b> CSS 330 Data Wrangling and Visualization &nbsp;|&nbsp; "
        "<b>Author:</b> Tukhtakhunov Amir (Solo Project) &nbsp;|&nbsp; "
        "<b>Audience:</b> Municipal Ecology &amp; Public Health Planners (Almaty &amp; Astana Akimats)",
        styles["subtitle"],
    ))
    story.append(HRFlowable(width="100%", thickness=1.2, color=BLUE, spaceAfter=8))

    story.append(Paragraph(
        "<b>Executive Summary:</b> Every winter, residents of Almaty and southern Kazakhstan breathe air far above World Health Organization (WHO) limits. "
        "By combining <b>157,824 raw hourly records</b> across 6 major cities (2023–2025) from <b>3 open APIs</b> (Open-Meteo CAMS Air Quality, ECMWF ERA5 Weather, "
        "and World Bank Open Data), we quantify why Almaty exceeds the WHO 24-hour PM2.5 guideline (15 µg/m³) on <b>69.9% of all days</b> while colder Astana exceeds it on only <b>9.2%</b>. "
        "The evidence points to heating-season emissions trapped under calm mountain-basin air (mean wind 1.44 m/s), not commuter traffic alone (weekday vs. weekend p = 0.458). "
        "A leakage-free 24-hour Gradient Boosting forecaster cuts error by <b>21.7%</b> vs. persistence (R² = 0.810, severe-smog ROC-AUC = 0.980).",
        styles["callout"],
    ))

    story.append(Paragraph(
        "<b>Why this data.</b> Winter smog in Almaty is a daily topic for residents, but city sensors are few and not open as a history. Open-Meteo gives the same hourly variables for every city, so cities can be compared fairly. "
        "<b>Research questions.</b> RQ1: Which cities carry the largest PM2.5 burden? "
        "RQ2: How much worse is the heating season? RQ3: Is winter smog driven by traffic or by heating? "
        "RQ4: Why is cold Astana cleaner than Almaty? RQ5: Can we warn the city 24 hours ahead, and how far can we trust the data?",
        styles["body"],
    ))
    story.append(Paragraph("1. Raw Data Sources &amp; Wrangling Audit", styles["h1"]))
    story.append(Paragraph(
        "We fetched unmodified JSON from three public APIs (all CC-BY 4.0): (1) <b>Open-Meteo Air Quality (Copernicus CAMS)</b> — hourly PM2.5, PM10, SO2, NO2, CO, O3, dust for 6 cities, 2023–2025; "
        "(2) <b>Open-Meteo Weather Archive (ECMWF ERA5)</b> — hourly temperature, humidity, pressure, precipitation, snow, radiation, wind speed and direction; "
        "(3) <b>World Bank API v2</b> — national PM2.5 exposure, coal power share, urbanization, GDP, renewables for Kazakhstan + 5 peers (2010–2025).",
        styles["body"],
    ))

    wrangle_rows = [
        ["Raw Data Issue Identified", "Scope / Count", "Documented Cleaning & Transformation Action"],
        ["Nested columnar JSON & 3 schemas", "21.9 MB across 3 APIs", "Parsed & inner-joined 157,824 hourly rows on (city, UTC); verified 0 orphan keys."],
        ["Kazakhstan UTC+6 → UTC+5 shift", "50,970 pre-Mar 2024 rows", "Applied exact historical offset (UTC+6 before 2024-03-01 for 5 cities, UTC+5 after); dropped 12 partial boundary days."],
        ["Physical violation (PM2.5 > PM10)", "6 hourly records", "Flagged pm_consistency_fixed=1 and enforced PM10 = max(PM10, PM2.5)."],
        ["Circular wind direction (0–360°)", "157,824 hourly rows", "Converted km/h → m/s; decomposed into u/v vectors before daily aggregation."],
        ["Extreme values (Dust vs. Smog)", "6,373 smog; 3,460 dust hrs", "Retained all extreme smog peaks; tagged regimes via Dust >= 50 or PM2.5/PM10 < 0.35."],
        ["World Bank missing recent years", "39 / 480 cells (8.1%)", "Kept nulls in panel (no fabricated imputation); built provenance-tracked latest-year table."],
    ]
    story.append(make_table(wrangle_rows, [4.2 * cm, 3.6 * cm, 10.0 * cm], wrap_text=True))
    story.append(Spacer(1, 5))

    story.append(Paragraph("2. Spatial Burden &amp; Seasonality (RQ1 &amp; RQ2)", styles["h1"]))
    story.append(Paragraph(
        "Across 6,565 complete city-days, Kruskal-Wallis testing confirms massive inter-city divergence (H = 2,101.2, p &lt; 0.001). "
        "Almaty suffers a mean daily PM2.5 of <b>22.63 µg/m³</b> (winter mean <b>35.39 µg/m³</b>, 2.47× summer) and mean SO2 of <b>60.65 µg/m³</b>—4.6× Astana's level. "
        "Shymkent ranks second (15.27 µg/m³, 37.8% days &gt; WHO). Across all cities, the official heating season (Oct 15–Apr 15) lifts mean PM2.5 by <b>1.40×</b> "
        "(14.30 vs. 10.25 µg/m³; Welch t = 18.64, Mann-Whitney p = 3.2×10<super>-17</super>, Cohen's d = 0.46) and raises WHO exceedance odds from 13.2% to 36.0% (Chi-square = 458.7, p &lt; 10<super>-101</super>, Cramér's V = 0.264). The table below is a <i>group-by</i> on city; Figure 2 is a city × month <i>pivot table</i>.",
        styles["body"],
    ))

    city_tbl = [["City", "Topography", "Mean PM2.5", "Winter PM2.5", ">WHO 15 (%)", ">Sev 35 (%)", "Mean SO2", "Wind (m/s)"]]
    for c in eda["city_order_by_pm25"]:
        cs = eda["city_summary"][c]
        ps = eda["pivot_city_season_pm25"][c]
        topo_map = {"Almaty": "Mountain Basin", "Shymkent": "Semi-Arid Plain", "Karaganda": "Coal Basin", "Ust-Kamenogorsk": "River Valley", "Astana": "Open Steppe", "Aktobe": "Western Steppe"}
        city_tbl.append([c, topo_map[c], f"{cs['pm25_mean']:.2f}", f"{ps['Winter']:.2f}", f"{cs['pct_over_who15']:.1f}%", f"{cs['pct_severe35']:.1f}%", f"{cs['so2_mean']:.1f}", f"{cs['wind_ms_mean']:.2f}"])
    story.append(make_table(city_tbl, [2.7*cm, 2.6*cm, 2.0*cm, 2.1*cm, 2.1*cm, 2.0*cm, 2.1*cm, 2.2*cm]))

    # ==================== PAGE 2: CORE VISUALIZATIONS ====================
    story.append(PageBreak())
    story.append(Paragraph("Visual Evidence: The Winter Smog Wall &amp; Coal Heating Signature", styles["h1"]))
    story.append(Image(str(FIG_DIR / "fig01_city_pm25_overview.png"), width=W, height=6.8 * cm))
    story.append(Paragraph("Figure 1: Daily PM2.5 distribution and share of days exceeding WHO (15 µg/m³) and Severe Smog (35 µg/m³) limits.", styles["caption"]))

    story.append(Image(str(FIG_DIR / "fig02_monthly_seasonality_heatmap.png"), width=W, height=6.6 * cm))
    story.append(Paragraph("Figure 2: Monthly PM2.5 heatmap showing the sharp Nov–Feb winter smog wall in Almaty and Shymkent.", styles["caption"]))

    story.append(Image(str(FIG_DIR / "fig03_heating_vs_nonheating.png"), width=W, height=6.6 * cm))
    story.append(Paragraph("Figure 3: Heating vs. non-heating surge in PM2.5 and coal-combustion marker SO2 across all 6 cities.", styles["caption"]))

    # ==================== PAGE 3: CHEMICAL FINGERPRINT, METEOROLOGY & OLS DIAGNOSTICS ====================
    story.append(PageBreak())
    story.append(Paragraph("3. Source Fingerprinting &amp; The Meteorology Trap (RQ3 &amp; RQ4)", styles["h1"]))
    story.append(Paragraph(
        "<b>Coal Heating vs. Traffic:</b> A common municipal assumption blames rush-hour cars for winter smog. Our data does not support traffic as the main driver: "
        "daily PM2.5 shows <b>no significant difference between weekdays (12.26 µg/m³) and weekends (12.32 µg/m³, Mann-Whitney p = 0.458)</b>. "
        "In Almaty's winter diurnal cycle (Figure 4A), PM2.5 and SO2 surge together after 18:00 local time as coal stoves and CHP plants ramp up under nighttime thermal inversions. "
        "Meanwhile, separating dust events reveals that Shymkent and Aktobe experience warm-season mineral dust bursts, whereas Almaty's spikes are overwhelmingly combustion smog.",
        styles["body"],
    ))
    story.append(Image(str(FIG_DIR / "fig04_diurnal_chemical_fingerprint.png"), width=W, height=6.4 * cm))
    story.append(Paragraph("Figure 4: Almaty winter diurnal buildup (adjusted for March 2024 UTC+6→UTC+5 shift) and combustion vs. dust regimes.", styles["caption"]))

    story.append(Paragraph(
        "<b>The Astana Wind Shield vs. Almaty Basin Trap:</b> Astana is 5.6°C colder than Almaty on average, yet its winter PM2.5 is <b>4.3× lower</b> (8.18 vs. 35.39 µg/m³, p &lt; 0.001) "
        "because open steppe winds average <b>3.79 m/s</b> vs. Almaty's <b>1.44 m/s</b> (Figure 5A). "
        "To quantify drivers jointly, we fit an OLS regression on log(1 + PM2.5) with city fixed effects (Adj. R² = <b>0.455</b>). "
        "<b>Assumption Checks:</b> Initial diagnostics caught severe elevation-driven pressure collinearity (max VIF = 17.63); centering pressure per city reduced max VIF to <b>4.31</b>. "
        "Breusch-Pagan testing confirmed heteroskedasticity (p &lt; 0.001), so we report <b>HC3 robust standard errors</b>. "
        "Crucially, Durbin-Watson = <b>0.736</b> revealed strong daily autocorrelation—showing that static OLS is insufficient and motivating our time-series ML forecaster.",
        styles["body"],
    ))
    story.append(Image(str(FIG_DIR / "fig05_wind_temp_stagnation.png"), width=W, height=6.4 * cm))
    story.append(Paragraph("Figure 5: Wind-speed dispersion curve (Almaty basin vs. Astana steppe) and Spearman correlation matrix.", styles["caption"]))
    story.append(Paragraph(
        "<b>What these numbers do and do not show.</b> The Spearman matrix (Figure 5B) shows PM2.5 falls as wind rises (ρ = −0.58) and rises with calm hours (ρ = +0.56). "
        "It does <i>not</i> show cause, and it can mislead when cities are pooled: heating degree-days barely correlate with PM2.5 (ρ = −0.02) because the coldest cities (Astana, Karaganda) are also the windiest. "
        "Only the group-by and the city fixed-effects OLS separate the cold effect from the wind effect. "
        "<b>Source caveat:</b> CAMS pollution values are model reanalysis (emission inventories + weather + satellite data), not street sensors. "
        "So the weekday/weekend result partly reflects the model's emission profiles; we treat it as supporting, not decisive, evidence, and rely more on the SO2 heating signal and the wind contrast.",
        styles["body"],
    ))

    # ==================== PAGE 4: ADVANCED ML FORECASTING & ANOMALY DETECTION ====================
    story.append(PageBreak())
    story.append(Paragraph("4. Advanced Part: 24-Hour Early-Warning ML &amp; Anomaly Detection", styles["h1"]))
    story.append(Paragraph(
        "To give city health officials actionable 24-hour lead time, we built a strict chronological forecasting pipeline: <b>Train on 2023–2024 (4,357 city-days)</b> "
        "and evaluate on the <b>completely unseen 2025 test year (2,190 city-days)</b>, plus 4-fold expanding-window TimeSeriesSplit CV—preventing temporal data leakage. "
        "We compare a Persistence Baseline (tomorrow = today), Regularized Linear Ridge (log-PM2.5), and non-linear <b>HistGradientBoostingRegressor</b> using lagged air quality plus next-day weather. Next-day weather comes from ERA5 reanalysis, so this is a <i>perfect-weather-forecast</i> assumption; with real ECMWF forecasts, skill will be lower.",
        styles["body"],
    ))

    m_pers = ml["test_2025_models"]["Persistence_Baseline"]
    m_rid = ml["test_2025_models"]["Ridge_LogPM25"]
    m_hgb = ml["test_2025_models"]["HistGradientBoosting_LogPM25"]
    ml_tbl = [
        ["Model (Held-Out 2025 Test, n=2,190)", "MAE", "RMSE", "R²", "Prec (>35)", "Recall (>35)", "ROC-AUC"],
        ["1. Persistence Baseline (y_t)", f"{m_pers['mae']:.2f}", f"{m_pers['rmse']:.2f}", f"{m_pers['r2']:.3f}", f"{m_pers['alert35_precision']:.3f}", f"{m_pers['alert35_recall']:.3f}", f"{m_pers['alert35_roc_auc']:.3f}"],
        ["2. Ridge Regression (Log-PM2.5)", f"{m_rid['mae']:.2f}", f"{m_rid['rmse']:.2f}", f"{m_rid['r2']:.3f}", f"{m_rid['alert35_precision']:.3f}", f"{m_rid['alert35_recall']:.3f}", f"{m_rid['alert35_roc_auc']:.3f}"],
        ["3. HistGradientBoosting (Improved)", f"{m_hgb['mae']:.2f}", f"{m_hgb['rmse']:.2f}", f"{m_hgb['r2']:.3f}", f"{m_hgb['alert35_precision']:.3f}", f"{m_hgb['alert35_recall']:.3f}", f"{m_hgb['alert35_roc_auc']:.3f}"],
    ]
    story.append(make_table(ml_tbl, [5.8*cm, 1.8*cm, 1.8*cm, 1.8*cm, 2.2*cm, 2.2*cm, 2.2*cm]))
    story.append(Spacer(1, 5))

    story.append(Paragraph(
        f"HistGradientBoosting cuts MAE by <b>{ml['mae_reduction_hgb_vs_persistence_pct']}%</b> and RMSE by <b>{ml['rmse_reduction_hgb_vs_persistence_pct']}%</b> vs. persistence "
        f"(R² = <b>{m_hgb['r2']:.3f}</b>, Severe-Smog ROC-AUC = <b>{m_hgb['alert35_roc_auc']:.3f}</b>; in Almaty alone, Recall = <b>75.0%</b>, F1 = <b>0.698</b>). "
        "Permutation importance confirms that today's PM2.5, next-day forecast wind speed, wind U-vector, calm hours, and cloud cover dominate next-day smog. "
        "In parallel, per-city <b>Isolation Forest</b> anomaly detection flagged <b>174 extreme compound smog days</b> (98.9% inside the heating season; Almaty's 33 anomaly days averaged 56.8 µg/m³ at -6.6°C).",
        styles["body"],
    ))

    story.append(Image(str(FIG_DIR / "fig08_ml_model_comparison.png"), width=W, height=6.1 * cm))
    story.append(Paragraph("Figure 6: Held-out 2025 model error comparison and permutation feature importance.", styles["caption"]))

    story.append(Image(str(FIG_DIR / "fig09_forecast_almaty_2025.png"), width=W, height=5.8 * cm))
    story.append(Paragraph("Figure 7: Almaty 2025 actual vs. 24-hour HGB forecast and Isolation Forest compound smog anomalies.", styles["caption"]))

    # ==================== PAGE 5: VALIDITY, GLOBAL BENCHMARK, RECOMMENDATIONS & CITATIONS ====================
    story.append(PageBreak())
    story.append(Paragraph("5. Validity Audit, Limitations &amp; Global Context (RQ5)", styles["h1"]))
    story.append(Paragraph(
        "<b>What the Data Does and Does Not Show (Critical Limitations):</b> "
        "(1) <i>Grid-cell smoothing:</i> Open-Meteo CAMS/ERA5 provides ~10–40 km atmospheric reanalysis grids. While ideal for consistent multi-city meteorological modeling, "
        "it smooths hyper-local street canyons and metallurgical stack plumes (explaining why Ust-Kamenogorsk shows 9.18 µg/m³ in CAMS vs. higher readings on local Kazhydromet sensors). "
        "(2) <i>Forecast tail conservatism:</i> Our validity audit (Figure 8A) reveals a mean bias of <b>-18.63 µg/m³</b> on rare extreme days (&gt;50 µg/m³, n = 8 in 2025) vs. -0.15 µg/m³ on normal days. "
        "Therefore, operational health alerts should trigger at a lower predicted threshold (~28 µg/m³) to protect recall. "
        "(3) <i>Observational causality:</i> Correlations and OLS confirm strong heating/wind associations, not a controlled policy experiment.",
        styles["body"],
    ))

    story.append(Image(str(FIG_DIR / "fig10_ml_error_and_alerts.png"), width=W, height=5.6 * cm))
    story.append(Paragraph("Figure 8: Validity audit (predicted vs. actual tail bias) and per-city 2025 MAE reduction over persistence.", styles["caption"]))

    story.append(Image(str(FIG_DIR / "fig07_world_bank_benchmark.png"), width=13.5 * cm, height=5.6 * cm))
    story.append(Paragraph("Figure 9: World Bank international benchmark — Kazakhstan's coal-heavy power mix vs. European peers.", styles["caption"]))

    story.append(Paragraph("6. Actionable Recommendations for City Akimats", styles["h1"]))
    recs = [
        "<b>1. Accelerate Coal-to-Gas Conversion in Mountain Basins First:</b> Prioritize Almaty's CHP-2/CHP-3 and suburban private coal stoves over flat steppe cities, because Almaty's 1.44 m/s basin winds cannot disperse coal SO2 and PM2.5.",
        "<b>2. Deploy Automated 24-Hour Smog Alerts Using Forecast Wind + Calm Hours:</b> Integrate our HistGradientBoosting model (ROC-AUC 0.980) with ECMWF weather forecasts to issue school/outdoor-activity advisories 24 hours before calm winter inversions.",
        "<b>3. Separate Dust vs. Combustion Policy by Region:</b> Target heating emissions in Almaty/Karaganda/Ust-Kamenogorsk, while adding green-belt dust suppression in Shymkent and Aktobe.",
        "<b>4. Pair Satellite Reanalysis with Open Ground Sensors:</b> Calibrate CAMS forecasts against Kazhydromet/AirKaz street monitors to correct extreme-tail underestimation.",
    ]
    for r in recs:
        story.append(Paragraph(f"• {r}", styles["bullet"]))

    story.append(Paragraph("7. Data Sources, Licenses &amp; Reproducibility", styles["h1"]))
    story.append(Paragraph(
        "• <b>Open-Meteo Air Quality API</b> (Copernicus CAMS atmospheric reanalysis), https://air-quality-api.open-meteo.com — License: CC-BY 4.0.<br/>"
        "• <b>Open-Meteo Historical Weather Archive API</b> (ECMWF ERA5 reanalysis), https://archive-api.open-meteo.com — License: CC-BY 4.0.<br/>"
        "• <b>World Bank Open Data API v2</b> (WDI indicators EN.ATM.PM25.MC.M3, EG.ELC.COAL.ZS, SP.URB.TOTL.IN.ZS, NY.GDP.PCAP.CD, EG.FEC.RNEW.ZS), https://api.worldbank.org/v2/ — License: CC-BY 4.0.<br/>"
        "• <b>Dashboard &amp; code:</b> Tableau .twbx with 2 dashboards (overview: KPIs, filters, click-to-filter; alert simulator: threshold slider, live recall/precision, map). Code: github.com/stritphatographir/kz-winter-smog-css330 (./run_all.sh rebuilds all).",
        styles["body"],
    ))

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(f"Saved PDF report: {pdf_path} ({pdf_path.stat().st_size / 1e3:.1f} KB)")

    # Also write clean Markdown mirror
    md_text = f"""# The Winter Smog Trap: Weather, Coal Heating, and Urban PM2.5 Across Kazakhstan (2023–2025)

**Course:** CSS 330 Data Wrangling and Visualization | **Author:** Tukhtakhunov Amir (Solo Project)  
**Target Audience:** Municipal Ecology & Public Health Planners (Almaty & Astana Akimats)

## Executive Summary
Using **157,824 raw hourly records** across 6 major Kazakhstan cities (2023–2025) from **3 live open APIs** (Open-Meteo CAMS, ECMWF ERA5, World Bank), we show that Almaty exceeds the WHO 24-hour PM2.5 guideline (15 µg/m³) on **69.9% of all days** (winter mean **35.39 µg/m³**), while colder Astana exceeds it on only **9.2%** (winter mean **8.18 µg/m³**). Weekday and weekend PM2.5 are statistically indistinguishable (**p = 0.458**), pointing to 24/7 coal heating trapped under calm mountain-basin winds (**1.44 m/s** in Almaty vs. **3.79 m/s** in Astana). Our leakage-free 24-hour HistGradientBoosting forecaster cuts 2025 test MAE by **21.7%** vs. persistence (**R² = 0.810**, Severe-Smog **ROC-AUC = 0.980**), and Isolation Forest flags **174 extreme compound smog days** (**98.9%** in the heating season).

## Key Findings & Deliverables
- Full 5-page formatted PDF report: `report/CSS330_Final_Report_Winter_Smog_Kazakhstan.pdf`
- Interactive Dashboard: `dashboard/interactive_dashboard.html` and Tableau packaged workbook `dashboard/kz_winter_smog_dashboard.twbx` (2 dashboards)
- Executed Notebook: `notebooks/01_full_analysis_pipeline.ipynb`
- Defence Slides: `slides/CSS330_Defence_Presentation.pptx`
"""
    (REP_DIR / "CSS330_Final_Report.md").write_text(md_text, encoding="utf-8")
    print("Saved report/CSS330_Final_Report.md")


if __name__ == "__main__":
    main()
