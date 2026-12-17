# TerraSpectra

### Hyperspectral Crop Disease Forecasting and Geospatial Intelligence

**Domain:** Precision Agriculture & Advanced Computer Vision

## Overview

TerraSpectra is an AI-powered precision agriculture platform designed to support crop disease monitoring, hyperspectral raster analysis and geospatial visualization.

The project aims to identify early crop stress indicators using hyperspectral imagery and a hybrid 3D-CNN and Vision Transformer architecture.

The current integrated prototype combines RGB crop disease classification, hyperspectral raster inspection, exploratory spectral analysis and an interactive GIS dashboard.

## Implemented Features

### Machine Learning
- RGB grapevine disease classification using a trained 3D-CNN.
- Four classes: Black Rot, Esca, Healthy and Leaf Blight.
- Prediction confidence and class probabilities.
- Separate Vision Transformer model evaluation.

### Backend
- FastAPI inference and health monitoring.
- GeoTIFF metadata extraction using Rasterio.
- Raster dimensions, spectral bands, CRS, resolution and geographic bounds.
- Sampled spectral band statistics.
- Raster tiling and stitching functionality.

### Frontend and GIS
- Interactive React dashboard with six navigation sections.
- Street and satellite basemap switching.
- Deck.gl geospatial polygon overlays.
- Demonstration crop risk heatmap and zone-level filtering.
- Raster tile boundary validation.
- Hyperspectral GeoTIFF upload and metadata inspection.
- Dynamic uploaded raster boundary visualization.
- Estimated geographic coverage in acres.
- Spectral profile visualization and exploratory outlier detection.
- Historical raster inspection timeline with local browser persistence.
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
RGB Image / Hyperspectral GeoTIFF
                |
                v
          React Dashboard
                |
                v
            FastAPI
           /       \
          v         v
   RGB 3D-CNN    Rasterio
   Classification  Metadata / Spectral Statistics
          |         |
          v         v
   Disease Result  GIS Visualization
                    |
                    v
             Historical Timeline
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

Clone the repository and select the integrated development branch.

```bash
git clone https://github.com/Anshika-Patel21/TerraSpectra-.git
cd TerraSpectra-
git checkout integration-midweek
```

### Backend (Windows PowerShell)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Ensure the trained RGB model checkpoint is available in the expected backend models directory.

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
| POST | /tile-raster | Raster tile extraction |

## Validation Results

| Test | Result |
|---|---|
| Backend unit tests | 19/19 passed |
| System acceptance tests | 10/10 passed |
| Raster validation tests | 5/5 passed |
| Satellite basemap regression tests | 5/5 passed |
| Dynamic GIS label tests | 6/6 passed |
| Frontend ESLint | Passed |
| Frontend production build | Passed |
| Python dependency consistency | Passed |
| RGB API integration dataset | 40/40 requests processed |
| RGB API classification accuracy on test subset | 82.5% (33/40) |
| RGB 3D-CNN reported held-out test accuracy | 88.10% |
| Synthetic hyperspectral inspection | 204 bands successfully inspected |
| Synthetic spectral anomaly | Injected band 100 detected |
| Synthetic raster coverage | Approximately 115.04 acres |

The RGB API test subset is not an independent external validation dataset.

## Team Contributions

| Member | Responsibility |
|---|---|
| Anshika | Frontend, GIS dashboard and system integration |
| Alphia | Backend, API and geospatial processing |
| Nainesh | RGB machine learning and model evaluation |
| Soni | Hyperspectral machine learning |

## Current Limitations

- The integrated disease classifier currently operates on RGB images.
- Genuine hyperspectral disease inference and early disease forecasting remain pending integration and validation.
- Spectral outliers are exploratory indicators, not validated chemical stress or disease predictions.
- Demonstration risk zones and analytics use sample data.
- GIS visualization currently supports valid EPSG:4326 raster bounds.
- Acreage represents estimated bounding-box coverage, not disease-affected area.
- Historical records represent inspection dates rather than satellite acquisition dates.
- Historical records are stored locally in the browser.
- Raster uploads currently have a 50 MiB frontend limit.
- Multi-GB raster processing and GPU inference performance require further validation.
- Satellite imagery availability depends on external services; production licensing requires verification.
- Fresh-environment dependency installation requires independent verification.

## Documentation

Additional technical documentation, model evaluations, dataset information and integration contracts are available in the docs and backend/docs directories.

## Project Status

Integrated prototype tested successfully on the local development environment.

Full hyperspectral disease forecasting remains a project objective pending model integration and scientific validation.
