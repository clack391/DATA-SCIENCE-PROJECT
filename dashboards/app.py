#!/usr/bin/env python3
"""

Streamlit Dashboard: US Weather & Energy

- Robust path detection for data/processed
- Defensive CSV loading & normalization
- 4 polished visualizations (Map, Time Series, Correlation, Heatmap)
- Fixed: date_input default is clamped to available data range

This file contains enhanced, professional visuals:
- Geographic Overview map (green->yellow->red color scale, timestamped title)
- Time Series (dual-axis, weekends shaded)
- Correlation (scatter by city + regression, R and R^2 shown as metrics)
- Usage Patterns Heatmap (blue->red scale, annotated cells, downloadable pivot)

"""

import streamlit as st
import pandas as pd
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
from datetime import timedelta
import numpy as np

# -------------------------
# Config
# -------------------------
DEBUG = True  # set False in production
st.set_page_config(page_title="US Weather & Energy Dashboard", layout="wide", initial_sidebar_state="expanded")

# --- Polished CSS for a professional look ---
st.markdown(
    """
    <style>
    /* App font + spacing */
    .stAppViewContainer .main { font-family: Inter, 'Helvetica Neue', Arial, sans-serif; }
    h1 { font-weight: 700; }

    /* Card look for plots */
    .plot-card { background: #ffffff; border-radius: 12px; padding: 14px; box-shadow: 0 8px 30px rgba(12, 20, 30, 0.08); margin-bottom: 18px; }
    .plot-card .stPlotlyChart { padding: 0; }

    /* Sidebar controls styling */
    .css-1d391kg { padding: 16px; } /* some Streamlit class variants change; this helps spacing */

    /* Small caption style */
    .small-muted { color: #6b6b6b; font-size: 13px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------
# Robustly locate data/processed
# -------------------------
try:
    base_by_file = Path(__file__).resolve().parent
except NameError:
    base_by_file = Path.cwd()

candidates = [
    base_by_file / "data" / "processed",
    base_by_file.parent / "data" / "processed",
    Path.cwd() / "data" / "processed",
    Path.home() / "DATA-SCIENCE-PROJECT1" / "data" / "processed",
]

PROC_DIR = None
for c in candidates:
    if c.exists():
        PROC_DIR = c
        break

if PROC_DIR is None:
    p = Path.cwd()
    for _ in range(4):
        candidate = p / "data" / "processed"
        if candidate.exists():
            PROC_DIR = candidate
            break
        p = p.parent

if PROC_DIR is None:
    PROC_DIR = base_by_file / "data" / "processed"

# -------------------------
# City coordinates (ensure slugs match filenames)
# -------------------------
CITY_COORDS = {
    "new_york": {"lat": 40.7128, "lon": -74.0060},
    "chicago": {"lat": 41.8781, "lon": -87.6298},
    "houston": {"lat": 29.7604, "lon": -95.3698},
    "phoenix": {"lat": 33.4484, "lon": -112.0740},
    "seattle": {"lat": 47.6062, "lon": -122.3321},
}

# -------------------------
# Helpers: load & normalize
# -------------------------
@st.cache_data(show_spinner=False)
def list_city_files():
    if not PROC_DIR.exists():
        return []
    return sorted([p.stem for p in PROC_DIR.glob("*.csv")])


@st.cache_data
def load_city_data(city_slug: str) -> pd.DataFrame:
    path = PROC_DIR / f"{city_slug}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Processed CSV not found: {path}")

    df = pd.read_csv(path)

    # date
    if "date" not in df.columns:
        raise KeyError(f"No 'date' column in {path}")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # temps numeric
    for col in ("TMAX", "TMIN"):
        df[col] = pd.to_numeric(df[col], errors="coerce") if col in df.columns else np.nan

    # demand numeric (remove commas, coerce)
    if "demand" in df.columns:
        df["demand"] = df["demand"].astype(str).str.replace(",", "", regex=False).replace(["", "nan", "None"], np.nan)
        df["demand"] = pd.to_numeric(df["demand"], errors="coerce")
    else:
        df["demand"] = np.nan

    # derived & helpful fields
    df["temp_avg"] = df[["TMAX", "TMIN"]].mean(axis=1)
    df["weekday"] = df["date"].dt.day_name()

    # only keep rows with valid date
    df = df.loc[df["date"].notna()].reset_index(drop=True)
    return df

# -------------------------
# Sidebar controls
# -------------------------
st.sidebar.title("Controls")

cities = list_city_files()
if not cities:
    st.sidebar.error("No processed CSV files found in data/processed. Run your pipeline or add CSVs there.")
    st.stop()

# load small sample for global date range
_all_data = {c: load_city_data(c) for c in cities}
min_date = min(df["date"].min() for df in _all_data.values())
max_date = max(df["date"].max() for df in _all_data.values())

# --- Safe date range defaults (clamped to available data) ---
earliest = min_date.date()
latest = max_date.date()

desired_start = (max_date - timedelta(days=90)).date()
default_start = max(earliest, desired_start)
default_end = latest

# Sidebar: date range & city filter
date_range = st.sidebar.date_input(
    "Date range",
    value=[default_start, default_end],
    min_value=earliest,
    max_value=latest,
)

# handle single-date return (Streamlit sometimes returns a single date)
if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start_input, end_input = date_range
else:
    start_input = end_input = date_range

start_dt = pd.to_datetime(start_input)
end_dt = pd.to_datetime(end_input)

sel_cities = st.sidebar.multiselect("Select cities", cities, default=cities)
if not sel_cities:
    st.sidebar.warning("No cities selected — please select one or more cities")

# options for selects
ts_options = ["All Cities"] + sel_cities
hm_options = ["All Cities"] + sel_cities

# -------------------------
# Filter data by date & selection
# -------------------------
filtered = {}
for city, df in _all_data.items():
    if city not in sel_cities:
        continue
    mask = (df["date"] >= start_dt) & (df["date"] <= end_dt)
    filtered[city] = df.loc[mask].copy()

if not filtered:
    st.warning("No data in the selected range / cities. Adjust the filters.")
    st.stop()

last_updated = max(df["date"].max() for df in filtered.values())

# -------------------------
# Header & KPI metrics
# -------------------------
col1, col2 = st.columns([3, 1])
with col1:
    st.title("US Weather & Energy Dashboard")
    st.markdown("#### Clean, interactive analysis of temperature & grid demand")
with col2:
    st.metric("Last updated (UTC)", last_updated.strftime("%Y-%m-%d %H:%M:%S"))

st.markdown("---")

# KPI row for selected cities (compact cards)
metric_cols = st.columns(len(filtered))
for (city, df), mc in zip(filtered.items(), metric_cols):
    label = city.replace("_", " ").title()
    if df.empty:
        mc.metric(label, "no data")
        continue
    latest = df.sort_values("date").iloc[-1]
    prev = df.sort_values("date").iloc[-2] if len(df) >= 2 else latest
    try:
        pct = (float(latest["demand"]) - float(prev["demand"])) / (float(prev["demand"]) or np.nan) * 100
    except Exception:
        pct = np.nan

    demand_display = f"{int(latest['demand']):,} MW" if pd.notna(latest['demand']) else 'N/A'
    delta = f"{pct:.1f}%" if pd.notna(pct) else None
    mc.metric(label, demand_display, delta=delta)

st.markdown("---")

# -------------------------
# Layout: Map + Time Series (row 1)
# -------------------------
map_col, ts_col = st.columns([1, 2])

# ----- Map (advanced visuals) -----
with map_col:
    st.subheader("Geographic Overview")
    st.markdown("Interactive map of selected cities — click markers for details.")

    map_rows = []
    for city, df in filtered.items():
        coords = CITY_COORDS.get(city)
        if coords is None or df.empty:
            continue
        df_sorted = df.sort_values("date")
        latest = df_sorted.iloc[-1]
        yesterday = df_sorted.iloc[-2] if len(df_sorted) >= 2 else latest
        try:
            pct_chg = (float(latest["demand"]) - float(yesterday["demand"])) / (float(yesterday["demand"]) or np.nan) * 100
        except Exception:
            pct_chg = np.nan
        map_rows.append({
            "slug": city,
            "city": city.replace("_", " ").title(),
            "lat": coords["lat"],
            "lon": coords["lon"],
            "temp": round(float(latest["TMAX"]) if pd.notna(latest["TMAX"]) else np.nan, 1),
            "demand": float(latest["demand"]) if pd.notna(latest["demand"]) else np.nan,
            "pct_change": round(pct_chg, 1),
        })

    map_df = pd.DataFrame(map_rows)

    if map_df.empty:
        st.info("No mapable cities in selection")
    else:
        # color scale green -> yellow -> red (low -> high)
        color_scale = ["#2ca02c", "#ffdd57", "#d62728"]

        # scale size nicely
        max_demand = np.nanmax(map_df["demand"].fillna(0))
        size_ref = 2.0 * max_demand / (40.0 ** 2) if max_demand > 0 else 1.0

        # format a timestamp for the map title
        map_ts = last_updated.strftime("%Y-%m-%d %H:%M:%S UTC")
        map_title = f"Current Temperature & Energy Demand by City — Last updated: {map_ts}"

        fig_geo = px.scatter_geo(
            map_df,
            lat="lat",
            lon="lon",
            scope="usa",
            hover_name="city",
            size="demand",
            size_max=42,
            projection="albers usa",
            hover_data={"temp": True, "demand": True, "pct_change": True, "lat": False, "lon": False},
            title=map_title,
            color="demand",
            color_continuous_scale=color_scale,
        )

        # polished marker outline & hover template
        fig_geo.update_traces(
            marker=dict(line=dict(width=1.5, color="rgba(20,20,20,0.45)"), sizemode="area"),
            hovertemplate="<b>%{hovertext}</b><br>Temp: %{customdata[0]:.1f}°F<br>Demand: %{customdata[1]:,.0f} MW<br>% Change vs prev: %{customdata[2]:.1f}%<extra></extra>",
        )

        fig_geo.update_layout(
            template="plotly_white",
            margin=dict(t=72, l=8, r=8, b=8),
            coloraxis_colorbar=dict(title="Demand (MW)", tickformat=",d"),
            title=dict(x=0.01, xanchor="left", font=dict(size=15)),
            geo=dict(landcolor="rgb(245,245,245)", lakecolor="rgb(255,255,255)", countrycolor="rgb(210,210,210)")
        )

        st.markdown('<div class="plot-card">', unsafe_allow_html=True)
        st.plotly_chart(fig_geo, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ----- Time Series -----
with ts_col:
    st.subheader("Time Series Analysis")
    st.markdown("Dual-axis: temperature (left) and energy usage (right). Select a city to inspect.")

    ts_city = st.selectbox("Time Series: select city", ts_options, index=0)

    if ts_city == "All Cities":
        df_ts = pd.concat(filtered.values(), ignore_index=True)
        df_ts = df_ts.groupby("date", as_index=False).agg({"TMAX": "mean", "demand": "sum"}).sort_values("date")
    else:
        df_ts = filtered.get(ts_city, pd.DataFrame()).sort_values("date").copy()

    if df_ts.empty:
        st.info("No time series data for that selection")
    else:
        fig_ts = go.Figure()
        fig_ts.add_trace(go.Scatter(x=df_ts["date"], y=df_ts["TMAX"], mode="lines", name="Temperature (°F)", yaxis="y1", line=dict(width=2)))
        fig_ts.add_trace(go.Scatter(x=df_ts["date"], y=df_ts["demand"], mode="lines", name="Energy (MW)", line=dict(dash="dot", width=2), yaxis="y2"))

        # Shade weekends (Saturday -> Sunday)
        # compute weekend blocks (start at midnight of Saturday)
        if not df_ts["date"].empty:
            dates = pd.to_datetime(df_ts["date"]).dt.normalize()
            saturdays = dates[dates.dt.weekday == 5].unique()
            for sat in saturdays:
                fig_ts.add_vrect(x0=sat, x1=sat + timedelta(days=2), fillcolor="LightGray", opacity=0.14, layer="below", line_width=0)

        fig_ts.update_layout(
            xaxis=dict(title="Date"),
            yaxis=dict(title="Temperature (°F)", side="left"),
            yaxis2=dict(title="Energy (MW)", side="right", overlaying="y"),
            legend=dict(orientation="h", y=1.05),
            margin=dict(l=60, r=60, t=40, b=40),
            template="plotly_white",
        )

        st.markdown('<div class="plot-card">', unsafe_allow_html=True)
        st.plotly_chart(fig_ts, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

# -------------------------
# Row 2: Correlation + Heatmap
# -------------------------
corr_col, heat_col = st.columns([1.4, 1])

with corr_col:
    st.subheader("Correlation: Temperature vs Energy")
    st.markdown("All selected cities plotted; regression + coefficients displayed.")

    df_corr = pd.concat([df.assign(city=city.replace("_", " ").title()) for city, df in filtered.items()], ignore_index=True)
    df_corr = df_corr.dropna(subset=["TMAX", "demand", "date"])

    if df_corr.empty:
        st.info("Not enough data for correlation")
    else:
        # compute overall regression and correlation
        x_all = df_corr["TMAX"]
        y_all = df_corr["demand"]
        r, r2 = np.nan, np.nan
        if len(x_all.dropna()) >= 2:
            slope, intercept = np.polyfit(x_all, y_all, 1)
            r = np.corrcoef(x_all, y_all)[0, 1]
            r2 = r ** 2
            x_line = np.linspace(x_all.min(), x_all.max(), 200)
            y_line = slope * x_line + intercept
        
        # display R and R^2 prominently
        mr, mr2 = st.columns(2)
        with mr:
            st.metric("Correlation (r)", f"{r:.3f}" if np.isfinite(r) else "N/A")
        with mr2:
            st.metric("R²", f"{r2:.3f}" if np.isfinite(r2) else "N/A")

        # scatter by city
        fig_corr = go.Figure()
        for city_name in df_corr["city"].unique():
            sub = df_corr[df_corr["city"] == city_name].copy()
            # ensure arrays align for hover
            customdata = np.stack([sub["date"].dt.strftime("%Y-%m-%d"), sub["TMAX"].round(1), sub["demand"].round(1)], axis=1)
            fig_corr.add_trace(go.Scatter(
                x=sub["TMAX"],
                y=sub["demand"],
                mode="markers",
                name=city_name,
                customdata=customdata,
                hovertemplate="<b>%{text}</b><br>Temp: %{x:.1f}°F<br>Energy: %{y:.1f} MW<br>Date: %{customdata[0]}<extra></extra>",
                text=[city_name] * len(sub),
            ))

        if np.isfinite(r):
            fig_corr.add_trace(go.Scatter(x=x_line, y=y_line, mode="lines", name="Regression", line=dict(color="#111111", width=2)))
            eq_text = f"y = {slope:.2f}·x + {intercept:.0f}  |  r = {r:.3f}  |  R² = {r2:.3f}"
            fig_corr.add_annotation(x=0.02, y=0.98, xref="paper", yref="paper", text=eq_text, showarrow=False, bgcolor="rgba(255,255,255,0.9)", bordercolor="#444", font=dict(size=11))

        fig_corr.update_layout(title="Temperature vs. Energy Consumption", xaxis=dict(title="Temperature (°F)"), yaxis=dict(title="Energy (MW)"), margin=dict(l=50, r=30, t=40, b=40), template="plotly_white")

        st.markdown('<div class="plot-card">', unsafe_allow_html=True)
        st.plotly_chart(fig_corr, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

with heat_col:
    st.subheader("Usage Patterns Heatmap")
    st.markdown("Average energy usage by temperature range and day of week.")

    hm_city = st.selectbox("Heatmap: select city", hm_options, index=0)

    if hm_city == "All Cities":
        df_h = pd.concat(filtered.values(), ignore_index=True)
    else:
        df_h = filtered.get(hm_city, pd.DataFrame())

    if df_h.empty:
        st.info("No data for heatmap")
    else:
        bin_edges = [float("-inf"), 50, 60, 70, 80, 90, float("inf")]
        bin_labels = ["<50°F", "50-60°F", "60-70°F", "70-80°F", "80-90°F", ">90°F"]
        df_h["temp_avg"] = df_h[["TMAX", "TMIN"]].mean(axis=1)
        df_h["temp_bin"] = pd.cut(df_h["temp_avg"], bins=bin_edges, labels=bin_labels)

        pivot = df_h.groupby(["temp_bin", "weekday"]) ["demand"].mean().reset_index().pivot(index="temp_bin", columns="weekday", values="demand")
        weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        pivot = pivot.reindex(index=bin_labels, columns=weekdays)

        z = pivot.values

        # prepare annotations (show one decimal or blank)
        annotations = []
        for i, row_label in enumerate(bin_labels):
            for j, col_label in enumerate(weekdays):
                val = z[i, j] if i < z.shape[0] and j < z.shape[1] else np.nan
                display = "" if np.isnan(val) else f"{val:.1f}"
                annotations.append(dict(x=col_label, y=row_label, text=display, showarrow=False, font=dict(size=11, color="black")))

        # blue -> red colorscale
        colorscale = [[0, "#2b83ba"], [0.5, "#ffffbf"], [1, "#d7191c"]]

        fig_heat = go.Figure(data=go.Heatmap(
            z=z,
            x=weekdays,
            y=bin_labels,
            colorscale=colorscale,
            colorbar=dict(title="Avg Demand (MW)", thickness=12),
            hovertemplate="Temp Range: %{y}<br>Day: %{x}<br>Avg Demand: %{z:.1f}<extra></extra>",
            zmin=np.nanmin(z) if np.isfinite(np.nanmin(z)) else 0,
            zmax=np.nanmax(z) if np.isfinite(np.nanmax(z)) else None,
            showscale=True,
        ))

        fig_heat.update_layout(annotations=annotations, template="plotly_white", xaxis=dict(title="Day of Week", tickangle=-45), yaxis=dict(title="Temperature Range"), margin=dict(l=60, r=40, t=45, b=80), title=dict(text=f"Avg Energy Usage by Temp & Day ({hm_city.replace('_',' ').title()})", x=0.01, xanchor="left", font=dict(size=14)))

        st.markdown('<div class="plot-card">', unsafe_allow_html=True)
        st.plotly_chart(fig_heat, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # Download the pivot as CSV for further analysis
        csv_buf = pivot.reset_index().to_csv(index=False).encode("utf-8")
        st.download_button("Download heatmap pivot CSV", data=csv_buf, file_name=f"heatmap_pivot_{hm_city}.csv", mime="text/csv")

st.markdown("---")
st.caption("Dashboard built for exploration. Want custom colors, Mapbox tiles, export PNGs, or unit conversion? Tell me which and I will add them.")
