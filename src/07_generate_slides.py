#!/usr/bin/env python3
"""
Step 7: Generate 14-Slide Widescreen (16:9) PowerPoint Presentation (.pptx)
with embedded high-DPI charts, KPI cards, and full solo 15-minute speaker notes,
plus a standalone DEFENCE_SCRIPT_AND_QA.md study guide.
"""

import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "figures"
SLIDES_DIR = ROOT / "slides"
SLIDES_DIR.mkdir(parents=True, exist_ok=True)

NAVY = RGBColor(15, 23, 42)
BLUE = RGBColor(37, 99, 235)
SKY = RGBColor(56, 189, 248)
RED = RGBColor(220, 38, 38)
AMBER = RGBColor(217, 119, 6)
GREEN = RGBColor(22, 163, 74)
SLATE = RGBColor(71, 85, 105)
LIGHT_BG = RGBColor(248, 250, 252)
WHITE = RGBColor(255, 255, 255)
DARK_TEXT = RGBColor(30, 41, 59)


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, kicker: str, page_num: int):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.25), Inches(11.5), Inches(0.3))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = kicker.upper()
    p.font.size = Pt(10)
    p.font.bold = True
    p.font.color.rgb = BLUE

    tb2 = slide.shapes.add_textbox(Inches(0.6), Inches(0.50), Inches(11.8), Inches(0.65))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    p2 = tf2.paragraphs[0]
    p2.text = title
    p2.font.size = Pt(24)
    p2.font.bold = True
    p2.font.color.rgb = NAVY

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.1), Inches(10), Inches(0.3))
    fp = ft.text_frame.paragraphs[0]
    fp.text = "CSS 330 Final Project · The Winter Smog Trap (Kazakhstan, 2023–2025)"
    fp.font.size = Pt(9)
    fp.font.color.rgb = SLATE

    pg = slide.shapes.add_textbox(Inches(12.0), Inches(7.1), Inches(0.8), Inches(0.3))
    pp = pg.text_frame.paragraphs[0]
    pp.text = f"{page_num} / 14"
    pp.alignment = PP_ALIGN.RIGHT
    pp.font.size = Pt(9)
    pp.font.bold = True
    pp.font.color.rgb = SLATE


def add_bullets(slide, items, left, top, width, height, font_size=14):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(8)
        if ":" in item and not item.startswith("http"):
            lead, rest = item.split(":", 1)
            r1 = p.add_run()
            r1.text = "• " + lead + ":"
            r1.font.bold = True
            r1.font.size = Pt(font_size)
            r1.font.color.rgb = NAVY
            r2 = p.add_run()
            r2.text = rest
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = DARK_TEXT
        else:
            p.text = "• " + item
            p.font.size = Pt(font_size)
            p.font.color.rgb = DARK_TEXT


def add_kpi_card(slide, left, top, width, height, label, value, sub, accent_color):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = LIGHT_BG
    card.line.color.rgb = RGBColor(203, 213, 225)
    card.line.width = Pt(1)

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.12), Inches(width - 0.36), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = label.upper()
    p1.font.size = Pt(9.5)
    p1.font.bold = True
    p1.font.color.rgb = SLATE

    p2 = tf.add_paragraph()
    p2.text = value
    p2.font.size = Pt(28)
    p2.font.bold = True
    p2.font.color.rgb = accent_color
    p2.space_before = Pt(4)

    p3 = tf.add_paragraph()
    p3.text = sub
    p3.font.size = Pt(10)
    p3.font.color.rgb = SLATE
    p3.space_before = Pt(3)


def set_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def add_chart_slide(prs, page_num, kicker, title, img_name, bullets, notes, img_box=(0.55, 1.3, 12.2, 4.45), bullets_below=True):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, WHITE)
    add_header(slide, title, kicker, page_num)
    slide.shapes.add_picture(str(FIG_DIR / img_name), Inches(img_box[0]), Inches(img_box[1]), width=Inches(img_box[2]))
    if bullets_below:
        add_bullets(slide, bullets, 0.65, 5.85, 12.0, 1.2, font_size=12.5)
    else:
        add_bullets(slide, bullets, 8.2, 1.4, 4.6, 5.4, font_size=13.5)
    set_notes(slide, notes)
    return slide


