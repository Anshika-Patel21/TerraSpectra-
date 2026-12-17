# TerraSpectra - Final Integration and Validation Report

## 1. Project Information

Project: TerraSpectra
Domain: Precision Agriculture and Advanced Computer Vision
Integration Branch: integration-midweek
Validation Date: 16 December 2026

## 2. Integration Objective

Integrate the frontend dashboard, backend services, machine learning inference and geospatial processing into a functional agricultural intelligence prototype.

The long-term objective is hyperspectral crop disease forecasting using a hybrid 3D-CNN and Vision Transformer architecture.

## 3. Team Responsibilities

| Member | Responsibility |
|---|---|
| Anshika Patel | Frontend, GIS visualization and system integration |
| Alphia | Backend APIs and raster processing |
| Nainesh | RGB machine learning and model evaluation |
| Soni | Hyperspectral machine learning |

## 4. Integrated Components

### Machine Learning
- Trained RGB 3D-CNN classification model.
- Four grapevine disease and health classes.
- Prediction confidence and class probabilities.
- Separate Vision Transformer evaluation.

### Backend
- FastAPI health and inference endpoints.
- GeoTIFF metadata extraction.
- Sampled spectral band statistics.
- Raster tiling and stitching.
- Local development CORS configuration.

### Frontend and GIS
- Interactive agricultural intelligence dashboard.
- Demonstration risk polygons and zone filtering.
- Street and satellite basemap switching.
- Raster tile boundary validation.
- Hyperspectral raster upload and inspection.
- Dynamic geographic boundary visualization.
- Estimated raster coverage in acres.
- Spectral profile and outlier visualization.
- Persistent historical inspection timeline.
- Shared geographic validation.
- Responsive light and dark themes.
- Backend availability monitoring.

## 5. Integration Testing

| Validation | Result |
|---|---|
| Backend unit tests | 19/19 passed |
| System acceptance tests | 10/10 passed |
| Raster validation tests | 5/5 passed |
| Satellite basemap regression | 5/5 passed |
| Dynamic GIS labels | 6/6 passed |
| Frontend lint | Passed |
| Production build | Passed |
| Python dependency check | No broken requirements |
| Historical persistence | Passed |
| Light and dark theme verification | Passed |

These test groups include overlapping functionality and are not independent statistical evaluations.

## 6. Machine Learning Integration Results

| Metric | Result |
|---|---|
| RGB API test requests | 40 |
| Successfully processed requests | 40 |
| Correct classifications | 33 |
| Incorrect classifications | 7 |
| API failures | 0 |
| API test subset accuracy | 82.5% |
| Reported RGB 3D-CNN held-out test accuracy | 88.10% |
| Reported macro F1-score | 0.7834 |

The 40-image API test subset validates inference integration and is not an independent external evaluation dataset.

## 7. Hyperspectral Raster Validation

A synthetic 204-band GeoTIFF was used to validate the raster inspection and visualization pipeline.

| Parameter | Result |
|---|---|
| Raster dimensions | 64 x 64 pixels |
| Spectral bands | 204 |
| Data type | Float32 |
| CRS | EPSG:4326 |
| Spatial resolution | 0.0001 degrees |
| Estimated bounding-box coverage | 115.04 acres |
| Metadata extraction | Passed |
| GIS boundary visualization | Passed |

The test raster contains synthetic values and does not represent actual crop observations.

## 8. Spectral Outlier Validation

Two synthetic rasters were inspected.

| Test Case | Expected Result | Observed Result |
|---|---|---|
| Normal synthetic raster | No spectral outliers | 0 outliers |
| Injected anomaly raster | Band 100 detected | Band 100 detected |

The exploratory detector uses deviations in sampled band means.

This validation demonstrates spectral visualization functionality, not scientific detection of crop disease or chemical stress.

## 9. Raster Tiling Validation

A georeferenced 100 x 100 pixel test raster was divided using a tile size of 32 pixels.

