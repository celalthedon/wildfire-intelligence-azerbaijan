# Models

This folder is reserved for trained model artifacts.

## Committed

Small tabular Random Forest model files may be committed when they remain lightweight:

- `tabular_random_forest_fire_present.joblib`
- `tabular_random_forest_high_fire_activity.joblib`

## Not Committed by Default

Large PyTorch U-Net checkpoints are ignored by `.gitignore`:

- `*.pth`
- `*.pt`
- `*.ckpt`

The local project may contain files such as:

- `unet_active_fire_final_full_dataset_best.pth`
- `unet_active_fire_final_full_dataset_last.pth`
- `unet_active_fire_baseline.pth`

Reproduce these checkpoints with `notebooks/07_full_dataset_final_training.ipynb`, or publish them separately with Git LFS, GitHub Releases, or another model registry.
