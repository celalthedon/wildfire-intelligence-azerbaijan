from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import os
import sys

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from streamlit_folium import st_folium


DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(DEFAULT_PROJECT_ROOT / ".env")


def resolve_project_root() -> Path:
    """Resolve the project root from .env when valid, otherwise from this file."""
    configured_root = os.getenv("PROJECT_ROOT", "").strip()

    if configured_root:
        candidate = Path(configured_root).expanduser()
        if candidate.exists():
            return candidate.resolve()

    return DEFAULT_PROJECT_ROOT


PROJECT_ROOT = resolve_project_root()

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.components.map_utils import build_azerbaijan_fire_risk_map


st.set_page_config(
    page_title="Wildfire Intelligence Azerbaijan",
    page_icon=":fire:",
    layout="wide",
    initial_sidebar_state="expanded",
)


LIVE_CACHE_DIR = PROJECT_ROOT / "data" / "live_cache"
DEMO_DIR = PROJECT_ROOT / "data" / "demo"


def choose_data_file(live_path: Path, demo_path: Path) -> tuple[Path, str]:
    """
    Prefer local live cache files, then fall back to committed demo data.

    The dashboard should always open in demo mode without live API calls.
    """
    if live_path.exists() and live_path.stat().st_size > 0:
        return live_path, "live_cache"

    if demo_path.exists() and demo_path.stat().st_size > 0:
        return demo_path, "demo"

    return demo_path, "missing"


RISK_PATH, RISK_SOURCE = choose_data_file(
    LIVE_CACHE_DIR / "azerbaijan_region_risk_latest.csv",
    DEMO_DIR / "azerbaijan_region_risk_demo.csv",
)

FIRES_PATH, FIRES_SOURCE = choose_data_file(
    LIVE_CACHE_DIR / "azerbaijan_active_fires_latest.csv",
    DEMO_DIR / "azerbaijan_active_fires_demo.csv",
)

SUMMARY_PATH, SUMMARY_SOURCE = choose_data_file(
    LIVE_CACHE_DIR / "azerbaijan_dashboard_summary_latest.json",
    DEMO_DIR / "azerbaijan_dashboard_summary_demo.json",
)


