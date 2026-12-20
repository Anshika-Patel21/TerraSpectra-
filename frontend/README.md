# TerraSpectra Frontend and GIS Dashboard

## Overview

The TerraSpectra frontend provides an interactive crop intelligence dashboard integrating machine learning inference, hyperspectral raster inspection, spectral visualization and geographic information systems.

## Frontend Developer

Anshika Patel - Frontend Development, GIS Visualization and System Integration.

## Technology Stack

- React
- Vite
- JavaScript and CSS
- Deck.gl
- MapLibre GL
- OpenFreeMap street basemap
- Esri World Imagery satellite basemap
- FastAPI REST API integration

## Dashboard Modules

| Module | Functionality |
|---|---|
| Overview | Demonstration farm metrics and geospatial overview |
| GIS Map | Interactive risk zones, raster boundaries and basemap switching |
| Analytics | Demonstration risk distribution and chemical anomaly indicators |
| AI Disease Detection | RGB disease classification, hyperspectral crop classification, raster inspection and spectral profiles |
| Historical Data | Persistent raster inspection history and timeline |
| Settings | Dashboard configuration and theme controls |

## GIS Implementation

The dashboard supports three visualization modes:

1. Risk Heatmap: Demonstration crop risk polygons with filtering and zone selection.
2. Raster Validation: Visualization of 16 extracted GeoTIFF tile boundaries.
3. Uploaded Raster: Dynamic geographic boundaries derived from uploaded raster metadata.

Street and satellite basemaps preserve interactive polygon overlays.

The Perspective controls switch between a 2D overhead camera and a 55-degree tilted view. The camera tilt does not represent terrain elevation or a new disease layer. Camera preset tests: `node --test tests/mapPerspective.test.js` (from `frontend`).

Uploaded raster coverage is estimated in acres using geographic bounding-box coordinates and a spherical Earth area calculation.

## Hyperspectral Raster Inspection

- GeoTIFF file upload with a 50 MiB frontend size limit.
- Raster dimensions and spectral band count.
- Coordinate reference system and georeferencing availability.
- Geographic boundaries and spatial resolution.
- Spectral band mean and standard deviation statistics.
- Exploratory spectral outlier detection.
- Dynamic GIS boundary visualization.

Shared validation prevents unsupported CRS, missing georeferencing and invalid geographic boundaries from being displayed on the map.

## Hyperspectral Crop Classification

- Upload a non-empty MATLAB (.mat) cube, up to 150 MiB.
- Select the standalone hyperspectral 3D-CNN or hybrid 3D-CNN + DeiT model.
- Enter zero-based pixel row and column indices. The cube must have 204 spectral bands.
- Display the predicted Salinas class, dataset class ID, confidence, input dimensions, selected coordinates and model name.
- Show API errors for invalid inputs, unavailable backend and missing hybrid checkpoint. Disable controls while a request is in progress.

This is a crop and land-cover classifier, independent of the GeoTIFF inspection workflow. Pixel indices are not geographic coordinates, and returned confidence is not model accuracy. The trained hybrid checkpoint is included and the interface has been verified against real labelled Salinas data.

## Historical Timeline

The historical timeline stores up to 20 raster inspection records using browser localStorage.

Users can revisit metadata, spectral profiles and geographic boundaries through an interactive timeline slider.

Records represent inspection timestamps, not satellite acquisition dates.

## API Integration

| Endpoint | Frontend Usage |
|---|---|
| GET /health | Backend availability indicator |
| POST /predict | RGB image disease classification |
| POST /inspect-raster | Raster metadata and spectral analysis |
| POST /predict-hyperspectral | Standalone 204-band pixel classification |
| POST /predict-hyperspectral-hybrid | Hybrid classification; trained checkpoint required |

The API base URL can be configured using VITE_API_BASE_URL.

Default API URL: http://localhost:8000

## Local Development

Run the backend before starting the frontend.

```powershell
npm.cmd ci
npm.cmd run dev
```

Default frontend URL: http://localhost:5173

Alternative development port:

```powershell
npm.cmd run dev -- --port 5174 --strictPort
```

## Validation Commands

```powershell
npm.cmd run lint
npm.cmd run build
```

## Key Components

| Component | Responsibility |
|---|---|
| App.jsx | Navigation and shared application state |
| Header.jsx | Backend health monitoring |
| HeatmapMap.jsx | GIS overlays and basemap controls |
| ImagePrediction.jsx | RGB classification interface |
| HyperspectralPrediction.jsx | MATLAB cube upload, model selection and hyperspectral classification |
| HyperspectralPrediction.css | Hyperspectral classification panel styling |
| RasterUpload.jsx | GeoTIFF upload and metadata display |
| SpectralProfile.jsx | Spectral visualization and outlier detection |
| HistoricalTimeline.jsx | Historical inspection navigation |
| utils/rasterValidation.js | Shared geographic validation |

## Verified Results

- ESLint passed.
- Production build passed.
- 10/10 system acceptance tests passed.
- 5/5 satellite basemap regression tests passed.
- 6/6 dynamic GIS label tests passed.
- 5/5 raster validation tests passed.
- Synthetic 204-band raster successfully inspected.
- Deliberately injected spectral anomaly at band 100 detected.
- Synthetic raster bounding-box coverage estimated at 115.04 acres.
- Historical records retained after browser refresh.
- Light and dark theme readability verified.
- Hyperspectral classification interface smoke-tested with synthetic 32 × 32 × 204 cube.
- Invalid coordinates and missing hybrid checkpoint displayed controlled errors in earlier smoke tests.
- Trained hybrid frontend test: `Salinas_corrected.mat`, row 155, column 71, class ID 8 (`Grapes Untrained`), confidence 99.99%, shape 512 × 217 × 204; matching API response HTTP 200.
- RGB labelled sample `leaf blight001.jpg` classified as Leaf blight at 49.91% confidence; model confidence is not correctness or accuracy.

## Current Limitations

- Demonstration risk polygons and analytics are not live disease predictions.
- Both standalone and trained hybrid hyperspectral crop classification are integrated; genuine hyperspectral disease classification and forecasting are not established.
- Spectral outliers do not establish chemical stress or disease.
- Geographic visualization currently requires valid EPSG:4326 bounds.
- Acreage represents bounding-box coverage, not disease-affected land.
- Historical storage is browser-local.
- Satellite imagery depends on external service availability.
- Production imagery licensing requires verification.
- The production build reports a non-blocking bundle-size warning.

## Status

Frontend and GIS prototype implemented, integrated and locally tested.

Hybrid checkpoint loading and real-data end-to-end smoke testing passed. Spatially independent model evaluation, fresh-environment installation and production-scale validation remain future work.
