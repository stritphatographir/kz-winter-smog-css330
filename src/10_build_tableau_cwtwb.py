#!/usr/bin/env python3
"""
Step 10: Build a schema-validated, presentation-matched Tableau Workbook (.twb & .twbx)
using cwtwb (Tableau Workbook Engineering MCP engine).

Design matches our Atmospheric Winter Observatory presentation palette:
  - Almaty / Smog Amber:  #C2410C
  - Shymkent / Warm Ochre: #D97706
  - Karaganda / Slate:     #64748B
  - Ust-Kamenogorsk:       #475569
  - Astana / Steppe Cobalt:#1D4ED8
  - Aktobe / Pine Teal:    #0F766E
  - Canvas Paper:          #EEF2F5 / #FFFFFF
"""

import json
import zipfile
from pathlib import Path
import cwtwb
from cwtwb import TWBEditor, materialize_gallery_layout

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
DASH_DIR = ROOT / "dashboard"
DASH_DIR.mkdir(parents=True, exist_ok=True)

CSV_PATH = PROC_DIR / "kz_daily_with_ml_predictions.csv"
TEMPLATE_PATH = Path(cwtwb.__file__).parent / "references" / "empty_template.twb"

CITY_PALETTE = {
    "Almaty": "#C2410C",
    "Shymkent": "#D97706",
    "Karaganda": "#64748B",
    "Ust-Kamenogorsk": "#475569",
    "Astana": "#1D4ED8",
    "Aktobe": "#0F766E",
}

HEATING_PALETTE = {
    "Heating season (15 Oct-15 Apr)": "#C2410C",
    "Non-heating season": "#1D4ED8",
}
OUTCOME_PALETTE = {
    "Caught (alert on a severe day)": "#15803D",
    "Missed severe day": "#C2410C",
    "False alarm": "#94A3B8",
}

REGIME_PALETTE = {
    "Severe (>35)": "#C2410C",
    "Above WHO (15-35)": "#D97706",
    "Safe (<=15)": "#15803D",
}


def _drop_worksheet(editor, name):
    """Remove an unused worksheet and its window (the template's blank 'Sheet 1')."""
    ws_root = editor.root.find("worksheets")
    for ws in list(ws_root.findall("worksheet")):
        if ws.get("name") == name:
            ws_root.remove(ws)
    win_root = editor.root.find("windows")
    if win_root is not None:
        for w in list(win_root.findall("window")):
            if w.get("name") == name:
                win_root.remove(w)


# Explicit Tableau types. cwtwb's CSV sniffer guesses wrong on this file:
# it reads year/month/day_of_week/hours_in_day as DATE and pred_hgb/pred_ridge
# (empty for 2023-2024) as STRING, which breaks every forecast/alert calc.
INT_DIMENSIONS = {"year", "month", "day_of_week", "hours_in_day", "is_weekend"}
STRING_FIELDS = {"year_month"}
DATE_FIELDS = {"date", "date_local"}
SEMANTIC = {"lat": "[Geographical].[Latitude]", "lon": "[Geographical].[Longitude]"}


def _csv_fields():
    """Build the Tableau field list from pandas dtypes (no guessing)."""
    import pandas as pd

    df = pd.read_csv(CSV_PATH, nrows=5000)
    fields = []
    for col, dt in df.dtypes.items():
        if col in DATE_FIELDS:
            f = {"datatype": "date", "role": "dimension", "field_type": "ordinal"}
        elif col in STRING_FIELDS or not pd.api.types.is_numeric_dtype(dt):
            f = {"datatype": "string", "role": "dimension", "field_type": "nominal"}
        elif col in INT_DIMENSIONS:
            f = {"datatype": "integer", "role": "dimension", "field_type": "ordinal"}
        elif pd.api.types.is_integer_dtype(dt):
            f = {"datatype": "integer", "role": "measure", "field_type": "quantitative"}
        else:
            f = {"datatype": "real", "role": "measure", "field_type": "quantitative"}
        f["name"] = col
        f["semantic_role"] = SEMANTIC.get(col, "")
        fields.append(f)
    return fields


def _apply_geo_roles(editor):
    """lat/lon get Tableau Latitude/Longitude roles so the map draws on a basemap.
    City gets no geocoding role: the map uses the real coordinates, so Tableau
    never has to guess where "Ust-Kamenogorsk" is."""
    editor.set_field_geographic_role("city", "")
    for field in ("lat", "lon"):
        editor.set_field_format(field, "0.00")  # creates the datasource <column>
        col = editor._datasource.find(f"column[@name='[{field}]']")
        col.set("semantic-role", SEMANTIC[field])


