
from __future__ import annotations

import math
import pandas as pd
import folium
from folium.plugins import MarkerCluster


RISK_COLORS = {
    "Low": "#2ecc71",
    "Moderate": "#f1c40f",
    "High": "#e67e22",
    "Extreme": "#e74c3c",
}


def safe_value(value, default="N/A"):
    """
    Convert missing values into a clean display value.
    """
    if value is None:
        return default

    try:
        if pd.isna(value):
            return default
    except Exception:
        pass

    return value


def risk_color(risk_level: str) -> str:
    """
    Return color for risk level.
    """
    return RISK_COLORS.get(str(risk_level), "#95a5a6")


def create_base_azerbaijan_map() -> folium.Map:
    """
    Create a base Folium map centered on Azerbaijan.
    """
    m = folium.Map(
        location=[40.3, 47.8],
        zoom_start=7,
        tiles="CartoDB dark_matter",
        control_scale=True,
    )

    folium.TileLayer(
        tiles="OpenStreetMap",
        name="OpenStreetMap",
        control=True,
    ).add_to(m)

    folium.TileLayer(
        tiles="CartoDB positron",
        name="Light Map",
        control=True,
    ).add_to(m)

    return m


def add_region_risk_layer(
    m: folium.Map,
    risk_df: pd.DataFrame,
    layer_name: str = "Region Risk Scores",
) -> folium.Map:
    """
    Add region-level risk circles to the map.
    """
    feature_group = folium.FeatureGroup(name=layer_name, show=True)

    for _, row in risk_df.iterrows():
        lat = row.get("lat")
        lon = row.get("lon")

        if pd.isna(lat) or pd.isna(lon):
            continue

        display_name = safe_value(row.get("display_name"))
        risk_score = safe_value(row.get("risk_score"))
        risk_level_value = safe_value(row.get("risk_level"))
        temperature = safe_value(row.get("temperature_2m"))
        humidity = safe_value(row.get("relative_humidity_2m"))
        wind_speed = safe_value(row.get("wind_speed_10m"))
        wind_gusts = safe_value(row.get("wind_gusts_10m"))
        precipitation = safe_value(row.get("precipitation"))
        active_fire_count = safe_value(row.get("active_fire_count"))
        mean_frp = safe_value(row.get("mean_frp"))
        nearest_fire_km = safe_value(row.get("nearest_fire_km"))

        color = risk_color(risk_level_value)

        try:
            radius = 7 + float(risk_score) / 8
        except Exception:
            radius = 8

        popup_html = f"""
        <div style="font-family: Arial; width: 260px;">
            <h4 style="margin-bottom: 6px;">{display_name}</h4>
            <b>Risk Level:</b> {risk_level_value}<br>
            <b>Risk Score:</b> {risk_score}/100<br>
            <hr style="margin: 6px 0;">
            <b>Temperature:</b> {temperature} deg C<br>
            <b>Humidity:</b> {humidity}%<br>
            <b>Wind Speed:</b> {wind_speed} km/h<br>
            <b>Wind Gusts:</b> {wind_gusts} km/h<br>
            <b>Precipitation:</b> {precipitation} mm<br>
            <hr style="margin: 6px 0;">
            <b>Nearby Active Fire Count:</b> {active_fire_count}<br>
            <b>Mean FRP:</b> {mean_frp}<br>
            <b>Nearest Fire:</b> {nearest_fire_km} km<br>
        </div>
        """

        folium.CircleMarker(
            location=[float(lat), float(lon)],
            radius=radius,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.65,
            weight=2,
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{display_name}: {risk_level_value} ({risk_score})",
        ).add_to(feature_group)

    feature_group.add_to(m)

    return m


