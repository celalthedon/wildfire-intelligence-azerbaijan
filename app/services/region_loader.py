
from pathlib import Path
import pandas as pd


REQUIRED_REGION_COLUMNS = ["region", "lat", "lon", "type", "display_name"]


def load_regions(path: str | Path) -> pd.DataFrame:
    """
    Load Azerbaijan region centroid table.

    Expected columns:
    - region
    - lat
    - lon
    - type
    - display_name
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Region file not found: {path}")

    df = pd.read_csv(path)

    missing = [col for col in REQUIRED_REGION_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required region columns: {missing}")

    df = df.copy()
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")

    df = df.dropna(subset=["lat", "lon"]).reset_index(drop=True)

    return df