def _check_types(editor):
    """Fail the build if a key field has the wrong Tableau type or role."""
    want = {
        "year": "integer", "month": "integer", "pred_hgb": "real", "pm2_5_mean": "real",
        "lat": "real", "lon": "real", "date": "date", "city": "string",
    }
    got = {}
    for mr in editor._datasource.iter("metadata-record"):
        if mr.get("class") == "column":
            got[mr.findtext("remote-name")] = mr.findtext("local-type")
    bad = {k: got.get(k) for k, v in want.items() if got.get(k) != v}
    assert not bad, f"Wrong Tableau field types: {bad}"
    roles = {
        (c.get("name") or "").strip("[]"): c.get("semantic-role")
        for c in editor._datasource.findall("column")
    }
    assert roles.get("lat") == SEMANTIC["lat"] and roles.get("lon") == SEMANTIC["lon"], roles


FIELD_CAPTIONS = {
    "city": "City",
    "season": "Season",
    "pm2_5_mean": "PM2.5 (µg/m³)",
    "so2_mean": "SO2 (µg/m³)",
    "wind_speed_ms": "Wind speed (m/s)",
    "temp_mean_c": "Temperature (°C)",
    "lat": "Latitude",
    "lon": "Longitude",
    "date": "Date",
}


def _set_captions(editor):
    """Readable names so axis titles, legends and tooltips do not show raw column names."""
    for col in editor.root.iter("column"):
        local = (col.get("name") or "").strip("[]")
        if local in FIELD_CAPTIONS and not col.get("caption"):
            col.set("caption", FIELD_CAPTIONS[local])
        elif local in FIELD_CAPTIONS and col.get("caption") == local:
            col.set("caption", FIELD_CAPTIONS[local])


INK = "#132230"
MUTED = "#5B6770"
# cwtwb writes Excel-style formats ("0.0"). Tableau needs its own number codes,
# otherwise every value shows with two or more decimals.
TABLEAU_FORMATS = {
    "0": "n#,##0",
    "#,##0": "n#,##0",
    "0.0": "n#,##0.0",
    "0.00": "n#,##0.00",
    "+0.0;-0.0;0.0": "n+#,##0.0;-#,##0.0",
}
MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
def _fix_number_formats(editor):
    for el in editor.root.iter():
        fmt = el.get("default-format")
        if fmt in TABLEAU_FORMATS:
            el.set("default-format", TABLEAU_FORMATS[fmt])
def _month_aliases(editor):
    """Show month numbers 1-12 as Jan-Dec. Order stays numeric, so Dec is last."""
    from lxml import etree
    for col in editor.root.iter("column"):
        if col.get("name") == "[month]" and col.find("aliases") is None:
            col.set("caption", "Month")
            al = etree.SubElement(col, "aliases")
            for i, m in enumerate(MONTH_ABBR, start=1):
                a = etree.SubElement(al, "alias")
                a.set("key", str(i))
                a.set("value", m)
def _title(editor, ws, text):
    """Compact worksheet title: the default title font is too big for a 1400x900 dashboard."""
    editor.set_worksheet_rich_title(ws, [{"text": text, "fontsize": "11", "bold": True, "fontcolor": INK}])
def _make_map(editor, ws):
    """Lat/lon measures alone draw a scatter plot. A <mapsources> block makes Tableau
    draw them on its background map."""
    view = editor._find_worksheet(ws).find("table/view")
    editor._setup_mapsources(view)
def _fix_threshold_line(editor, ws):
    """cwtwb puts the reference line on the 'All' pane, which Tableau ignores on a
    dual-axis chart. Move it to the forecast pane and copy the LOD field there."""
    import copy
    panes = editor._find_worksheet(ws).find("table/panes").findall("pane")
    base = [p for p in panes if p.get("id") is None][0]
    ref = base.find("reference-line")
    lod = base.find("encodings/lod")
    target = [p for p in panes if p.get("id") == "2"][0]
    for p in panes:
        if p.get("id") in ("1", "2") and lod is not None:
            enc = p.find("encodings")
            if enc is None:
                from lxml import etree
                enc = etree.Element("encodings")
                p.find("mark").addnext(enc)
            enc.append(copy.deepcopy(lod))
    base.remove(ref)
    style = target.find("style")
    (style.addprevious if style is not None else target.append)(ref)