@st.cache_data(ttl=300)
def load_risk_data(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()

    df = pd.read_csv(path)

    numeric_cols = [
        "lat",
        "lon",
        "temperature_2m",
        "relative_humidity_2m",
        "precipitation",
        "wind_speed_10m",
        "wind_gusts_10m",
        "active_fire_count",
        "mean_frp",
        "max_frp",
        "nearest_fire_km",
        "risk_score",
    ]

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


@st.cache_data(ttl=300)
def load_fire_data(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()

    df = pd.read_csv(path)

    numeric_cols = [
        "latitude",
        "longitude",
        "frp",
        "brightness",
        "bright_ti4",
        "bright_ti5",
        "bright_t31",
    ]

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "acq_datetime_utc" in df.columns:
        df["acq_datetime_utc"] = pd.to_datetime(
            df["acq_datetime_utc"],
            errors="coerce",
            utc=True,
        )

    return df


@st.cache_data(ttl=300)
def load_summary(path: Path) -> dict:
    if not path.exists():
        return {}

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def filter_fires_by_time(fires_df: pd.DataFrame, time_window: str) -> pd.DataFrame:
    if fires_df.empty or "acq_datetime_utc" not in fires_df.columns:
        return fires_df

    now_utc = datetime.now(timezone.utc)

    if time_window == "Last 24 hours":
        cutoff = now_utc - timedelta(hours=24)
    elif time_window == "Last 48 hours":
        cutoff = now_utc - timedelta(hours=48)
    else:
        cutoff = now_utc - timedelta(days=5)

    return fires_df[fires_df["acq_datetime_utc"] >= cutoff].copy()


def risk_badge(level: str) -> str:
    colors = {
        "Low": "#2ecc71",
        "Moderate": "#f1c40f",
        "High": "#e67e22",
        "Extreme": "#e74c3c",
    }

    color = colors.get(str(level), "#95a5a6")

    return f"""
    <span style="
        background-color: {color};
        color: black;
        padding: 4px 10px;
        border-radius: 8px;
        font-weight: 700;
        font-size: 0.85rem;
    ">
        {level}
    </span>
    """


def missing_data_message() -> None:
    expected_files = [
        ("Risk table", LIVE_CACHE_DIR / "azerbaijan_region_risk_latest.csv", DEMO_DIR / "azerbaijan_region_risk_demo.csv"),
        ("FIRMS detections", LIVE_CACHE_DIR / "azerbaijan_active_fires_latest.csv", DEMO_DIR / "azerbaijan_active_fires_demo.csv"),
        ("Dashboard summary", LIVE_CACHE_DIR / "azerbaijan_dashboard_summary_latest.json", DEMO_DIR / "azerbaijan_dashboard_summary_demo.json"),
    ]

    lines = [
        f"{label}: live cache `{live_path}` or demo `{demo_path}`"
        for label, live_path, demo_path in expected_files
    ]

    st.error(
        "Dashboard data files are missing. Add the committed demo files or "
        "run Notebook 08 to regenerate the live cache."
    )
    st.code("\n".join(lines), language="text")


risk_df = load_risk_data(RISK_PATH)
fires_df = load_fire_data(FIRES_PATH)
summary = load_summary(SUMMARY_PATH)


st.title("Wildfire Intelligence Azerbaijan")
st.caption(
    "Live fire risk monitoring prototype using NASA FIRMS thermal anomaly "
    "detections, Open-Meteo weather data, and transparent region-level scoring."
)

st.warning(
    "Research and portfolio decision-support prototype. "
    "This is not an official emergency warning system."
)


if RISK_SOURCE == "missing" or FIRES_SOURCE == "missing" or SUMMARY_SOURCE == "missing":
    missing_data_message()
    st.stop()

if risk_df.empty:
    st.error(f"Risk table loaded from `{RISK_PATH}` but contains no rows.")
    st.stop()

if "risk_level" not in risk_df.columns or "risk_score" not in risk_df.columns:
    st.error(
        "Risk table is missing required columns. Expected at least "
        "`risk_score` and `risk_level`."
    )
    st.stop()

if "live_cache" not in {RISK_SOURCE, FIRES_SOURCE, SUMMARY_SOURCE}:
    st.info("Running with committed demo data. No live API calls are required.")


st.sidebar.title("Dashboard Filters")

time_window = st.sidebar.selectbox(
    "FIRMS time window",
    ["Last 24 hours", "Last 48 hours", "Last 5 days"],
    index=2,
)

available_sources = (
    sorted(fires_df["source"].dropna().unique().tolist())
    if "source" in fires_df.columns and not fires_df.empty
    else []
)

selected_sources = st.sidebar.multiselect(
    "FIRMS source",
    options=available_sources,
    default=available_sources,
)

risk_levels = ["Low", "Moderate", "High", "Extreme"]

selected_risk_levels = st.sidebar.multiselect(
    "Risk level",
    options=risk_levels,
    default=risk_levels,
)

st.sidebar.markdown("---")
st.sidebar.markdown("### Data Sources")
st.sidebar.code(
    "\n".join(
        [
            f"Risk: {RISK_SOURCE} -> {RISK_PATH}",
            f"FIRMS: {FIRES_SOURCE} -> {FIRES_PATH}",
            f"Summary: {SUMMARY_SOURCE} -> {SUMMARY_PATH}",
        ]
    ),
    language="text",
)


filtered_fires_df = filter_fires_by_time(fires_df, time_window)

if selected_sources and "source" in filtered_fires_df.columns:
    filtered_fires_df = filtered_fires_df[
        filtered_fires_df["source"].isin(selected_sources)
    ].copy()

filtered_risk_df = risk_df[risk_df["risk_level"].isin(selected_risk_levels)].copy()


total_fire_points = len(filtered_fires_df)
high_risk_regions = int(filtered_risk_df["risk_level"].isin(["High", "Extreme"]).sum())
average_risk_score = (
    float(filtered_risk_df["risk_score"].mean()) if len(filtered_risk_df) else 0.0
)

hottest_region = (
    filtered_risk_df.sort_values("temperature_2m", ascending=False).iloc[0]["display_name"]
    if "temperature_2m" in filtered_risk_df.columns and len(filtered_risk_df)
    else "N/A"
)

windiest_region = (
    filtered_risk_df.sort_values("wind_speed_10m", ascending=False).iloc[0]["display_name"]
    if "wind_speed_10m" in filtered_risk_df.columns and len(filtered_risk_df)
    else "N/A"
)

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("FIRMS Detections", f"{total_fire_points}")
col2.metric("High/Extreme Regions", f"{high_risk_regions}")
col3.metric("Avg Risk Score", f"{average_risk_score:.1f}")
col4.metric("Hottest Region", hottest_region)
col5.metric("Windiest Region", windiest_region)


map_col, detail_col = st.columns([2.2, 1])

with map_col:
    st.subheader("Azerbaijan Fire Risk Map")

    fire_risk_map = build_azerbaijan_fire_risk_map(
        risk_df=filtered_risk_df,
        fires_df=filtered_fires_df,
    )

    st_folium(
        fire_risk_map,
        width=None,
        height=650,
        returned_objects=[],
    )

with detail_col:
    st.subheader("Highest-Risk Regions")

    top_regions = filtered_risk_df.sort_values(
        ["risk_score", "active_fire_count"],
        ascending=[False, False],
    ).head(8)

    for _, row in top_regions.iterrows():
        display_name = row.get("display_name", "Unknown")
        risk_score = row.get("risk_score", 0)
        risk_level = row.get("risk_level", "Unknown")
        temp = row.get("temperature_2m", "N/A")
        humidity = row.get("relative_humidity_2m", "N/A")
        wind = row.get("wind_speed_10m", "N/A")
        fires = row.get("active_fire_count", 0)

        card_html = f"""
<div style="
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.10);
    border-radius: 8px;
    padding: 14px;
    margin-bottom: 10px;
">
    <h4 style="margin: 0 0 6px 0;">{display_name}</h4>
    {risk_badge(risk_level)}
    <p style="margin-top: 10px; margin-bottom: 0;">
        <b>Risk Score:</b> {risk_score}/100<br>
        <b>Temperature:</b> {temp} deg C<br>
        <b>Humidity:</b> {humidity}%<br>
        <b>Wind:</b> {wind} km/h<br>
        <b>Nearby FIRMS detections:</b> {fires}
    </p>
</div>
"""

        st.markdown(card_html, unsafe_allow_html=True)


st.markdown("---")

tab1, tab2, tab3 = st.tabs(
    [
        "Region Risk Table",
        "FIRMS Detections",
        "Methodology",
    ]
)

with tab1:
    st.subheader("Region-Level Wildfire Risk Scores")

    table_cols = [
        "display_name",
        "risk_score",
        "risk_level",
        "temperature_2m",
        "relative_humidity_2m",
        "precipitation",
        "wind_speed_10m",
        "wind_gusts_10m",
        "active_fire_count",
        "mean_frp",
        "nearest_fire_km",
    ]

    existing_cols = [col for col in table_cols if col in filtered_risk_df.columns]

    st.dataframe(
        filtered_risk_df[existing_cols],
        use_container_width=True,
        hide_index=True,
    )

with tab2:
    st.subheader("NASA FIRMS Active Fire / Thermal Anomaly Detections")

    if filtered_fires_df.empty:
        st.info("No FIRMS detections available for the selected filters.")
    else:
        fire_cols = [
            "source",
            "latitude",
            "longitude",
            "acq_date",
            "acq_time",
            "satellite",
            "instrument",
            "confidence",
            "frp",
            "daynight",
        ]

        existing_fire_cols = [
            col for col in fire_cols if col in filtered_fires_df.columns
        ]

        st.dataframe(
            filtered_fires_df[existing_fire_cols],
            use_container_width=True,
            hide_index=True,
        )

with tab3:
    st.subheader("How the MVP Risk Score Works")

    st.markdown(
        """
        The current MVP uses a transparent rule-based wildfire risk score from
        **0 to 100**.

        Main risk drivers:

        - Higher temperature increases risk.
        - Lower humidity increases risk.
        - Higher wind speed and wind gusts increase risk.
        - Low precipitation increases dry-weather risk.
        - Nearby NASA FIRMS thermal anomaly detections increase local risk.
        - Higher nearby FRP values increase fire-context risk.

        Risk levels:

        - **0-25:** Low
        - **25-50:** Moderate
        - **50-75:** High
        - **75-100:** Extreme

        Important modeling note:

        The U-Net model trained in Notebook 07 is a satellite active-fire
        segmentation research model. It is not directly used as the regional
        Azerbaijan risk predictor in this MVP dashboard.
        """
    )

    st.info(
        "NASA FIRMS detections are active fire / thermal anomaly detections, "
        "not necessarily confirmed wildfires."
    )


st.markdown("---")

created_at = summary.get("created_at", "N/A")
num_regions = summary.get("num_regions", len(risk_df))

st.caption(
    f"Last generated: {created_at} | Regions: {num_regions} | "
    "Wildfire Intelligence Azerbaijan MVP"
)