def main():
    eda = json.loads((PROC_DIR / "eda_stats_metrics.json").read_text(encoding="utf-8"))
    ml = json.loads((PROC_DIR / "ml_advanced_metrics.json").read_text(encoding="utf-8"))

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: TITLE (0:00 - 0:45)
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.4), Inches(1.2), Inches(0.1))
    accent.fill.solid()
    accent.fill.fore_color.rgb = SKY
    accent.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.7), Inches(11.6), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "The Winter Smog Trap"
    p.font.size = Pt(46)
    p.font.bold = True
    p.font.color.rgb = WHITE
    p2 = tf.add_paragraph()
    p2.text = "Weather, Coal Heating, and Urban PM2.5 Across 6 Kazakhstan Cities (2023–2025)"
    p2.font.size = Pt(22)
    p2.font.color.rgb = SKY
    p2.space_before = Pt(12)

    tb_m = s1.shapes.add_textbox(Inches(0.8), Inches(4.5), Inches(11.6), Inches(1.8))
    tfm = tb_m.text_frame
    tfm.word_wrap = True
    for line in [
        "CSS 330 Final Project: From Raw Data to Data Story",
        "Presenter: Tukhtakhunov Amir (Solo Project)  |  December 2026",
        "Audience: Municipal Ecology & Public Health Planners (Almaty & Astana Akimats)",
    ]:
        pm = tfm.add_paragraph()
        pm.text = line
        pm.font.size = Pt(14)
        pm.font.color.rgb = RGBColor(203, 213, 225)
        pm.space_after = Pt(6)
    set_notes(s1, "[0:00–0:45] Good morning/afternoon. Look outside in December in Almaty—winter smog is impossible to ignore. Today I present 'The Winter Smog Trap', a data story built for municipal ecology and public health planners across Kazakhstan. I combined 157,824 raw hourly records from 3 open APIs to answer why Almaty chokes while colder Astana breathes clean air, and to build a 24-hour early-warning ML system.")

    # SLIDE 2: EXECUTIVE KPI SNAPSHOT (0:45 - 1:45)
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, WHITE)
    add_header(s2, "Core Question & Headline Findings at a Glance", "1. Problem & Executive Summary", 2)
    add_kpi_card(s2, 0.6, 1.45, 3.8, 1.85, "Raw Data Integrated", "157,824 hrs", "3 live open APIs · 6 KZ cities (2023–2025)", BLUE)
    add_kpi_card(s2, 4.75, 1.45, 3.8, 1.85, "Almaty > WHO Guideline", "69.9% days", "vs. 9.2% in colder Astana (15 µg/m³ limit)", RED)
    add_kpi_card(s2, 8.9, 1.45, 3.8, 1.85, "24h ML Forecast Gain", "-21.7% MAE", "R² = 0.810 · Severe-Smog ROC-AUC = 0.980", GREEN)

    add_bullets(s2, [
        "Central Question: What drives Kazakhstan's winter PM2.5 surge—commuter traffic, coal heating, or mountain-basin wind stagnation—and can we forecast severe smog 24 hours ahead?",
        "Key Discovery 1: Heating season lifts PM2.5 by 1.40× overall and 2.47× in Almaty winter vs. summer, while weekday vs. weekend PM2.5 shows NO difference (p = 0.458).",
        "Key Discovery 2: Astana is 5.6°C colder than Almaty yet has 4.3× cleaner winter air (8.18 vs. 35.39 µg/m³) because steppe winds average 3.79 m/s vs. Almaty's 1.44 m/s.",
        "Actionable Deliverable: Interactive Tableau & HTML dashboard + leakage-free 24h early-warning model ready for city health advisories.",
    ], 0.65, 3.65, 12.0, 3.2, font_size=14)
    set_notes(s2, "[0:45–1:45] Here is the entire story in three numbers. First, I ingested 157,824 hourly rows from three uncleaned open APIs. Second, Almaty exceeds WHO daily PM2.5 limits on 69.9% of all days versus just 9.2% in Astana. Third, my 24-hour Gradient Boosting model cuts forecast error by 21.7% over persistence with a 0.980 ROC-AUC for severe smog alerts.")

    # SLIDE 3: RAW DATA SOURCES & ARCHITECTURE (1:45 - 2:45)
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, WHITE)
    add_header(s3, "Three Uncleaned Open-Source APIs (Zero Pre-Cleaned Datasets)", "2. Data Acquisition & Provenance", 3)
    add_bullets(s3, [
        "Source 1 — Open-Meteo Air Quality API (Copernicus CAMS, CC-BY 4.0): 157,824 raw hourly records (10.15 MB JSON) of PM2.5, PM10, SO2, NO2, CO, O3, Dust, and European AQI across 6 cities (2023–2025).",
        "Source 2 — Open-Meteo Historical Weather Archive (ECMWF ERA5, CC-BY 4.0): 157,824 raw hourly records (11.51 MB JSON) of temperature, humidity, dew point, pressure, precipitation, snowfall, radiation, wind speed, and wind direction + city elevation.",
        "Source 3 — World Bank Open Data API v2 (CC-BY 4.0): Annual national PM2.5 exposure, coal electricity share, urbanization, GDP/capita, and renewables for Kazakhstan + 5 regional/European peers (2010–2025).",
        "Why These 6 Cities: Covers 6.3M residents across contrasting topographies—Almaty (mountain basin), Astana (open steppe), Shymkent (semi-arid plain), Karaganda (coal basin), Ust-Kamenogorsk (river valley), Aktobe (western steppe).",
    ], 0.65, 1.4, 12.0, 5.4, font_size=14.5)
    set_notes(s3, "[1:45–2:45] Every byte of data was fetched live via Python scripts and stored unmodified in data/raw. All three sources carry CC-BY 4.0 open licenses. Combining CAMS air quality, ERA5 meteorology, and World Bank energy data lets us test both local hourly physics and national structural drivers.")

    # SLIDE 4: WRANGLING AUDIT (2:45 - 4:15)
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, WHITE)
    add_header(s4, "Real-World Data Wrangling: 6 Flaws Found & Fixed", "3. Data Wrangling & Engineering (25% Rubric)", 4)
    add_bullets(s4, [
        "1. Kazakhstan Timezone Unification (March 1, 2024): 50,970 pre-shift rows for 5 cities were UTC+6 before moving to UTC+5. Applied exact historical offsets so rush-hour/heating curves align cleanly, and dropped 12 partial (<24h) boundary days.",
        "2. Physical Impossibility Caught: Found 6 raw hours where PM2.5 > PM10. Flagged pm_consistency_fixed=1 and enforced PM10 = max(PM10, PM2.5).",
        "3. Circular Wind Direction Bug: Averaging 359° and 1° naively yields 180°. Converted km/h → m/s and decomposed wind into (u, v) vectors before daily aggregation.",
        "4. Smart Outlier Handling (Dust vs. Smog): Never deleted extreme winter peaks! Separated 3,460 natural desert-dust hours (Dust ≥ 50 or PM2.5/PM10 < 0.35) from 6,373 combustion-smog hours.",
        "5. World Bank Missingness (8.1% nulls): Recent 2023–2025 macro indicators are unpublished. Preserved exact nulls in panel and built a provenance-tracked latest-valid-year table.",
        "6. Domain Features Engineered: Heating Degree Days (max(0, 18°C - T)), Dew-Point Depression, Calm-Wind Trap (<2 m/s), SO2/NO2 coal-vs-traffic ratio, and official Oct 15–Apr 15 heating season flag.",
    ], 0.65, 1.35, 12.0, 5.6, font_size=13.5)
    set_notes(s4, "[2:45–4:15] This slide shows why wrangling matters. Most people forget Kazakhstan unified its timezone from UTC+6 to UTC+5 on March 1, 2024—affecting 50,970 rows! I also caught 6 physical PM2.5 > PM10 violations, fixed circular wind averaging using u/v vectors, kept extreme smog outliers instead of blindly dropping them, and handled 8.1% World Bank nulls honestly without fabricating numbers.")

    # SLIDE 5: RQ1 CITY BURDEN (4:15 - 5:15)
    add_chart_slide(
        prs, 5, "4. Exploratory Analysis — RQ1",
        "Almaty Bears the Heaviest Burden: 70% of Days Exceed WHO Limits",
        "fig01_city_pm25_overview.png",
        [
            "Kruskal-Wallis Test Across 6 Cities: H = 2,101.2 (p < 0.001) — city location is a massive determinant of exposure.",
            "Almaty averages 22.63 µg/m³ (69.9% days > WHO 15 µg/m³; 14.1% severe > 35 µg/m³); Shymkent is #2 (15.27 µg/m³, 37.8% > WHO).",
        ],
        "[4:15–5:15] Moving into EDA: Almaty stands completely apart. Nearly 70% of all days over three years exceed the WHO 24-hour guideline of 15 micrograms per cubic meter, and 14.1% exceed 35. Shymkent is second, while Astana, Karaganda, Aktobe, and Ust-Kamenogorsk average below 10 in CAMS grid data.",
    )

    # SLIDE 6: RQ2 SEASONALITY WALL (5:15 - 6:15)
    add_chart_slide(
        prs, 6, "4. Exploratory Analysis — RQ2",
        "The Winter Smog Wall: Nov–Feb Dominates Annual Exposure",
        "fig02_monthly_seasonality_heatmap.png",
        [
            "Almaty Winter Mean = 35.39 µg/m³ (2.47× Summer's 14.35 µg/m³); Shymkent Winter = 23.96 µg/m³ (2.61× Summer).",
            "Notice Astana & Aktobe stay flat or dip in winter—cold alone does NOT create smog without trapped air!",
        ],
        "[5:15–6:15] This monthly heatmap reveals the winter smog wall. Almaty jumps from 14.35 in summer to 35.39 in winter—nearly 2.5 times higher. Yet Astana is actually cleaner in winter than in spring! Why? We test heating and wind next.",
    )

    # SLIDE 7: HEATING SEASON HYPOTHESIS TESTS (6:15 - 7:15)
    add_chart_slide(
        prs, 7, "5. Statistical Testing — RQ2",
        "Heating Season Surges PM2.5 (1.40×) & Coal Marker SO2",
        "fig03_heating_vs_nonheating.png",
        [
            "Heating vs. Non-Heating PM2.5: 14.30 vs. 10.25 µg/m³ (Welch t = 18.64, Mann-Whitney p = 3.2×10⁻¹⁷, Cohen's d = 0.46).",
            "Chi-Square Test: WHO exceedance jumps from 13.2% to 36.0% in heating season (χ² = 458.7, p < 10⁻¹⁰¹, Cramér's V = 0.264). Almaty SO2 averages 60.65 µg/m³ (4.6× Astana).",
        ],
        "[6:15–7:15] Both parametric Welch t-test and non-parametric Mann-Whitney U confirm a massive heating-season surge. More importantly, look at Panel B: Sulfur Dioxide—the direct chemical fingerprint of coal combustion—averages 60.65 in Almaty, nearly five times Astana's level.",
    )

    # SLIDE 8: CHEMICAL FINGERPRINT & WEEKDAY TEST (7:15 - 8:15)
    add_chart_slide(
        prs, 8, "5. Source Fingerprinting — RQ3",
        "Not Just Rush Hour: Overnight Coal Heating + Basin Inversion",
        "fig04_diurnal_chemical_fingerprint.png",
        [
            "Weekday vs. Weekend Test: 12.26 vs. 12.32 µg/m³ (Mann-Whitney p = 0.458 — NOT significant!). Commuter traffic alone cannot explain winter smog.",
            "Diurnal Cycle (Panel A): PM2.5 & SO2 spike together after 18:00 under nighttime inversions; Panel B separates Almaty combustion smog from Shymkent/Aktobe dust.",
        ],
        "[7:15–8:15] Here is one of our strongest findings for policymakers. If commuter cars were the main winter culprit, weekends would be cleaner. They are not: weekday and weekend PM2.5 are statistically identical (p = 0.458). Instead, Panel A shows PM2.5 and coal-linked SO2 rising together after 6 PM as stoves burn under nighttime inversions.",
    )

    # SLIDE 9: WIND SHIELD & OLS DIAGNOSTICS (8:15 - 9:30)
    add_chart_slide(
        prs, 9, "5. Meteorology & Regression — RQ4",
        "The Astana Wind Shield vs. Almaty Mountain Trap",
        "fig05_wind_temp_stagnation.png",
        [
            "Astana vs. Almaty Winter: Astana winds average 3.79 m/s vs. Almaty's 1.44 m/s (calm trap < 2 m/s), cutting winter PM2.5 by 4.3× (p < 0.001).",
            "Spearman Correlations: PM2.5 correlates strongly with SO2 (+0.53), NO2 (+0.65), and negatively with wind speed (-0.42).",
        ],
        "[8:15–9:30] Why does freezing Astana stay clean while warmer Almaty chokes? Wind. Above 2 meters per second, wind flushes pollutants out of the city. Astana sits on open steppe with 3.79 m/s average wind; Almaty sits in a mountain basin averaging 1.44 m/s.",
    )

    # SLIDE 10: OLS ASSUMPTION CHECKS (9:30 - 10:30)
    add_chart_slide(
        prs, 10, "5. Statistical Rigor — Assumption Checks",
        "Multivariate OLS on log(PM2.5) + Fixing Real Diagnostics",
        "fig06_ols_diagnostics.png",
        [
            "Multicollinearity Fix: Raw pressure collided with Almaty's 800m elevation (VIF = 17.63). City-centering pressure cut max VIF to 4.31 (Adj. R² = 0.455).",
            "Why Move to ML: Breusch-Pagan (p < 0.001) required HC3 robust SEs; Durbin-Watson = 0.736 showed strong daily autocorrelation → motivates time-series ML!",
        ],
        "[9:30–10:30] Instead of blindly trusting OLS, I checked its assumptions. First, surface pressure had a VIF of 17.63 because Almaty sits at 800 meters elevation—centering pressure by city fixed VIF to 4.31. Second, Breusch-Pagan showed heteroskedasticity so I used HC3 robust errors. Third, Durbin-Watson was 0.736, proving strong day-to-day autocorrelation and mathematically justifying our time-series ML model.",
    )

    # SLIDE 11: ADVANCED ML FORECASTING (10:30 - 11:45)
    add_chart_slide(
        prs, 11, "6. Advanced Part — 24h ML Forecasting (10% Rubric)",
        "Leakage-Free 24-Hour Smog Forecaster Cuts Error by 21.7%",
        "fig08_ml_model_comparison.png",
        [
            "Strict Chronological Split: Trained on 2023–2024 (4,357 days), tested on unseen 2025 (2,190 days) + 4-fold TimeSeriesSplit CV.",
            "HistGradientBoosting beats Persistence (MAE 2.90 vs. 3.70, R² 0.810 vs. 0.693, ROC-AUC 0.980). Top drivers: Today's PM2.5 + Tomorrow's Wind & Calm Hours.",
        ],
        "[10:30–11:45] For the advanced part, I built a 24-hour early-warning forecaster with zero temporal leakage—trained strictly on 2023–2024 and evaluated on unseen 2025. HistGradientBoosting beats both Persistence and Linear Ridge, cutting MAE by 21.7% and reaching 0.810 R-squared and 0.980 ROC-AUC for severe smog alerts.",
    )

    # SLIDE 12: ALMATY 2025 FORECAST + ANOMALIES + VALIDITY AUDIT (11:45 - 13:00)
    add_chart_slide(
        prs, 12, "6. Advanced Part — Anomalies & Honest Validity Audit",
        "Almaty 2025 Early Warnings, Anomalies & Tail-Bias Check",
        "fig09_forecast_almaty_2025.png",
        [
            "Almaty Severe-Smog Alerts (>35 µg/m³): 75.0% Recall, 65.2% Precision, 0.930 ROC-AUC. Isolation Forest flagged 174 compound anomalies (98.9% in heating season).",
            "Honest Limitations: (1) Extreme peaks (>50 µg/m³) show -18.6 µg/m³ conservative bias → trigger alerts at ~28 µg/m³; (2) CAMS ~10–40 km grid smooths street-level plumes.",
        ],
        "[11:45–13:00] Here is the model running live on unseen 2025 Almaty data, alongside Isolation Forest compound smog anomalies—98.9% of which fall in the heating season. Critically, my validity audit caught two limits: extreme peaks above 50 are under-predicted by 18.6 micrograms, so health alerts should trigger around 28, and CAMS grid cells smooth hyper-local street plumes.",
    )

    # SLIDE 13: INTERACTIVE DASHBOARD + WORLD BANK CONTEXT (13:00 - 14:00)
    add_chart_slide(
        prs, 13, "7. Dashboard & Global Context (RQ5)",
        "Global Coal Context + Interactive Multi-View Dashboard",
        "tableau_dashboard2_alert_simulator_map.png",
        img_box=(0.5, 1.35, 7.5, 4.9),
        bullets_below=False,
        bullets=[
            "World Bank Benchmark: Kazakhstan's coal-heavy electricity mix keeps national PM2.5 exposure far above WHO's 5 µg/m³ annual limit and European peers.",
            "Live Dashboard Demo: Tableau packaged workbook (.twbx) with 2 dashboards: KPIs + City/Season filters + click-to-filter, and an alert-threshold slider. Backup: 5-view HTML dashboard.",
        ],
        notes="[13:00–14:00] Placing Kazakhstan in global context via the World Bank API confirms how coal-heavy power generation elevates national exposure versus European peers. [If presenting live, switch briefly for 30 seconds to Tableau or interactive_dashboard.html to filter Almaty -> Winter -> 2025.]",
    )

    # SLIDE 14: RECOMMENDATIONS & CLOSING (14:00 - 15:00)
    s14 = prs.slides.add_slide(blank)
    set_bg(s14, NAVY)
    tb = s14.shapes.add_textbox(Inches(0.7), Inches(0.55), Inches(11.8), Inches(0.8))
    p = tb.text_frame.paragraphs[0]
    p.text = "Action Plan for Kazakhstan's City Akimats"
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = WHITE

    recs = [
        ("1. Prioritize Coal-to-Gas in Mountain Basins First", "Almaty's 1.44 m/s basin winds cannot disperse coal SO2 (60.6 µg/m³). Converting CHP-2/CHP-3 and suburban coal stoves delivers the highest health return per tenge."),
        ("2. Deploy Automated 24-Hour Early-Warning Alerts", "Pair our HistGradientBoosting model (ROC-AUC 0.980) with ECMWF wind forecasts and a 28 µg/m³ alert threshold to protect schools and vulnerable residents before calm inversions."),
        ("3. Tailor Policy by Source Regime", "Combustion heating drives Almaty/Karaganda/Ust-Kamenogorsk, while warm-season dust suppression is additionally required in Shymkent and Aktobe."),
        ("4. Fuse Reanalysis with Open Street Sensors", "Calibrate CAMS forecasts against Kazhydromet & AirKaz ground monitors to eliminate extreme-tail underestimation."),
    ]
    y = 1.65
    for head, desc in recs:
        box = s14.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(y), Inches(11.9), Inches(1.1))
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(30, 41, 59)
        box.line.color.rgb = BLUE
        tb_r = s14.shapes.add_textbox(Inches(0.95), Inches(y + 0.12), Inches(11.4), Inches(0.9))
        tf_r = tb_r.text_frame
        tf_r.word_wrap = True
        pr1 = tf_r.paragraphs[0]
        pr1.text = head
        pr1.font.size = Pt(15)
        pr1.font.bold = True
        pr1.font.color.rgb = SKY
        pr2 = tf_r.add_paragraph()
        pr2.text = desc
        pr2.font.size = Pt(12)
        pr2.font.color.rgb = RGBColor(226, 232, 240)
        pr2.space_before = Pt(3)
        y += 1.28

    ft = s14.shapes.add_textbox(Inches(0.7), Inches(6.9), Inches(11.9), Inches(0.4))
    fp = ft.text_frame.paragraphs[0]
    fp.text = "Thank you! Questions?  |  Reproducible Repo + Tableau Workbook + Executed Notebook Ready"
    fp.font.size = Pt(12)
    fp.font.color.rgb = RGBColor(148, 163, 184)
    set_notes(s14, "[14:00–15:00] To close, four concrete actions for city ecology planners: prioritize coal-to-gas in low-wind mountain basins like Almaty first; deploy our 24-hour early-warning ML model with a calibrated 28 microgram threshold; tailor dust vs. heating policies by region; and calibrate reanalysis forecasts with local ground sensors. Thank you—I am ready for your questions!")

    out_pptx = SLIDES_DIR / "CSS330_Defence_Presentation.pptx"
    prs.save(str(out_pptx))
    print(f"Saved PowerPoint deck: {out_pptx} ({out_pptx.stat().st_size / 1e3:.1f} KB)")

    # Write Solo 15-Minute Defence Script + 15 Tough Professor Q&A Prep Sheet
    qa_md = """# Solo 15-Minute Defence Script & Q&A Cheat Sheet (CSS 330)

## 15-Minute Timing Plan (14 Slides)
| Time | Slides | Section | Goal |
| :--- | :---: | :--- | :--- |
| **0:00 – 1:45** | 1–2 | Hook, Audience & Headline KPIs | State the December Almaty smog hook and 3 big numbers. |
| **1:45 – 4:15** | 3–4 | Raw Sources & Wrangling Audit (25%) | Prove data is raw (3 APIs), explain March 2024 UTC+6→UTC+5 shift, wind vectors, PM2.5>PM10 fix, dust vs. smog. |
| **4:15 – 10:30** | 5–10 | EDA, Stats & OLS Diagnostics (20%) | Show Almaty 69.9% > WHO, weekday=weekend (p=0.458), Astana wind shield, VIF 17.77→4.31 fix, DW=0.736. |
| **10:30 – 13:00** | 11–12 | Advanced ML & Validity Audit (10%) | Show strict 2023–2024 → 2025 split, -21.7% MAE, ROC-AUC 0.980, 98.9% heating anomalies, honest tail-bias & grid limits. |
| **13:00 – 14:00** | 13 | Global Context & Live Dashboard (15%) | Show World Bank benchmark + 30-second live click-through in Tableau or `interactive_dashboard.html`. |
| **14:00 – 15:00** | 14 | Policy Action Plan & Close (20%) | Deliver 4 specific actions for Almaty & Astana Akimats. |

---

## 18 Tough Professor Q&A Questions (With Crisp Answers)

1. **Q: Why did you choose this dataset instead of a Kaggle CSV?**
   **A:** [Say your own reason first — e.g. you live in / visit Almaty and see the winter smog.] Then: I wanted raw data, not a pre-cleaned CSV, so I fetched 21.9 MB of raw JSON directly from 3 live CC-BY 4.0 APIs (Open-Meteo CAMS, ERA5 Weather, World Bank) so the entire pipeline runs reproducibly from scratch.

2. **Q: Explain how you handled Kazakhstan's March 1, 2024 timezone change in code.**
   **A:** I fetched all hourly data in UTC (`timezone=GMT`), then in `src/02_wrangle_and_clean.py` applied `+6 hours` before `2024-02-29 18:00 UTC` for Almaty, Astana, Shymkent, Karaganda, and Ust-Kamenogorsk, and `+5 hours` afterward (Aktobe stayed `+5`). That adjusted 50,970 rows and prevented a 1-hour shift in diurnal curves. I also dropped 12 partial (<24h) boundary days from daily averages.

3. **Q: Why didn't you remove PM2.5 outliers using the 1.5×IQR rule?**
   **A:** In air pollution, extreme winter values ARE the public health crisis—deleting them would hide Almaty's worst smog days! Instead, I audited them and used physical rules (`Dust ≥ 50` or `PM2.5/PM10 < 0.35`) to separate 3,460 desert-dust hours from 6,373 combustion-smog hours.

4. **Q: Why did you decompose wind direction into `u` and `v` vectors?**
   **A:** Wind direction is circular (0° to 360°). A naive mean of 359° and 1° gives 180° (opposite direction!). Computing `u = -speed * sin(rad)` and `v = -speed * cos(rad)` before daily averaging preserves true vector wind transport.

5. **Q: Why are Ust-Kamenogorsk and Karaganda lower here than on local street sensors like AirKaz?**
   **A:** Open-Meteo CAMS is a ~10–40 km atmospheric reanalysis grid. It captures city-scale meteorology and basin trapping cleanly, but smooths narrow street canyons and point industrial stacks. I documented this explicitly as Limitation #1 and recommended calibrating forecasts with local Kazhydromet/AirKaz sensors.

6. **Q: Why did you run BOTH a Welch t-test and a Mann-Whitney U test?**
   **A:** PM2.5 is heavily right-skewed. Running both confirms that the heating-season surge (1.40×, p < 0.001) holds under both parametric mean comparisons and non-parametric rank distributions.

7. **Q: How do you know coal heating—not just cars—drives Almaty's winter smog?**
   **A:** Three independent lines of evidence: (1) Weekday vs. weekend PM2.5 is statistically indistinguishable (`12.26` vs `12.32 µg/m³`, `p = 0.458`); (2) Almaty's mean SO2 (a coal combustion marker) is `60.65 µg/m³`—4.6× Astana's; (3) In winter, PM2.5 and SO2 rise together after 18:00 local time.

8. **Q: What happened when you checked OLS regression assumptions?**
   **A:** Three real findings: (1) Raw surface pressure had VIF = 17.63 due to Almaty's ~800m elevation; centering pressure per city cut max VIF to 4.31. (2) Breusch-Pagan (`p < 0.001`) detected heteroskedasticity, so I used HC3 robust standard errors. (3) Durbin-Watson = 0.736 showed strong daily autocorrelation, so static OLS wasn't enough and motivating our lagged time-series ML model.

9. **Q: Why did you transform the target to `log(1 + PM2.5)` in OLS and ML?**
   **A:** Daily PM2.5 is strictly positive and right-skewed. Modeling `log1p(PM2.5)` stabilizes variance, prevents negative predictions, and improves proportional accuracy across low- and high-pollution cities.

10. **Q: Why didn't you use random 80/20 train-test split for your ML model?**
    **A:** Random splitting on time series causes severe temporal leakage—tomorrow's weather and smog leak into training, inflating R² artificially. I used a strict chronological split (Train 2023–2024, Test unseen 2025) plus 4-fold expanding-window `TimeSeriesSplit` CV.

11. **Q: Why did HistGradientBoosting beat Ridge Regression?**
    **A:** Air pollution physics is non-linear across cities and regimes: Almaty stays trapped below 2 m/s on 82% of winter days (max winter wind 3.19 m/s), while Astana's calm days have 2.2× the PM2.5 of its windy days. Tree boosting captures these wind × temperature × city interactions automatically, cutting MAE from 3.44 (Ridge) to 2.90 µg/m³ and lifting R² from 0.703 to 0.810.

12. **Q: Doesn't using next-day weather variables (`fcst_wind_speed_ms`) cause data leakage?**
    **A:** It is not leakage of the target (tomorrow's PM2.5 is never an input), but it is a *perfect-forecast* assumption: I used ERA5 reanalysis of tomorrow's weather as a stand-in for the ECMWF forecast a city would get each morning. Real forecasts have errors, so real-world skill will be lower than R² = 0.810. I did not measure how much lower; that needs archived forecast data, and I list it as a limitation.

13. **Q: What did your ML validity audit find on extreme smog days?**
    **A:** On rare extreme spikes (`> 50 µg/m³`, n = 8 in 2025), the model has a `-18.63 µg/m³` mean bias (conservative under-prediction), compared to `-0.15 µg/m³` on normal days. That is why I recommend triggering municipal alerts at a calibrated threshold (`~28 µg/m³`) rather than waiting for a `35 µg/m³` point forecast.

14. **Q: How did Isolation Forest work, and how do you know its anomalies are meaningful?**
    **A:** I fit a per-city Isolation Forest (`contamination=0.03`) on standardized multi-pollutant + weather vectors (PM2.5, SO2, NO2, CO, wind, temperature) and filtered for high-PM2.5 spikes. Without ever being given the calendar date, **98.9% of the 174 flagged anomaly days** landed inside the official heating season!

15. **Q: Can I re-run your entire project from scratch right now?**
    **A:** Yes! Running `./run_all.sh` (scripts `src/01` through `src/10`) reproduces the raw download, cleaning, stats, ML models, Tableau workbook, HTML dashboard, notebook, PDF report, and slides end-to-end.

16. **Q: Your pollution numbers come from the CAMS model, not street sensors. Isn't that pre-cleaned data?**
    **A:** It is raw API output: nested JSON, UTC timestamps, km/h winds, circular wind direction, PM2.5 > PM10 violations, mixed dust and smog regimes, and a World Bank panel with 8.1% missing cells. I had to parse, join, fix the March 2024 time-zone change, aggregate, and flag regimes myself. But yes, CAMS is a model, so it has no sensor gaps and it smooths local peaks. That is why I treat the weekday/weekend test as supporting evidence only, and I rely more on the SO2 heating signal and the wind contrast.

17. **Q: Show me your dashboard. What can a planner do with it?**
    **A:** Dashboard 1: KPI tiles, City and Season filters, and clicking a city bar filters every chart. Dashboard 2: a slider sets the alert threshold; recall, precision and alert-day KPIs update live for 2025. For Almaty, 35 µg/m³ catches 75.0% of severe days; 28 µg/m³ catches 93.3% but with more false alarms (precision 46.7%).

18. **Q: Why is cold Astana cleaner if heating causes smog?**
    **A:** Heating adds emissions everywhere, but wind decides if they stay. Astana's mean wind is 3.79 m/s on open steppe; Almaty's is 1.44 m/s in a mountain basin. That is also why heating degree-days barely correlate with PM2.5 when all cities are pooled (ρ = −0.02): the coldest cities are also the windiest.
"""
    (SLIDES_DIR / "DEFENCE_SCRIPT_AND_QA.md").write_text(qa_md, encoding="utf-8")
    print("Saved slides/DEFENCE_SCRIPT_AND_QA.md")


if __name__ == "__main__":
    main()