def _story_numbers():
    """Numbers for the dashboard captions, computed from the same CSV Tableau reads."""
    import pandas as pd

    d = pd.read_csv(CSV_PATH)
    by = d.groupby("city").agg(pm=("pm2_5_mean", "mean"), who=("exceeds_who_15", "mean"))
    t = d[d["year"] == 2025]

    def alert(g, thr):
        sev, al = g["pm2_5_mean"] > 35, g["pred_hgb"] >= thr
        return 100 * (sev & al).sum() / sev.sum(), 100 * (sev & al).sum() / al.sum()

    alm = t[t["city"] == "Almaty"]
    n = {
        "alm_pm": by.loc["Almaty", "pm"], "ast_pm": by.loc["Astana", "pm"],
        "alm_who": 100 * by.loc["Almaty", "who"],
        "a35": alert(alm, 35), "a28": alert(alm, 28), "all28": alert(t, 28),
    }
    n["ratio"] = n["alm_pm"] / n["ast_pm"]
    print("Caption numbers:", {k: (tuple(round(x, 1) for x in v) if isinstance(v, tuple) else round(v, 1)) for k, v in n.items()})
    return n


def main():
    n = _story_numbers()
    print("Initializing cwtwb TWBEditor from clean template...")
    editor = TWBEditor(TEMPLATE_PATH, clear_existing_content=True)

    # Connect to our real cleaned + ML-enriched daily dataset
    editor.set_csv_connection(str(CSV_PATH.resolve()), delimiter=",", fields=_csv_fields())
    _apply_geo_roles(editor)
    _check_types(editor)

    # Number formatting
    editor.set_field_format("pm2_5_mean", "0.0")
    editor.set_field_format("so2_mean", "0.0")
    editor.set_field_format("wind_speed_ms", "0.00")
    editor.set_field_format("pred_hgb", "0.0")

    # Interactive Parameter (matches Slide 10 ML Alert Trigger Simulator!)
    editor.add_parameter(
        name="Alert Threshold (ug/m3)",
        datatype="real",
        default_value="28",
        domain_type="range",
        min_value="20",
        max_value="40",
        granularity="1",
        default_format="0",
    )

    # Validated Calculated Fields
    editor.add_calculated_field(
        "WHO Exceedance Rate (%)",
        "100 * AVG([exceeds_who_15])",
        datatype="real",
        role="measure",
        default_format="0.0",
    )
    editor.add_calculated_field(
        "Severe Smog Rate (%)",
        "100 * AVG([exceeds_severe_35])",
        datatype="real",
        role="measure",
        default_format="0.0",
    )
    editor.add_calculated_field(
        "Heating Season Label",
        'IF [is_heating_season] = 1 THEN "Heating season (15 Oct-15 Apr)" ELSE "Non-heating season" END',
        datatype="string",
        role="dimension",
    )
    editor.add_calculated_field(
        "Smog Regime Label",
        'IF [pm2_5_mean] > 35 THEN "Severe (>35)" ELSEIF [pm2_5_mean] > 15 THEN "Above WHO (15-35)" ELSE "Safe (<=15)" END',
        datatype="string",
        role="dimension",
    )
    editor.add_calculated_field(
        "Forecast Residual (ug/m3)",
        "[pm2_5_mean] - [pred_hgb]",
        datatype="real",
        role="measure",
        default_format="+0.0;-0.0;0.0",
    )
    editor.add_calculated_field(
        "Anomaly Count",
        "SUM([is_anomaly])",
        datatype="integer",
        role="measure",
        default_format="#,##0",
    )

    # Brand-aligned datasource color palettes (matches presentation exactly!)
    editor.set_datasource_color_palette("city", CITY_PALETTE)
    editor.set_datasource_color_palette("Heating Season Label", HEATING_PALETTE)
    editor.set_datasource_color_palette("Smog Regime Label", REGIME_PALETTE)

    def kpi_tile(ws_name, measure, caption, unit, col_hex):
        """KPI tile = one text mark: small grey caption, big coloured number, unit.
        The caption sits inside the label, so the dashboard zone hides the sheet title."""
        editor.add_worksheet(ws_name)
        editor.configure_chart(
            ws_name,
            mark_type="Text",
            label=measure,
            label_runs=[
                {"text": caption, "fontsize": "10", "fontcolor": MUTED, "fontalignment": "1"},
                {"text": "\n"},
                {"field": measure, "fontsize": "24", "bold": True, "fontcolor": col_hex, "fontalignment": "1"},
                {"text": unit, "fontsize": "11", "fontcolor": MUTED, "fontalignment": "1"},
            ],
        )
        editor.set_worksheet_title(ws_name, caption)
        editor.configure_worksheet_style(
            ws_name, background_color="#FFFFFF", hide_axes=True, hide_gridlines=True,
            hide_borders=True, hide_zeroline=True,
        )

    # ================== 4 EXECUTIVE KPI WORKSHEETS ==================
    kpi_specs = [
        ("KPI - Mean PM2.5", "AVG(pm2_5_mean)", "Mean daily PM2.5", " µg/m³", "#C2410C"),
        ("KPI - WHO Exceedance %", "WHO Exceedance Rate (%)", "Days above WHO 15 µg/m³", " %", "#D97706"),
        ("KPI - Mean Coal SO2", "AVG(so2_mean)", "Mean daily SO2 (coal marker)", " µg/m³", INK),
        ("KPI - Mean Wind Speed", "AVG(wind_speed_ms)", "Mean wind speed", " m/s", "#1D4ED8"),
    ]
    for spec in kpi_specs:
        kpi_tile(*spec)

    # ================== ANALYTICAL WORKSHEETS ==================
    # 1. City PM2.5 Burden (sorted horizontal bar + city palette)
    ws_city = "City PM2.5 & WHO Burden"
    editor.add_worksheet(ws_city)
    editor.configure_chart(
        ws_city,
        mark_type="Bar",
        columns=["AVG(pm2_5_mean)"],
        rows=["city"],
        color="city",
        label="AVG(pm2_5_mean)",
        sort_descending="AVG(pm2_5_mean)",
        tooltip=["city", "AVG(pm2_5_mean)", "WHO Exceedance Rate (%)", "Severe Smog Rate (%)", "AVG(so2_mean)", "AVG(wind_speed_ms)"],
        color_map=CITY_PALETTE,
    )
    _title(editor, ws_city, "Mean PM2.5 by city, 2023–2025 (µg/m³) — click a bar to filter")
    editor.configure_worksheet_style(ws_city, background_color="#FFFFFF", hide_gridlines=True, hide_borders=True)

    # 2. Monthly Winter Smog Wall (City x Month heatmap; month 1-12 aliased to Jan-Dec)
    ws_heat = "Monthly Winter Smog Wall"
    editor.add_worksheet(ws_heat)
    editor.configure_chart(
        ws_heat,
        mark_type="Square",
        columns=["month"],
        rows=["city"],
        color="AVG(pm2_5_mean)",
        label="AVG(pm2_5_mean)",
        sort_descending="AVG(pm2_5_mean)",
        tooltip=["city", "month", "AVG(pm2_5_mean)", "AVG(so2_mean)", "AVG(temp_mean_c)"],
    )
    _title(editor, ws_heat, "The winter smog wall: mean PM2.5 (µg/m³) by city and month")
    editor.configure_worksheet_style(
        ws_heat, background_color="#FFFFFF", hide_gridlines=True, hide_borders=True,
        color_style={"field": "AVG(pm2_5_mean)", "palette": "orange_10_0"},
    )

    # 3. Wind Shield vs Basin Trap (scatter, one dot = one city-day)
    ws_wind = "Wind Shield vs Basin Trap"
    editor.add_worksheet(ws_wind)
    editor.configure_chart(
        ws_wind,
        mark_type="Circle",
        columns=["AVG(wind_speed_ms)"],
        rows=["AVG(pm2_5_mean)"],
        color="city",
        detail="DAYTRUNC(date)",
        tooltip=["city", "date", "AVG(pm2_5_mean)", "AVG(wind_speed_ms)", "AVG(temp_mean_c)"],
        color_map=CITY_PALETTE,
    )
    _title(editor, ws_wind, "Calm air traps smog: one dot = one city-day")
    editor.configure_worksheet_style(ws_wind, background_color="#FFFFFF", hide_borders=True)

    # 4. Heating Season Coal SO2 (side-by-side horizontal bars; colour = season)
    ws_so2 = "Heating Season Coal SO2"
    editor.add_worksheet(ws_so2)
    editor.configure_chart(
        ws_so2,
        mark_type="Bar",
        columns=["AVG(so2_mean)"],
        rows=["city", "Heating Season Label"],
        color="Heating Season Label",
        label="AVG(so2_mean)",
        sort_descending="AVG(so2_mean)",
        tooltip=["city", "Heating Season Label", "AVG(so2_mean)", "AVG(pm2_5_mean)"],
        color_map=HEATING_PALETTE,
    )
    _title(editor, ws_so2, "Coal signature: SO2 (µg/m³), heating season (orange) vs. rest of year (blue)")
    editor.configure_worksheet_style(
        ws_so2, background_color="#FFFFFF", hide_borders=True, hide_gridlines=True,
        hide_row_label="Heating Season Label",
    )

    # 5. Dual-axis 24h ML forecast vs actual PM2.5 (2025 held-out test year only)
    editor.add_calculated_field(
        "Actual PM2.5",
        "IF [year] = 2025 THEN [pm2_5_mean] END",
        datatype="real",
        role="measure",
        default_format="0.0",
    )
    editor.add_calculated_field(
        "24h Forecast PM2.5",
        "IF [year] = 2025 THEN [pred_hgb] END",
        datatype="real",
        role="measure",
        default_format="0.0",
    )
    ws_fcst = "24h ML Forecast vs Actual"
    editor.add_worksheet(ws_fcst)
    editor.configure_dual_axis(
        ws_fcst,
        mark_type_1="Line",
        mark_type_2="Line",
        columns=["DAYTRUNC(date)"],
        rows=["AVG(Actual PM2.5)", "AVG(24h Forecast PM2.5)"],
        dual_axis_shelf="rows",
        filters=[{"column": "year", "values": [2025]}],
        synchronized=True,
        mark_color_1=INK,
        mark_color_2="#C2410C",
        show_labels=False,
    )
    # cwtwb writes the member as the string "2025"; year is an integer field.
    for gf in editor._find_worksheet(ws_fcst).iter("groupfilter"):
        if gf.get("level") == "[none:year:ok]" and gf.get("member") == '"2025"':
            gf.set("member", "2025")
    _title(
        editor, ws_fcst,
        "2025 test year, daily PM2.5 (µg/m³): actual (dark) vs. 24h forecast (orange); dashed line = alert threshold",
    )
    editor.configure_worksheet_style(ws_fcst, background_color="#FFFFFF", hide_borders=True)

    # 6. Kazakhstan map (lat/lon roles + map source -> Tableau background map)
    ws_map = "Kazakhstan Air Quality Map"
    editor.add_worksheet(ws_map)
    editor.configure_chart(
        ws_map,
        mark_type="Circle",
        columns=["AVG(lon)"],
        rows=["AVG(lat)"],
        color="AVG(pm2_5_mean)",
        size="AVG(pm2_5_mean)",
        label="city",
        detail="city",
        tooltip=["city", "AVG(pm2_5_mean)", "AVG(so2_mean)", "AVG(wind_speed_ms)", "WHO Exceedance Rate (%)"],
    )
    _make_map(editor, ws_map)
    _title(editor, ws_map, "Where it hurts: circle size and colour = mean PM2.5 (click a city to filter)")
    editor.configure_worksheet_style(
        ws_map, background_color="#FFFFFF", hide_borders=True,
        color_style={"field": "AVG(pm2_5_mean)", "palette": "orange_10_0"},
    )

    # 7. Alert-threshold simulator (driven live by the parameter slider)
    thr = "[Parameters].[Alert Threshold (ug/m3)]"
    editor.add_calculated_field(
        "Alert Recall (%)",
        f"100 * SUM(IF [year] = 2025 AND [pm2_5_mean] > 35 AND [pred_hgb] >= {thr} THEN 1 ELSE 0 END)"
        " / SUM(IF [year] = 2025 AND [pm2_5_mean] > 35 THEN 1 ELSE 0 END)",
        datatype="real",
        role="measure",
        default_format="0.0",
    )
    editor.add_calculated_field(
        "Alert Precision (%)",
        f"100 * SUM(IF [year] = 2025 AND [pm2_5_mean] > 35 AND [pred_hgb] >= {thr} THEN 1 ELSE 0 END)"
        f" / SUM(IF [year] = 2025 AND [pred_hgb] >= {thr} THEN 1 ELSE 0 END)",
        datatype="real",
        role="measure",
        default_format="0.0",
    )
    editor.add_calculated_field(
        "Alerts Issued (days)",
        f"SUM(IF [year] = 2025 AND [pred_hgb] >= {thr} THEN 1 ELSE 0 END)",
        datatype="integer",
        role="measure",
        default_format="#,##0",
    )
    # Threshold line on the forecast chart: it moves with the slider.
    editor.add_calculated_field(
        "Alert Threshold Line",
        thr,
        datatype="real",
        role="measure",
        default_format="0",
    )
    editor.add_reference_line(
        ws_fcst,
        axis_field="AVG(24h Forecast PM2.5)",
        value_field="AVG(Alert Threshold Line)",
        scope="per-table",
        formula="average",
        label_type="custom",
        label="Alert threshold",
        tooltip="Alert threshold = <Value> µg/m³",
    )
    editor.configure_reference_line_style(
        ws_fcst, "refline0", {"stroke-color": "#C2410C", "line-pattern-only": "dashed", "stroke-size": 2}
    )
    _fix_threshold_line(editor, ws_fcst)

    # 8. Alert outcome per city: what the chosen threshold means in days
    editor.add_calculated_field(
        "Alert Outcome",
        f'IF [year] = 2025 THEN (IF [pm2_5_mean] > 35 AND [pred_hgb] >= {thr} THEN "Caught (alert on a severe day)" '
        f'ELSEIF [pm2_5_mean] > 35 THEN "Missed severe day" '
        f'ELSEIF [pred_hgb] >= {thr} THEN "False alarm" END) END',
        datatype="string",
        role="dimension",
    )
    editor.add_calculated_field(
        "Outcome Days",
        f"IF [year] = 2025 AND ([pm2_5_mean] > 35 OR [pred_hgb] >= {thr}) THEN 1 ELSE 0 END",
        datatype="integer",
        role="measure",
        default_format="#,##0",
    )
    editor.set_datasource_color_palette("Alert Outcome", OUTCOME_PALETTE)
    ws_out = "Alert Outcomes by City"
    editor.add_worksheet(ws_out)
    editor.configure_chart(
        ws_out,
        mark_type="Bar",
        columns=["SUM(Outcome Days)"],
        rows=["city"],
        color="Alert Outcome",
        label="SUM(Outcome Days)",
        sort_descending="SUM(Outcome Days)",
        filters=[{"column": "Alert Outcome", "values": list(OUTCOME_PALETTE)}],
        tooltip=["city", "Alert Outcome", "SUM(Outcome Days)"],
        color_map=OUTCOME_PALETTE,
    )
    _title(editor, ws_out, "2025 days per city: caught (green), missed (orange), false alarm (grey)")
    editor.configure_worksheet_style(ws_out, background_color="#FFFFFF", hide_borders=True, hide_gridlines=True)

    alert_specs = [
        ("KPI - Alert Recall", "Alert Recall (%)", "Severe days caught (recall)", " %", "#15803D"),
        ("KPI - Alert Precision", "Alert Precision (%)", "Alerts that were real (precision)", " %", "#1D4ED8"),
        ("KPI - Alerts Issued", "Alerts Issued (days)", "Alert days issued in 2025", " days", "#C2410C"),
    ]
    for spec in alert_specs:
        kpi_tile(*spec)

    # Shared interactive filters across all views
    editor.add_shared_filter("city", all_members=True)
    editor.add_shared_filter("season", all_members=True)

    # Drop the empty default "Sheet 1" left by the template
    _drop_worksheet(editor, "Sheet 1")

    kpi_names = [k[0] for k in kpi_specs]
    alert_names = [k[0] for k in alert_specs]
    CARD = {"background-color": "#FFFFFF", "margin": "4"}

    def sheet(name, **kw):
        return {"type": "worksheet", "name": name, "fit": "entire", "show_title": True, "style": CARD, **kw}

    def kpi_row(names):
        return {
            "type": "container", "direction": "horizontal", "fixed_size": 95,
            "children": [sheet(n, show_title=False) for n in names],
        }

    def header(title, story):
        return [
            {"type": "text", "text": title, "fixed_size": 40, "font_size": "16", "bold": True, "font_color": INK},
            {"type": "text", "text": story, "fixed_size": 50, "font_size": "11", "font_color": MUTED},
        ]

    def side_panel(title, controls, note):
        return {
            "type": "container",
            "direction": "vertical",
            "fixed_size": 220,
            "style": CARD,
            "children": [{"type": "text", "text": title, "fixed_size": 30, "font_size": "12", "bold": True, "font_color": INK}]
            + controls
            + [{"type": "text", "text": note, "font_size": "10", "font_color": MUTED, "fixed_size": 170}, {"type": "empty"}],
        }

    # ================== DASHBOARD 1: EXECUTIVE OVERVIEW ==================
    layout_exec = {
        "type": "container",
        "direction": "vertical",
        "style": {"background-color": "#EEF2F5"},
        "children": header(
            "The Winter Smog Trap: PM2.5 in 6 Kazakhstan cities, 2023–2025 (WHO 24h guideline = 15 µg/m³)",
            f"For Almaty & Astana Akimat planners. Almaty breathes {n['ratio']:.1f}x the PM2.5 of Astana "
            f"({n['alm_pm']:.1f} vs {n['ast_pm']:.1f} µg/m³) and is above the WHO guideline on {n['alm_who']:.1f}% of days. "
            "The smog is a winter, coal-heating, low-wind problem: see the Nov–Feb wall and the SO2 jump in the heating season.",
        )
        + [
            {
                "type": "container",
                "direction": "horizontal",
                "children": [
                    side_panel(
                        "Filters",
                        [
                            {"type": "filter", "worksheet": ws_city, "field": "city", "mode": "checkdropdown", "fixed_size": 60},
                            {"type": "filter", "worksheet": ws_city, "field": "season", "mode": "checkdropdown", "fixed_size": 60},
                        ],
                        "How to read: click a city bar to filter every view on this page. "
                        "Click empty space to clear. Values are daily means of hourly CAMS model data "
                        "(Open-Meteo), not ground sensors.",
                    ),
                    {
                        "type": "container",
                        "direction": "vertical",
                        "weight": 1,
                        "children": [
                            kpi_row(kpi_names),
                            # Fixed height: without it Tableau re-sizes the rows when a filter
                            # removes marks, and the layout jumps on every click.
                            {"type": "container", "direction": "horizontal", "fixed_size": 320,
                             "children": [sheet(ws_city, weight=2), sheet(ws_heat, weight=3)]},
                            {"type": "container", "direction": "horizontal", "weight": 1,
                             "children": [sheet(ws_wind, weight=2), sheet(ws_so2, weight=3)]},
                        ],
                    },
                ],
            },
        ],
    }
    dash1 = "1. Executive Overview — Winter Smog Trap"
    editor.add_dashboard(
        dash1, width=1400, height=900, layout=layout_exec, worksheet_names=kpi_names + [ws_city, ws_heat, ws_wind, ws_so2]
    )

    # ================== DASHBOARD 2: ML ALERT SIMULATOR + MAP ==================
    layout_ml = {
        "type": "container",
        "direction": "vertical",
        "style": {"background-color": "#EEF2F5"},
        "children": header(
            "24-hour early warning: set the alert threshold, see what it catches (severe day = PM2.5 > 35 µg/m³)",
            "Decision for planners: a lower threshold catches more severe days but sends more false alarms. "
            f"Almaty 2025: 35 µg/m³ catches {n['a35'][0]:.1f}% of severe days ({n['a35'][1]:.1f}% of alerts real); "
            f"28 µg/m³ catches {n['a28'][0]:.1f}% ({n['a28'][1]:.1f}% real). Forecast = gradient-boosting model on CAMS model data.",
        )
        + [
            {
                "type": "container",
                "direction": "horizontal",
                "children": [
                    side_panel(
                        "Alert rule",
                        [
                            {"type": "paramctrl", "parameter": "Alert Threshold (ug/m3)", "mode": "slider", "fixed_size": 70},
                            {"type": "filter", "worksheet": ws_fcst, "field": "city", "mode": "checkdropdown", "fixed_size": 60},
                        ],
                        "Pick Almaty in City to match the report. "
                        f"All 6 cities at 28 µg/m³: recall {n['all28'][0]:.1f}%, precision {n['all28'][1]:.1f}%. "
                        "Click a map circle to filter this page. The City filter is shared with page 1.",
                    ),
                    {
                        "type": "container",
                        "direction": "vertical",
                        "weight": 1,
                        "children": [
                            kpi_row(alert_names),
                            sheet(ws_fcst, weight=1),
                            {"type": "container", "direction": "horizontal", "fixed_size": 290,
                             "children": [sheet(ws_map, weight=1), sheet(ws_out, weight=1)]},
                        ],
                    },
                ],
            },
        ],
    }
    dash2 = "2. ML Alert Simulator & Map"
    editor.add_dashboard(
        dash2, width=1400, height=900, layout=layout_ml, worksheet_names=alert_names + [ws_fcst, ws_map, ws_out]
    )

    # Click-to-filter interactions
    editor.add_dashboard_action(
        dash1, "filter", source_sheet=ws_city, target_sheets=[ws_heat, ws_wind, ws_so2] + kpi_names,
        fields=["city"], caption="Click city bar -> filter all views", clear_behavior="show-all",
    )
    editor.add_dashboard_action(
        dash2, "filter", source_sheet=ws_map, target_sheets=[ws_fcst, ws_out] + alert_names,
        fields=["city"], caption="Click map city -> filter forecast & alerts", clear_behavior="show-all",
    )

    editor.set_active_dashboard(dash1)
    _set_captions(editor)
    _month_aliases(editor)
    _fix_number_formats(editor)

    # Ensure <dashboards> and <windows> sit in exact Tableau XSD order after <worksheets>
    ws_el = editor.root.find("worksheets")
    db_el = editor.root.find("dashboards")
    win_el = editor.root.find("windows")
    if ws_el is not None and db_el is not None:
        editor.root.remove(db_el)
        ws_el.addnext(db_el)
        if win_el is not None:
            editor.root.remove(win_el)
            db_el.addnext(win_el)

    # Audit calculated fields & validate full Tableau XML schema
    print("Auditing calculated fields...")
    calc_audit = editor.audit_calculated_fields()
    print("  Calculated field issues:", len(calc_audit))

    print("Validating Tableau XML schema...")
    schema_res = editor.validate_schema()
    print(f"  Schema valid: {schema_res.valid} | errors: {len(schema_res.errors)}")
    if schema_res.errors:
        for e in schema_res.errors[:5]:
            print("  ERROR:", e)

    # Save .twb
    twb_out = DASH_DIR / "kz_winter_smog_dashboard.twb"
    editor.save(twb_out, validate=True)
    assert not schema_res.errors, "Tableau workbook has blocking schema errors"
    for db in editor.root.find("dashboards").findall("dashboard"):
        n_ws = len([z for z in db.iter("zone") if z.get("name") and z.get("type-v2") in (None, "NONE")])
        assert n_ws >= 5, f"Dashboard '{db.get('name')}' has only {n_ws} worksheet zones"
    print(f"Saved schema-engineered Tableau workbook: {twb_out} ({twb_out.stat().st_size / 1e3:.1f} KB)")

    # Package as self-contained .twbx (ZIP with relative Data/ CSV so Tableau opens with ZERO file prompts!)
    twb_text = twb_out.read_text(encoding="utf-8")
    abs_dir = str(PROC_DIR.resolve()).replace("\\", "/")
    twb_packaged_text = twb_text.replace(abs_dir, "Data")
    twbx_out = DASH_DIR / "kz_winter_smog_dashboard.twbx"
    with zipfile.ZipFile(twbx_out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("kz_winter_smog_dashboard.twb", twb_packaged_text.encode("utf-8"))
        zf.write(CSV_PATH, arcname="Data/kz_daily_with_ml_predictions.csv")
    print(f"Saved self-contained Tableau Packaged Workbook: {twbx_out} ({twbx_out.stat().st_size / 1e3:.1f} KB)")

    # Save audit report
    report = {
        "engine": f"cwtwb {cwtwb.__version__}",
        "worksheets": editor.list_worksheets(),
        "dashboards": editor.list_dashboards(),
        "dashboard_zone_counts": {
            d.get("name"): len(d.findall(".//zone")) for d in editor.root.find("dashboards").findall("dashboard")
        },
        "dashboard_actions": [a.get("caption") for a in editor.root.iter("action")],
        "calculated_field_issues": len(calc_audit),
        "schema_blocking_errors": [str(e) for e in schema_res.errors],
        "schema_compatibility_warnings_non_blocking": [str(w) for w in getattr(schema_res, "compatibility_warnings", [])],
    }
    (DASH_DIR / "tableau_validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
