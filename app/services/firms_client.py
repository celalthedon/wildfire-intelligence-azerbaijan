
from __future__ import annotations

from io import StringIO
import pandas as pd
import requests


FIRMS_AREA_BASE_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"


FIRMS_COLUMNS_FALLBACK = [
    "latitude",
    "longitude",
    "brightness",
    "scan",
    "track",
    "acq_date",
    "acq_time",
    "satellite",
    "instrument",
    "confidence",
    "version",
    "bright_t31",
    "frp",
    "daynight",
    "source",
]


def empty_firms_df() -> pd.DataFrame:
    return pd.DataFrame(columns=FIRMS_COLUMNS_FALLBACK)


def normalize_firms_dataframe(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """
    Normalize FIRMS fire detections across MODIS/VIIRS sources.
    """
    if df.empty:
        out = empty_firms_df()
        out["source"] = []
        return out

    df = df.copy()
    df["source"] = source

    for col in ["latitude", "longitude", "frp"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "acq_date" in df.columns and "acq_time" in df.columns:
        acq_time_str = df["acq_time"].astype(str).str.zfill(4)
        df["acq_datetime_utc"] = pd.to_datetime(
            df["acq_date"].astype(str) + " " + acq_time_str,
            format="%Y-%m-%d %H%M",
            errors="coerce",
            utc=True,
        )
    else:
        df["acq_datetime_utc"] = pd.NaT

    df = df.dropna(subset=["latitude", "longitude"]).reset_index(drop=True)

    return df


def fetch_firms_area_source(
    map_key: str | None,
    source: str,
    bbox: tuple[float, float, float, float],
    day_range: int = 1,
    timeout: int = 30,
) -> pd.DataFrame:
    """
    Fetch NASA FIRMS fire detections for one source and bounding box.

    bbox order:
    lon_min, lat_min, lon_max, lat_max

    If MAP_KEY is missing, returns an empty dataframe instead of crashing.
    """
    if map_key is None or str(map_key).strip() == "" or str(map_key).startswith("your_"):
        return empty_firms_df()

    lon_min, lat_min, lon_max, lat_max = bbox
    bbox_str = f"{lon_min},{lat_min},{lon_max},{lat_max}"

    day_range = int(max(1, min(day_range, 5)))

    url = f"{FIRMS_AREA_BASE_URL}/{map_key}/{source}/{bbox_str}/{day_range}"

    response = requests.get(url, timeout=timeout)

    if response.status_code != 200:
        raise RuntimeError(
            f"FIRMS request failed for {source}. "
            f"Status={response.status_code}. Text={response.text[:300]}"
        )

    text = response.text.strip()

    if not text or "latitude" not in text.lower():
        return empty_firms_df()

    df = pd.read_csv(StringIO(text))

    return normalize_firms_dataframe(df, source=source)


def fetch_firms_area_all_sources(
    map_key: str | None,
    sources: list[str] | tuple[str, ...],
    bbox: tuple[float, float, float, float],
    day_range: int = 1,
    timeout: int = 30,
) -> pd.DataFrame:
    """
    Fetch FIRMS detections for multiple satellite products.
    """
    frames = []

    for source in sources:
        try:
            df_source = fetch_firms_area_source(
                map_key=map_key,
                source=source,
                bbox=bbox,
                day_range=day_range,
                timeout=timeout,
            )

            if not df_source.empty:
                frames.append(df_source)

        except Exception as exc:
            error_df = empty_firms_df()
            error_df.loc[0, "source"] = source
            error_df.loc[0, "fetch_error"] = str(exc)
            frames.append(error_df)

    if not frames:
        return empty_firms_df()

    combined = pd.concat(frames, ignore_index=True, sort=False)

    if "latitude" in combined.columns and "longitude" in combined.columns:
        combined = combined.dropna(subset=["latitude", "longitude"]).reset_index(drop=True)

    return combined
