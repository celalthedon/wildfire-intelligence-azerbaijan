# Methodology

## Project Scope

Wildfire Intelligence Azerbaijan is a research and portfolio prototype that connects computer vision, tabular modeling, explainability, and geospatial dashboarding into one wildfire intelligence workflow.

It is not an official emergency alert system and should not be used as the sole basis for operational decisions.

## Pipeline Summary

1. Satellite event data is inspected in `01_ts_satfire_eda.ipynb` to understand bands, masks, event coverage, and target availability.
2. U-Net experiments in `02_unet_active_fire_segmentation.ipynb` train pixel-level active-fire segmentation models.
3. `03_firepred_weather_feature_engineering.ipynb` builds day-level FirePred-style features from satellite and weather inputs.
4. `04_tabular_risk_model.ipynb` trains Random Forest classifiers for fire presence and high-fire activity.
5. `05_fusion_model.ipynb` compares tabular risk probabilities with segmentation metrics and spatial evidence.
6. `06_explainability_and_maps.ipynb` creates feature importance outputs and representative case studies.
7. `07_full_dataset_final_training.ipynb` trains the final full-dataset U-Net and evaluates threshold sensitivity.
8. `08_azerbaijan_live_fire_risk_dashboard_prototype.ipynb` generates Azerbaijan dashboard data from region centroids, NASA FIRMS detections, and Open-Meteo weather.

## Dashboard Risk Score

The dashboard score is a transparent 0-100 rule-based MVP. It combines:

- Temperature.
- Relative humidity.
- Precipitation.
- Wind speed and gusts.
- Nearby FIRMS active fire count.
- Nearby fire radiative power.

The score is intentionally explainable and simple. It is useful for portfolio review and decision-support prototyping, but it is not calibrated as a production fire spread or emergency warning model.

## Reproducibility Notes

Raw satellite datasets and large U-Net checkpoints are not committed to Git. The notebook pipeline documents how the experimental artifacts were created, and selected CSV/JSON/PNG outputs are kept for review.