- 16 extracted tiles.
- Geographic tile boundaries preserved.
- CRS and tile dimensions verified.
- Tile boundaries visualized in the GIS dashboard.
- Stitching data preservation verified through backend unit tests.

## 10. Geographic Error Handling

| Test Case | Result |
|---|---|
| Valid EPSG:4326 raster | GIS visualization available |
| Unsupported CRS | Visualization blocked with explanation |
| Missing georeferencing | Visualization blocked with explanation |
| Invalid geographic bounds | Visualization blocked with explanation |
| Historical invalid raster | Visualization blocked consistently |

Invalid geographic metadata does not prevent otherwise valid raster inspection.

## 11. Known Limitations

- Genuine hyperspectral disease inference remains pending model integration.
- Early disease forecasting has not been scientifically validated.
- The RGB classifier does not establish hyperspectral disease prediction capability.
- Demonstration risk polygons and analytics are sample data.
- Spectral outliers are exploratory indicators.
- GIS visualization currently supports EPSG:4326 boundaries.
- Estimated acreage represents bounding-box coverage rather than disease-affected area.
- Independent GPS alignment accuracy has not been established.
- Historical records use inspection timestamps rather than satellite acquisition timestamps.
- Historical storage is browser-local and limited to 20 records.
- Raster uploads have a 50 MiB frontend limit.
- Multi-GB raster processing and GPU performance require further validation.
- Satellite imagery availability and production licensing require verification.
- Frontend bundle-size and Rasterio deprecation warnings remain non-blocking.
- Fresh-environment installation has not been independently verified.

## 12. Pending Deliverables

- Hyperspectral model integration and validation.
- Technical demonstration video.
- Product demonstration video.
- Final source control synchronization.
- Approved merge into the main branch.

## 13. Conclusion

The current TerraSpectra integrated prototype successfully combines RGB disease classification, raster metadata inspection, exploratory spectral analysis, GIS visualization and historical inspection tracking.

Local integration tests and backend unit tests passed without blocking errors.

The frontend, GIS and current backend integration are ready for prototype demonstration.

Full hyperspectral disease forecasting remains subject to model delivery, integration and scientific validation.

## Hyperspectral Model Integration - December 18, 2026

### Completed
- Integrated the trained standalone hyperspectral 3D-CNN checkpoint.
- Integrated standalone and hybrid hyperspectral API endpoints.
- Preserved CORS support for frontend ports 5173 and 5174.
- Implemented MATLAB cube upload, model selection and pixel coordinate inputs.
- Displayed predicted class, confidence, class ID and spectral dimensions.
- Implemented frontend validation and backend error handling.
- Recorded hyperspectral Python dependencies.

### Validation Results
- Backend initialization: Passed.
- Backend unit tests: 19/19 passed.
- Hyperspectral API smoke tests: 5/5 passed.
- Frontend regression checks: 5/5 passed.
- Frontend lint and production build: Passed.
- Dependency compatibility check: Passed.
- Synthetic cube dimensions: 32 x 32 x 204.
- Standalone inference result: Soil Vineyard Develop.
- Model confidence: 97.26 percent on synthetic input.
- Missing hybrid checkpoint correctly returns HTTP 503.

### Remaining Limitations
- Trained hybrid checkpoint is not yet available.
- Training and inference preprocessing consistency requires confirmation.
- Real Salinas dataset validation and held-out evaluation remain pending.
- Fresh dependency installation has not been independently verified.
- Standalone hyperspectral inference classifies crop and land-cover categories, not diseases.
- Synthetic input confidence does not represent model accuracy.
- Full hyperspectral disease forecasting remains unvalidated.

### Team Responsibilities
- Anshika: Frontend, GIS dashboard, system integration and testing.
- Alphia: Backend, hyperspectral models and hybrid architecture.
- Nainesh: RGB machine learning, data preparation and evaluation.
