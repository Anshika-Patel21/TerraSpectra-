# TerraSpectra

### Hyperspectral Crop Disease Forecasting and Geospatial Intelligence

**Domain:** Precision Agriculture & Advanced Computer Vision

## Overview

TerraSpectra is an AI-powered precision agriculture platform designed to support crop disease monitoring, hyperspectral raster analysis and geospatial visualization.

The project aims to identify early crop stress indicators using hyperspectral imagery and a hybrid 3D-CNN and Vision Transformer architecture.

The current integrated prototype combines RGB grapevine disease classification, standalone and hybrid 204-band hyperspectral crop and land-cover classification, GeoTIFF inspection, exploratory spectral analysis and an interactive GIS dashboard. The trained hybrid 3D-CNN + DeiT checkpoint has been integrated and successfully tested on labelled real Salinas pixels through the Windows CPU backend, REST API and React interface.

## Implemented Features

### Machine Learning
- RGB grapevine disease classification using a trained 3D-CNN.
- Four classes: Black Rot, Esca, Healthy and Leaf Blight.
- Prediction confidence and class probabilities.
- Separate RGB DeiT-Tiny Vision Transformer model evaluation.
- Standalone PyTorch 3D-CNN for 16 Salinas crop and land-cover classes, using a 9 × 9 spatial patch across 204 spectral bands.
- Trained hybrid 3D-CNN + DeiT inference on 16 Salinas crop and land-cover classes, with strict checkpoint restoration.

### Backend
- FastAPI inference and health monitoring, including RGB and hyperspectral classification routes.
- GeoTIFF metadata extraction using Rasterio.
- Raster dimensions, spectral bands, CRS, resolution and geographic bounds.
- Sampled spectral band statistics.
- PCA dimensionality reduction with explained-variance summaries for MATLAB cubes.
- Raster tiling and stitching functionality.
- Two-pass, windowed full-raster hybrid crop classification returning a georeferenced class-ID TIFF with NoData awareness and direct-to-disk stitching.

### Frontend and GIS
- Interactive React dashboard with six navigation sections.
- Street and satellite basemap switching.
- Deck.gl polygon overlays, 2D/tilted camera presets and optional MapLibre 3D terrain with draped boundaries.
- Demonstration crop risk heatmap and zone-level filtering.
- Raster tile boundary validation.
- Hyperspectral GeoTIFF upload and metadata inspection.
- MATLAB (.mat) cube upload, pixel row/column inputs, model selection and classification results.
- Dynamic uploaded raster boundary visualization.
- Full raster crop classification preview, TIFF download and georeferenced categorical GIS layer (independent of sample risk).
- Estimated geographic coverage in acres.
- Spectral profile visualization and exploratory outlier detection.
- Historical raster inspection timeline with local browser persistence and paired spectral-profile comparison.
- PCA analysis panel with variance-retention statistics and component chart.
- Lazy-loaded GIS and analysis sections.
- Shared geographic coordinate validation.
- Light and dark themes.
- Live backend health indicator.
- Clear distinction between demonstration data and uploaded raster metadata.

## Technology Stack

| Component | Technologies |
|---|---|
| Deep Learning | TensorFlow, Keras, PyTorch |
| Computer Vision | 3D-CNN, Vision Transformer |
| Geospatial Processing | Rasterio, GDAL |
| Data Processing | NumPy, Pandas, Scikit-learn |
| Backend | FastAPI, Uvicorn |
| Frontend | React, Vite |
| GIS Visualization | Deck.gl, MapLibre GL |
| Basemaps | OpenFreeMap, Esri World Imagery |
| Version Control | Git, GitHub |

## System Architecture

```text
                       React Dashboard
                              |
                            FastAPI
         +--------------------+---------------------+
         |                    |                     |
    RGB leaf image      204-band MATLAB cube    GeoTIFF raster
         |                    |                     |
    RGB 3D-CNN         Hyperspectral 3D-CNN      Rasterio
         |             or 3D-CNN + DeiT*           |
         |                    |              Metadata / spectra
    Disease class      Crop / land-cover class      |
    + confidence       + confidence           GIS / history

* Hybrid inference requires the trained hybrid checkpoint.
```

## Project Structure

