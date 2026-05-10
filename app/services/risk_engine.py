
from __future__ import annotations

import numpy as np
import pandas as pd


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    if pd.isna(value):
        return 0.0
    return float(max(low, min(high, value)))


def scale01(value: float, min_value: float, max_value: float) -> float:
    if pd.isna(value):
        return 0.0
    if max_value == min_value:
        return 0.0
    return clamp((float(value) - min_value) / (max_value - min_value))


def haversine_km(
    lat1: float,
    lon1: float,
    lat2: np.ndarray,
    lon2: np.ndarray,
) -> np.ndarray:
    """
    Vectorized haversine distance from one point to many points.
    """
    radius_earth_km = 6371.0

    lat1_rad = np.radians(lat1)
    lon1_rad = np.radians(lon1)
    lat2_rad = np.radians(lat2)
    lon2_rad = np.radians(lon2)

    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2) ** 2
    )

    c = 2 * np.arcsin(np.sqrt(a))

    return radius_earth_km * c


def add_fire_context(
    region_weather_df: pd.DataFrame,
    fires_df: pd.DataFrame,
    radius_km: float = 50.0,
) -> pd.DataFrame:
    """
    Add active fire count and FRP context around each region centroid.
    """
    df = region_weather_df.copy()

    df["active_fire_count"] = 0
    df["mean_frp"] = 0.0
    df["max_frp"] = 0.0
    df["nearest_fire_km"] = np.nan

    if fires_df is None or fires_df.empty:
        return df

    fires = fires_df.copy()

    if "latitude" not in fires.columns or "longitude" not in fires.columns:
        return df

    fires["latitude"] = pd.to_numeric(fires["latitude"], errors="coerce")
    fires["longitude"] = pd.to_numeric(fires["longitude"], errors="coerce")

    if "frp" in fires.columns:
        fires["frp"] = pd.to_numeric(fires["frp"], errors="coerce")
    else:
        fires["frp"] = np.nan

    fires = fires.dropna(subset=["latitude", "longitude"]).reset_index(drop=True)

    if fires.empty:
        return df

    fire_lats = fires["latitude"].to_numpy()
    fire_lons = fires["longitude"].to_numpy()
    fire_frp = fires["frp"].to_numpy()

    for idx, row in df.iterrows():
        distances = haversine_km(
            lat1=float(row["lat"]),
            lon1=float(row["lon"]),
            lat2=fire_lats,
            lon2=fire_lons,
        )

        nearby_mask = distances <= radius_km

        if nearby_mask.any():
            nearby_frp = fire_frp[nearby_mask]

            df.loc[idx, "active_fire_count"] = int(nearby_mask.sum())
            df.loc[idx, "mean_frp"] = float(np.nanmean(nearby_frp)) if np.isfinite(nearby_frp).any() else 0.0
            df.loc[idx, "max_frp"] = float(np.nanmax(nearby_frp)) if np.isfinite(nearby_frp).any() else 0.0
            df.loc[idx, "nearest_fire_km"] = float(np.nanmin(distances))

    return df


def risk_level(score: float) -> str:
    """
    Convert numeric risk score to category.
    """
    if score < 25:
        return "Low"
    if score < 50:
        return "Moderate"
    if score < 75:
        return "High"
    return "Extreme"


def compute_rule_based_score(row: pd.Series) -> float:
    """
    Transparent MVP wildfire risk score from 0 to 100.

    Risk drivers:
    - high temperature
    - low humidity
    - high wind speed / gusts
    - low precipitation
    - nearby active fire count
    - nearby FRP
    """
    temperature = row.get("temperature_2m", np.nan)
    humidity = row.get("relative_humidity_2m", np.nan)
    precipitation = row.get("precipitation", np.nan)
    wind_speed = row.get("wind_speed_10m", np.nan)
    wind_gusts = row.get("wind_gusts_10m", np.nan)
    active_fire_count = row.get("active_fire_count", 0)
    mean_frp = row.get("mean_frp", 0.0)

    # Weather risk components
    temp_score = 25.0 * scale01(temperature, 15.0, 40.0)

    # Lower humidity = higher risk.
    humidity_score = 20.0 * (1.0 - scale01(humidity, 20.0, 80.0))

    # Use the stronger signal between sustained wind and gusts.
    wind_signal = max(
        0.0 if pd.isna(wind_speed) else float(wind_speed),
        0.0 if pd.isna(wind_gusts) else float(wind_gusts) * 0.75,
    )
    wind_score = 20.0 * scale01(wind_signal, 5.0, 45.0)

    # Less current precipitation = higher immediate risk.
    # 0 mm gives full dry score, >=5 mm gives 0 dry score.
    precip_score = 15.0 * (1.0 - scale01(precipitation, 0.0, 5.0))

    # Fire context components
    fire_count_score = min(float(active_fire_count) * 5.0, 15.0)
    frp_score = 5.0 * scale01(mean_frp, 0.0, 60.0)

    total = (
        temp_score
        + humidity_score
        + wind_score
        + precip_score
        + fire_count_score
        + frp_score
    )

    return float(max(0.0, min(100.0, total)))


def compute_region_risk(
    regions_df: pd.DataFrame,
    weather_df: pd.DataFrame,
    fires_df: pd.DataFrame,
    fire_radius_km: float = 50.0,
) -> pd.DataFrame:
    """
    Merge region metadata, weather, fire context, and compute risk.
    """
    base = regions_df.merge(
        weather_df.drop(columns=["lat", "lon"], errors="ignore"),
        on="region",
        how="left",
    )

    base = add_fire_context(
        region_weather_df=base,
        fires_df=fires_df,
        radius_km=fire_radius_km,
    )

    base["risk_score"] = base.apply(compute_rule_based_score, axis=1)
    base["risk_score"] = base["risk_score"].round(1)
    base["risk_level"] = base["risk_score"].apply(risk_level)

    sort_order = {
        "Extreme": 4,
        "High": 3,
        "Moderate": 2,
        "Low": 1,
    }

    base["risk_level_rank"] = base["risk_level"].map(sort_order).fillna(0).astype(int)

    base = base.sort_values(
        ["risk_level_rank", "risk_score", "active_fire_count"],
        ascending=[False, False, False],
    ).reset_index(drop=True)

    return base
