
from __future__ import annotations

import time
import requests
import pandas as pd


OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


CURRENT_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "wind_gusts_10m",
]


def fetch_open_meteo_current(
    lat: float,
    lon: float,
    timeout: int = 30,
) -> dict:
    """
    Fetch current weather for one coordinate from Open-Meteo.

    Open-Meteo does not require an API key for normal forecast/current usage.
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": ",".join(CURRENT_VARIABLES),
        "timezone": "Asia/Baku",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
    }

    response = requests.get(
        OPEN_METEO_FORECAST_URL,
        params=params,
        timeout=timeout,
    )

    response.raise_for_status()
    data = response.json()

    current = data.get("current", {})

    return {
        "weather_time": current.get("time"),
        "temperature_2m": current.get("temperature_2m"),
        "relative_humidity_2m": current.get("relative_humidity_2m"),
        "precipitation": current.get("precipitation"),
        "wind_speed_10m": current.get("wind_speed_10m"),
        "wind_gusts_10m": current.get("wind_gusts_10m"),
    }


def fetch_weather_for_regions(
    regions_df: pd.DataFrame,
    timeout: int = 30,
    sleep_seconds: float = 0.15,
) -> pd.DataFrame:
    """
    Fetch current weather for every region centroid.

    Returns one row per region.
    """
    rows = []

    for _, row in regions_df.iterrows():
        region = row["region"]
        lat = float(row["lat"])
        lon = float(row["lon"])

        try:
            weather = fetch_open_meteo_current(
                lat=lat,
                lon=lon,
                timeout=timeout,
            )

            rows.append({
                "region": region,
                "lat": lat,
                "lon": lon,
                **weather,
                "weather_status": "ok",
                "weather_error": None,
            })

        except Exception as exc:
            rows.append({
                "region": region,
                "lat": lat,
                "lon": lon,
                "weather_time": None,
                "temperature_2m": None,
                "relative_humidity_2m": None,
                "precipitation": None,
                "wind_speed_10m": None,
                "wind_gusts_10m": None,
                "weather_status": "error",
                "weather_error": str(exc),
            })

        time.sleep(sleep_seconds)

    return pd.DataFrame(rows)
