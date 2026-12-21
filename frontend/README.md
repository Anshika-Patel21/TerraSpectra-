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
| AI Disease Detection | RGB disease classification, hyperspectral crop classification, PCA analysis, raster inspection and spectral profiles |
| Historical Data | Persistent raster inspection timeline and paired spectral-profile comparison |
| Settings | Dashboard configuration and theme controls |

## GIS Implementation

The dashboard supports four visualization modes:

1. Risk Heatmap: Demonstration crop risk polygons with filtering and zone selection.
2. Raster Validation: Visualization of 16 extracted GeoTIFF tile boundaries.
3. Uploaded Raster: Dynamic geographic boundaries derived from uploaded raster metadata.
4. Crop Classification: The trained hybrid model’s returned single-band GeoTIFF, colorized by Salinas class ID and aligned with its geographic footprint.

Street and satellite basemaps preserve interactive polygon overlays and the native classification image layer.

- **2D View / 3D Perspective**: overhead and 55-degree tilted camera presets.
- **Enable 3D Terrain**: loads an actual elevation mesh (Terrarium DEM), with MapLibre-native polygon layers draped over terrain. Flat views continue to use Deck.gl overlays. The elevation toggle is independent of disease and raster analysis.
- DEM source: [Mapzen / Tilezen global elevation tiles on AWS](https://registry.opendata.aws/terrain-tiles/). [Provider attribution and licence details](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). Internet access and WebGL are required; if the elevation source fails, the flat map remains available. For a compatible mirror of the same Mapzen Terrarium tiles, configure `VITE_TERRAIN_TILE_URL` in `.env`.
- Terrain resolution is limited by the DEM, not the uploaded raster. It does not establish survey-grade farm topography or model predictions.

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

## Full Raster Crop Classification

1. In AI Disease Detection, select a Salinas-compatible 204-band TIFF/GeoTIFF (up to 50 MiB) and click **Inspect Raster**.
2. Click **Classify full raster**. The frontend sends the original file to `POST /predict-raster?batch_size=32`. Use a backend containing Alphia's full raster endpoint. Running inference may take several minutes on CPU; cancelling the browser request does not guarantee server cancellation.
3. The returned single-band GeoTIFF is decoded locally with GeoTIFF.js and checked for matching dimensions and valid class IDs (1–16, 0 for nodata). The categorical preview, counts and percentages represent the returned model output.
4. Download the original classification GeoTIFF, or choose **View classification on GIS Map** for a north-up EPSG:4326 raster. The overlay uses the verified bounds and nearest-neighbor class colors, with a pixel class/row/column tooltip.
5. For other coordinate systems or rotated rasters, the preview and GeoTIFF download remain available, but the GIS overlay is disabled. The current interactive input limit is 262,144 pixels and each dimension must be at least five pixels. The result remains in memory during the browser session; it is not saved to inspection history.

The model predicts Salinas crops/land cover, not chemical stress or disease. An arbitrary 204-band raster may not be spectrally compatible with the trained model. The interactive limit is not a backend memory or GPU throughput guarantee.

## Hyperspectral Crop Classification

- Upload a non-empty MATLAB (.mat) cube, up to 150 MiB.
- Select the standalone hyperspectral 3D-CNN or hybrid 3D-CNN + DeiT model.
- Enter zero-based pixel row and column indices. The cube must have 204 spectral bands.
- Display the predicted Salinas class, dataset class ID, confidence, input dimensions, selected coordinates and model name.
- Show API errors for invalid inputs, unavailable backend and missing hybrid checkpoint. Disable controls while a request is in progress.

The MATLAB classifier operates on a selected pixel; the full-raster GeoTIFF workflow uses the same trained hybrid model for multiple pixels. Pixel indices are not geographic coordinates, and returned confidence is not model accuracy. The trained hybrid checkpoint is included and the interface has been verified against real labelled Salinas data.

## Hyperspectral PCA Analysis

- Open AI Disease Detection and select a non-empty MATLAB cube (up to 150 MiB).
- Choose 1–204 principal components (default 30) and run PCA using `POST /reduce-hyperspectral-pca`.
- The frontend validates the returned original/reduced shapes, explained-variance ratios, and cumulative variance. The results include reduction percentage, retained variance, a chart and per-component table.
- Run the latest integrated backend with scikit-learn installed (`scikit-learn==1.7.2` in the backend requirements). An older backend will return a controlled unavailable-endpoint message.
- PCA is a separate analytical workflow. The endpoint returns summaries, not a downloadable reduced cube; do not substitute PCA components for the trained 204-band model inputs.

## Historical Timeline

The historical timeline stores up to 20 raster inspection records using browser localStorage.

Users can revisit metadata, spectral profiles and geographic boundaries through an interactive timeline slider.

Select a reference inspection to compare matching finite band means on a common graph, with mean and maximum absolute differences and an optional per-band table. Mismatched band counts or missing profiles are handled; a differing spatial grid is flagged.

Records represent inspection timestamps, not satellite acquisition dates. Matching band indices do not establish matching wavelengths or calibrated values; this is exploratory comparison, not validated disease or crop health progression.

## API Integration

| Endpoint | Frontend Usage |
|---|---|
| GET /health | Backend availability indicator |
| POST /predict | RGB image disease classification |
| POST /inspect-raster | Raster metadata and spectral analysis |
| POST /predict-raster | Full raster crop classification; downloads a georeferenced class-ID TIFF |
| POST /predict-hyperspectral | Standalone 204-band pixel classification |
| POST /predict-hyperspectral-hybrid | Hybrid classification; trained checkpoint required |
| POST /reduce-hyperspectral-pca | PCA shape and explained-variance statistics |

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
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

## Key Components

| Component | Responsibility |
|---|---|
| App.jsx | Navigation and shared application state |
| Header.jsx | Backend health monitoring |
| HeatmapMap.jsx | Deck.gl flat overlays, MapLibre terrain overlays and camera/basemap controls |
| utils/mapTerrain.js | Terrarium DEM and draped polygon layer management |
| utils/mapPerspective.js | Camera preset logic |
| ImagePrediction.jsx | RGB classification interface |
| HyperspectralPrediction.jsx | MATLAB cube upload, model selection and hyperspectral classification |
| HyperspectralPrediction.css | Hyperspectral classification panel styling |
| RasterUpload.jsx | GeoTIFF inspection and full raster classification request |
| RasterClassificationResult.jsx | Categorical preview, class legend, download and GIS navigation |
| utils/rasterClassification.js | GeoTIFF decoding, palette, coordinate picking and native overlay |
| SpectralProfile.jsx | Spectral visualization and outlier detection |
| HistoricalTimeline.jsx | Historical inspection navigation |
| SpectralComparison.jsx | Paired band-mean visualization |
| PcaAnalysis.jsx | PCA upload, API integration and variance visualization |
| utils/pcaAnalysis.js | PCA input and response validation |
| utils/spectralComparison.js | Matching bands and exploratory difference statistics |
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

### Additional frontend verification

- 18 automated tests cover camera presets, terrain source and overlay lifecycle, PCA input/response validation, historical profile comparison, raster classification limits, palette, geographic picking and overlay lifecycle.
- Fresh frontend dependency installation (`npm ci --ignore-scripts`), ESLint and production build passed.
- Browser smoke checks use deterministic street/satellite/DEM tile fixtures and two mocked inspection responses. PCA uses the actual integrated route and PCA service with a generated 16 × 16 × 204 cube in an isolated FastAPI test server (no model adapters loaded). This is not a real Salinas accuracy or live imagery coverage test.
- Run a deployment-specific check using live imagery/DEM tiles and your real dataset. See the checklist below.

### Live acceptance checklist

1. Switch 2D and 3D camera views; enable terrain in GIS Map. Confirm DEM attribution, geographic overlays, selection and tooltips.
2. Switch street/satellite and Risk Heatmap/Raster Validation/Uploaded Raster with terrain enabled. Disable terrain to restore Deck.gl view.
3. Run PCA with `Salinas_corrected.mat` and 30 components against the latest integrated backend; verify 512 × 217 × 204 to 512 × 217 × 30, actual explained variance and invalid input handling.
4. Inspect two compatible GeoTIFFs and compare their profiles in Historical Data; confirm correct legends and differences. Reload to check history persists.
5. Check both themes, smaller viewport sizes, and failure handling for unavailable backend/DEM.

## Full raster integration verification — December 21, 2026

- Frontend lint, production build and 18/18 automated frontend tests passed.
- Independent Linux end-to-end test with the actual trained hybrid checkpoint and Alphia's published endpoint: synthetic north-up EPSG:4326 GeoTIFF, 8 × 8 pixels, 204 bands, HTTP 200.
- The downloaded TIFF preserved the dimensions, CRS and affine transform, and contained 64 valid class IDs. The browser displayed the decoded output, class counts, per-pixel tooltip and downloadable original TIFF; switching to the sample risk layer and back passed. The street background was a deterministic test style; crop classifications were actual API output, not mocked.
- The test verifies functionality, not crop accuracy, real-scene geolocation, multi-GB processing, or GPU throughput.

## Current Limitations

- Demonstration risk polygons and analytics are not live disease predictions.
- Both standalone and trained hybrid hyperspectral crop classification are integrated; genuine hyperspectral disease classification and forecasting are not established.
- Spectral outliers do not establish chemical stress or disease.
- Geographic visualization currently requires valid EPSG:4326 bounds.
- Acreage represents bounding-box coverage, not disease-affected land.
- Historical storage is browser-local.
- Satellite imagery depends on external service availability.
- Production imagery licensing requires verification.
- The production build uses lazy-loaded GIS and analysis sections so the application shell is smaller. MapLibre/Deck.gl and the map worker remain large and can still generate non-blocking bundle-size warnings.
- Terrain availability and production usage terms depend on the external elevation and basemap providers.

## Status

Frontend and GIS prototype implemented, integrated and locally tested.

Hybrid checkpoint loading and real-data end-to-end smoke testing passed. Spatially independent model evaluation, fresh-environment installation and production-scale validation remain future work.
