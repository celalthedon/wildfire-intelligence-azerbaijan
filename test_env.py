import os

# Temporary Windows/Anaconda OpenMP conflict workaround.
# This MUST be before importing torch/numpy/rasterio/sklearn.
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import sys

print("=" * 60)
print("PYTHON CHECK")
print("=" * 60)
print("Python executable:", sys.executable)
print("Python version:", sys.version)

print("\n" + "=" * 60)
print("PACKAGE CHECK")
print("=" * 60)

try:
    import torch
    print("Torch:", torch.__version__)
    print("CUDA available:", torch.cuda.is_available())
    print("CUDA version:", torch.version.cuda)

    if torch.cuda.is_available():
        print("GPU:", torch.cuda.get_device_name(0))
    else:
        print("GPU: No CUDA GPU detected by PyTorch")

except Exception as e:
    print("Torch error:", repr(e))

try:
    import rasterio
    print("Rasterio:", rasterio.__version__)
except Exception as e:
    print("Rasterio error:", repr(e))

try:
    import numpy as np
    print("NumPy:", np.__version__)
except Exception as e:
    print("NumPy error:", repr(e))

try:
    import pandas as pd
    print("Pandas:", pd.__version__)
except Exception as e:
    print("Pandas error:", repr(e))

try:
    import sklearn
    print("Scikit-learn:", sklearn.__version__)
except Exception as e:
    print("Scikit-learn error:", repr(e))

print("\nDone.")