```text
TerraSpectra/
|-- backend/
|   |-- app/
|   |-- docs/
|   |-- models/
|   |-- tests/
|-- frontend/
|   |-- src/
|-- data/
|-- models/
|-- notebooks/
|-- reports/
|-- src/
|-- docs/
|-- README.md
```

## Local Setup

Clone the repository and select the final integrated main branch.

```bash
git clone https://github.com/Anshika-Patel21/TerraSpectra-.git
cd TerraSpectra-
git checkout main
```

### Backend (Windows PowerShell)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

The backend expects these model files:

- `backend/models/terraspectra_rgb_3dcnn_best.keras` — RGB classifier.
- `backend/models/terraspectra_3dcnn_best.pth` — standalone Salinas classifier (loaded at startup).
- `backend/models/terraspectra_hybrid_3dcnn_deit_best.pth` — trained hybrid checkpoint (included).
- `models/terraspectra_deit_tiny_best/` — pretrained Vision Transformer assets and configuration; hybrid inference uses the configuration and restores the complete trained checkpoint.

The hybrid route returns HTTP 503 when its trained checkpoint is unavailable. Hybrid checkpoint restoration and inference passed in the existing Windows Python 3.11 / CPU environment (PyTorch 2.16.0, Transformers 4.51.3). A fresh-environment install still needs independent verification.

Backend health: http://localhost:8000/health

API documentation: http://localhost:8000/docs

### Frontend

Open another terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Dashboard: http://localhost:5173

The backend also supports the local frontend development origin on port 5174.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Backend health status |
| POST | /predict | RGB crop disease classification |
| POST | /inspect-raster | GeoTIFF metadata and spectral statistics |
| POST | /tile-raster | Raster tile extraction (ZIP) |
| POST | /predict-raster?tile_size=64&batch_size=32 | Windowed hybrid crop/land-cover classification (single-band GeoTIFF) |
| POST | /predict-hyperspectral?row=15&col=15 | Standalone Salinas pixel classification |
| POST | /predict-hyperspectral-hybrid?row=15&col=15 | Hybrid pixel classification; checkpoint required |
| POST | /reduce-hyperspectral-pca?n_components=30 | PCA reduction and explained-variance summaries for a MATLAB cube |

All prediction and raster upload routes use multipart form field `file`. The hyperspectral routes accept 204-band MATLAB cubes, with zero-based row and column indices. These are pixel coordinates, not GPS coordinates. GeoTIFF inspection is a separate workflow. PCA provides exploratory summaries rather than a classification or downloadable reduced cube. It does not replace the trained models’ required full-band inputs.

## Validation Results

| Test | Result |
|---|---|
| Backend regression and API tests (including trained-checkpoint parity) | 48/48 passed |
| System acceptance tests | 10/10 passed |
| Raster validation tests | 5/5 passed |
| Satellite basemap regression tests | 5/5 passed |
| Dynamic GIS label tests | 6/6 passed |
| Frontend ESLint | Passed |
| Frontend production build | Passed |
| Additional frontend feature unit tests | 13/13 passed |
| PCA service unit tests | 4/4 passed (isolated service) |
| PCA frontend-to-API smoke test | Passed on generated 16 × 16 × 204 cube |
| Terrain and history browser smoke tests | Passed using deterministic test fixtures |
| Python dependency consistency | Passed |
| RGB API integration dataset | 40/40 requests processed |
| RGB API classification accuracy on test subset | 82.5% (33/40) |
| RGB 3D-CNN reported held-out test accuracy | 88.10% |
| Synthetic hyperspectral inspection | 204 bands successfully inspected |
| Synthetic spectral anomaly | Injected band 100 detected |
| Synthetic raster coverage | Approximately 115.04 acres |
| Standalone hyperspectral API smoke test | HTTP 200 on synthetic 32 × 32 × 204 cube |
| Missing hybrid checkpoint handling (prior revision) | HTTP 503 as expected |
| Hybrid model restoration | Passed with strict state-dict loading |
| Real Salinas hybrid smoke test | 3/3 labelled pixels correctly classified |
| Hybrid REST API and frontend | HTTP 200; Grapes Untrained, class 8, confidence 99.99% |
| Hybrid reported best validation accuracy | 99.21% |
| Hybrid reported random-pixel test accuracy | 99.03% (8,120 pixels) |

