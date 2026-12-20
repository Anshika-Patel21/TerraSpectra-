# TerraSpectra – Backend Documentation

## Overview

TerraSpectra's FastAPI backend provides RGB grapevine disease classification, 204-band hyperspectral crop and land-cover classification, and geospatial raster services. Backend and hyperspectral development: Alphia. RGB model development: Nainesh. Frontend integration and validation: Anshika Patel.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python, FastAPI, Uvicorn | REST service and local ASGI server |
| TensorFlow / Keras | RGB 3D-CNN inference |
| PyTorch | Standalone and hybrid hyperspectral architecture |
| Transformers / DeiT | Vision Transformer encoder for the hybrid model |
| NumPy, SciPy | Array processing and MATLAB cube loading |
| Rasterio | GeoTIFF metadata, spectral statistics, tiling and stitching |
| Pydantic | Request validation |

## API Contract

| Method and route | Input | Output |
|---|---|---|
| GET /health | None | API process health status |
| POST /predict | JPG, JPEG or PNG | RGB disease class, confidence, per-class probabilities |
| POST /inspect-raster | Raster upload | Metadata and sampled spectral statistics |
| POST /tile-raster | TIFF/GeoTIFF, optional tile_size query (1–2048; default 256) | ZIP of georeferenced tiles |
| POST /predict-hyperspectral | MATLAB .mat, required row and col queries | Standalone Salinas crop/land-cover classification |
| POST /predict-hyperspectral-hybrid | Same as standalone | Hybrid classification; HTTP 503 if the checkpoint is missing |

Uploads use multipart field `file`. Swagger UI is available at http://localhost:8000/docs. CORS allows the local frontend origins http://localhost:5173 and http://localhost:5174.

## Model and Input Details

### RGB 3D-CNN

The active adapter is `app/services/model_adapter_3dcnn.py`, using `models/terraspectra_rgb_3dcnn_best.keras` relative to the backend directory. RGB images are resized to 64 × 64, scaled to [0, 1], and arranged as (1, 3, 64, 64, 1). The four outputs are Black rot, Esca, Healthy and Leaf blight. MobileNetV2 remains an earlier implementation, not the active /predict model.

### Standalone hyperspectral 3D-CNN

The active adapter is `app/services/hyperspectral_3dcnn_adapter.py`, which loads `models/terraspectra_3dcnn_best.pth` at startup. The input is a finite, 204-band MATLAB cube with dimensions (height, width, 204). The requested row and column are zero-based pixel indices. The adapter applies per-band min-max normalization, reflect padding and a 9 × 9 spatial patch. The input tensor has shape (1, 1, 204, 9, 9). The result contains predicted_class_index, dataset_class_id, predicted_class_name, confidence, input_shape, dataset and filename.

### Hybrid 3D-CNN + DeiT

`models/hyperspectral_hybrid.py` defines the CNN feature extractor, spatial-spectral tokenization, projection to the DeiT encoder dimension, transformer layers and 16-class output. The current hybrid adapter loads trained weights lazily and expects `models/terraspectra_hybrid_3dcnn_deit_best.pth` plus the CNN checkpoint and repository-root `models/terraspectra_deit_tiny_best/` assets. The trained hybrid checkpoint is included in this revision. Inference constructs the DeiT encoder from its configuration and strictly restores all trained hybrid parameters; no random-weight inference fallback is used.

Training and inference both apply whole-cube per-band standardization `(cube - mean) / max(std, 1e-6)`, followed by reflect padding and a 9 × 9 spatial patch. The loader supports the Transformers 4.x `encoder.layer` and 5.x `layers` structures and translates equivalent checkpoint parameter names before strict loading. The delivered checkpoint loaded successfully on Windows CPU with Transformers 4.51.3.

Both hyperspectral models classify crop and land-cover categories, not disease. Model confidence is not evaluation accuracy. MATLAB pixel coordinates do not establish geographic coordinates.

## Local Development and Verification

From the backend directory, use a Python virtual environment and the project's requirements:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

The locally verified environment used Python 3.11, TensorFlow 2.21.0, PyTorch 2.16.0 CPU, SciPy 1.15.3, Transformers 4.51.3, NumPy 2.2.6 and Rasterio 1.4.4. Safetensors 0.5.3 was installed. Strict trained hybrid loading, real Salinas prediction and `pip check` passed in this environment. A fresh installation has not yet been independently verified.

Run the backend tests with:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

The existing suite passed 19/19 tests. It covers earlier model-adapter, raster inspection and tiling behavior; it is not a hybrid accuracy evaluation.

Standalone hyperspectral smoke test using a compatible local MATLAB cube:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/predict-hyperspectral?row=15&col=15" -F "file=@C:/path/to/cube.mat"
```

Replace the example path with an existing cube and use valid coordinates. A verified real-data hybrid test is:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/predict-hyperspectral-hybrid?row=155&col=71" -F "file=@$env:USERPROFILE/Downloads/Salinas_corrected.mat"
```

Expected result for the original Salinas cube: HTTP 200, class ID 8 (`Grapes Untrained`), confidence approximately 0.9999, dimensions 512 × 217 × 204. The ground-truth class was checked using `Salinas_gt.mat`. Three labelled pixels were correctly classified in a local smoke test; this is not independent accuracy evaluation.

Dataset files: [Salinas_corrected.mat](https://zenodo.org/records/15771735/files/Salinas_corrected.mat?download=1) and [Salinas_gt.mat](https://zenodo.org/records/15771735/files/Salinas_gt.mat?download=1).

## Project Structure

```text
backend/
  app/
    main.py
    services/
      model_adapter_3dcnn.py
      hyperspectral_3dcnn_adapter.py
      hyperspectral_hybrid_adapter.py
      raster_service.py
      raster_tiling_service.py
  models/
    hyperspectral_3dcnn.py
    hyperspectral_hybrid.py
    terraspectra_rgb_3dcnn_best.keras
    terraspectra_3dcnn_best.pth
    terraspectra_hybrid_3dcnn_deit_best.pth
  hybrid_salinas_metrics.json
  tests/
  train_hybrid_salinas.py
  requirements.txt
  docs/
    BACKEND_DOCUMENTATION.md
```

For the full integration evidence and remaining limitations, see [Final integration report](../../docs/FINAL_INTEGRATION_REPORT.md).
