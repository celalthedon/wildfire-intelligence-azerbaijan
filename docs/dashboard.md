# Dashboard Data Flow

## Overview

The Streamlit dashboard is designed to open in demo mode without live API calls. On a local machine it can also use a live cache generated from NASA FIRMS and Open-Meteo.

## Inputs

- `data/azerbaijan_regions.csv` - Azerbaijan region centroid table.
- `data/demo/azerbaijan_region_risk_demo.csv` - committed demo risk table.
- `data/demo/azerbaijan_active_fires_demo.csv` - committed demo FIRMS detections.
- `data/demo/azerbaijan_dashboard_summary_demo.json` - committed demo summary.
- `data/live_cache/` - ignored local runtime cache for latest generated data.

## Runtime Loading Order

For each dashboard dataset, `app/streamlit_app.py` tries:

1. `data/live_cache/*_latest.*`
2. `data/demo/*_demo.*`

If neither file exists, the app shows a clear Streamlit error with the expected file paths.

## External Services

The dashboard itself does not need external API calls to open. Live cache generation can use:

- NASA FIRMS area API with `FIRMS_MAP_KEY`.
- Open-Meteo forecast/current weather API.

Open-Meteo does not require a key for normal current weather usage. NASA FIRMS requires a local key stored in `.env`.

## Risk Score

The MVP risk score is rule-based and ranges from 0 to 100. It combines weather dryness, wind, precipitation, nearby active fire counts, and nearby fire radiative power.

Risk levels:

- 0-25: Low.
- 25-50: Moderate.
- 50-75: High.
- 75-100: Extreme.

## Safety Note

NASA FIRMS detections are thermal anomalies and may include non-wildfire sources. The score is a prototype decision-support signal, not an official warning system.