The RGB API test subset is not an independent external validation dataset. The synthetic hyperspectral smoke test verifies data flow, not accuracy. The real Salinas hybrid smoke test is a separate three-pixel check, not a new accuracy measurement. The supplied hybrid metrics use a stratified random pixel split of one scene; spatial autocorrelation and overlapping patches mean these do not establish spatially independent generalization. See [final integration evidence](docs/FINAL_INTEGRATION_REPORT.md) and [hybrid evaluation metrics](backend/hybrid_salinas_metrics.json).

## Team Contributions

| Member | Responsibility |
|---|---|
| Anshika | Frontend, GIS dashboard and system integration |
| Alphia | Backend, API, geospatial processing and hyperspectral models |
| Nainesh | RGB machine learning, data preparation and model evaluation |

## Current Limitations

- The integrated disease classifier currently operates on RGB images.
- Hyperspectral classification currently predicts Salinas crop and land-cover categories, not diseases. Early disease forecasting remains unvalidated.
- RGB predictions can be unreliable on images outside the training distribution; Leaf Blight recall was 40.82% on the reported held-out test.
- The delivered hybrid checkpoint uses a random pixel split. Fresh spatial-block baseline evaluation and a limited fresh hybrid pilot are now documented; complete hybrid retraining and independent external-scene evaluation remain pending.
- Spectral outliers are exploratory indicators, not validated chemical stress or disease predictions.
- Demonstration risk zones and analytics use sample data.
- GIS visualization currently supports valid EPSG:4326 raster bounds.
- Acreage represents estimated bounding-box coverage, not disease-affected area.
- Historical records represent inspection dates rather than satellite acquisition dates.
- Historical records are stored locally in the browser; comparison of band indices is exploratory and requires compatible calibration and wavelengths.
- Raster uploads currently have a 50 MiB frontend limit; full-raster interactive classification additionally limits inputs to 262,144 pixels. The classification overlay requires a north-up EPSG:4326 raster.
- A 2.269 GiB synthetic raster with 64 valid pixels was processed on CPU using bounded windows. Alphia separately reported Apple MPS inference with CPU fallback and a dense 173 MB synthetic stress test; see [benchmark report](backend/BENCHMARK_REPORT.md). The integrated revision passed CPU regression tests but has not been rerun on Apple MPS or CUDA. Fully dense 2.269 GiB raster engineering validation and real-data spatial-block baseline/pilot evaluation are now recorded. Dense multi-GB trained-checkpoint inference, multi-GB HTTP uploads, external-scene evaluation and disease forecasting remain unverified. The TIFF API copy limit is 8 GiB; frontend limits remain unchanged.
- Satellite imagery and terrain availability depend on external services; production licensing and live geographic coverage require verification.
- Fresh-environment dependency installation requires independent verification.

## Windowed raster processing verification

A 1700 × 1700 × 204 synthetic uncompressed BigTIFF (2.269 GiB on disk) with 64 valid pixels was processed using 64-pixel tiles and batch size 8, on CPU, in 19.84 s including model initialization. Peak process RSS was 1123.64 MiB. All 64 valid pixels were classified; 2,889,936 NoData pixels remained unclassified. Dimensions, CRS and transform matched. This sparse-valid fixture demonstrates windowed service I/O and real-checkpoint inference, not dense-raster performance or model accuracy. See [backend documentation](backend/docs/BACKEND_DOCUMENTATION.md#memory-efficient-raster-inference) for reproduction and limitations.

## Documentation

Additional technical documentation, model evaluations, dataset information and integration contracts are available in the docs and backend/docs directories.

## Project Status

Integrated prototype tested successfully on the local development environment.

The standalone hyperspectral inference pipeline is integrated and smoke-tested. The trained hybrid endpoint is operational and validated through real-data smoke tests, REST API and frontend. Full hyperspectral disease forecasting remains a research objective requiring disease-labelled spectral and temporal data.

## Additional independent evaluation and engineering evidence

See [dense raster, API performance and spatial evaluation results](docs/INDEPENDENT_VALIDATION_AND_PERFORMANCE.md) and [hyperspectral disease dataset preparation](docs/HYPERSPECTRAL_DISEASE_DATASET_PREPARATION.md).