def add_active_fire_layer(
    m: folium.Map,
    fires_df: pd.DataFrame,
    layer_name: str = "NASA FIRMS Active Fire / Thermal Anomaly Detections",
) -> folium.Map:
    """
    Add NASA FIRMS active fire / thermal anomaly points to the map.
    """
    feature_group = folium.FeatureGroup(name=layer_name, show=True)
    cluster = MarkerCluster(name="FIRMS Cluster").add_to(feature_group)

    if fires_df is None or fires_df.empty:
        feature_group.add_to(m)
        return m

    fires = fires_df.copy()

    if "latitude" not in fires.columns or "longitude" not in fires.columns:
        feature_group.add_to(m)
        return m

    fires["latitude"] = pd.to_numeric(fires["latitude"], errors="coerce")
    fires["longitude"] = pd.to_numeric(fires["longitude"], errors="coerce")

    if "frp" in fires.columns:
        fires["frp"] = pd.to_numeric(fires["frp"], errors="coerce")

    fires = fires.dropna(subset=["latitude", "longitude"]).reset_index(drop=True)

    for _, row in fires.iterrows():
        lat = row.get("latitude")
        lon = row.get("longitude")

        source = safe_value(row.get("source"))
        satellite = safe_value(row.get("satellite"))
        instrument = safe_value(row.get("instrument"))
        acq_date = safe_value(row.get("acq_date"))
        acq_time = safe_value(row.get("acq_time"))
        confidence = safe_value(row.get("confidence"))
        frp = safe_value(row.get("frp"))
        daynight = safe_value(row.get("daynight"))

        popup_html = f"""
        <div style="font-family: Arial; width: 260px;">
            <h4 style="margin-bottom: 6px;">FIRMS Detection</h4>
            <b>Source:</b> {source}<br>
            <b>Satellite:</b> {satellite}<br>
            <b>Instrument:</b> {instrument}<br>
            <b>Date:</b> {acq_date}<br>
            <b>Time UTC:</b> {acq_time}<br>
            <b>Confidence:</b> {confidence}<br>
            <b>FRP:</b> {frp}<br>
            <b>Day/Night:</b> {daynight}<br>
            <hr style="margin: 6px 0;">
            <b>Note:</b> Thermal anomaly detection, not necessarily a confirmed wildfire.
        </div>
        """

        folium.CircleMarker(
            location=[float(lat), float(lon)],
            radius=4,
            color="#ff5733",
            fill=True,
            fill_color="#ff5733",
            fill_opacity=0.75,
            weight=1,
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"FIRMS {source} | FRP: {frp}",
        ).add_to(cluster)

    feature_group.add_to(m)

    return m


def add_risk_legend(m: folium.Map) -> folium.Map:
    """
    Add a simple HTML legend to the Folium map.
    """
    legend_html = """
    <div style="
        position: fixed;
        bottom: 40px;
        left: 40px;
        width: 220px;
        z-index: 9999;
        background-color: rgba(20, 20, 20, 0.88);
        color: white;
        padding: 12px;
        border-radius: 8px;
        font-family: Arial;
        font-size: 13px;
        border: 1px solid rgba(255,255,255,0.25);
    ">
        <b>Wildfire Risk Level</b><br><br>
        <span style="color:#2ecc71;">&#9679;</span> Low: 0-25<br>
        <span style="color:#f1c40f;">&#9679;</span> Moderate: 25-50<br>
        <span style="color:#e67e22;">&#9679;</span> High: 50-75<br>
        <span style="color:#e74c3c;">&#9679;</span> Extreme: 75-100<br>
        <hr style="border-color: rgba(255,255,255,0.25);">
        <span style="color:#ff5733;">&#9679;</span> NASA FIRMS detection<br>
        <small>Research prototype, not an official warning system.</small>
    </div>
    """

    m.get_root().html.add_child(folium.Element(legend_html))

    return m


def build_azerbaijan_fire_risk_map(
    risk_df: pd.DataFrame,
    fires_df: pd.DataFrame,
) -> folium.Map:
    """
    Build full Azerbaijan fire risk preview map.
    """
    m = create_base_azerbaijan_map()
    m = add_region_risk_layer(m, risk_df)
    m = add_active_fire_layer(m, fires_df)
    m = add_risk_legend(m)

    folium.LayerControl(collapsed=False).add_to(m)

    return m
