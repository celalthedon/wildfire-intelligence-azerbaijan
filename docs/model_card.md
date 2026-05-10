# Model Card

## Models

This repository contains two modeling tracks:

- U-Net active-fire segmentation models trained on TS-SatFire / FirePred-style satellite imagery.
- Random Forest tabular classifiers trained on engineered wildfire activity features.

## Intended Use

The models are intended for research, portfolio demonstration, and decision-support exploration. They are not validated for emergency response, public safety alerts, insurance decisions, or government-grade wildfire forecasting.

## U-Net Segmentation

The U-Net models estimate active-fire masks from satellite imagery. They provide spatial evidence about fire-like regions and are evaluated with Dice, IoU, precision, and recall.

Final full-dataset summary:

- Valid samples: 3,556.
- Unique events: 178.
- Selected threshold: 0.60.
- Test Dice: 0.549.
- Test IoU: 0.453.
- Test precision: 0.691.
- Test recall: 0.614.

Known limitations:

- Active-fire pixels are sparse.
- Small fires are difficult because small spatial shifts can strongly affect Dice and IoU.
- Threshold selection matters.
- The segmentation model is not directly used as the live dashboard predictor.

## Tabular Random Forest

The tabular models estimate fire presence or high-fire activity from engineered day-level features. Explainability outputs indicate that previous-day active fire intensity and seasonal/date-related features are important signals.

Known limitations:

- Features depend on source data quality and temporal alignment.
- Same-day target masks and evaluation metrics are used only for evaluation and explanation, not as prediction-time inputs.
- The model is not currently deployed inside the live Azerbaijan dashboard.

## Dashboard Risk Engine

The deployed Streamlit dashboard uses a transparent rule-based 0-100 score from weather and FIRMS context. This keeps the MVP explainable and runnable without requiring heavy model checkpoints.

## Storage Policy

Large U-Net checkpoint files are ignored by default. Recreate them with the final training notebook or manage them with Git LFS / external release assets if needed.
