# Solo 15-Minute Defence Script & Q&A Cheat Sheet (CSS 330)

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
