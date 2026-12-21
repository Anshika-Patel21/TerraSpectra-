# TerraSpectra - Final Integration and Validation Report

## 1. Project Information

Project: TerraSpectra
Domain: Precision Agriculture and Advanced Computer Vision
Integration Branch: integration-midweek
Validation Period: 16–20 December 2026 (IST)

## 2. Integration Objective

Integrate the frontend dashboard, backend services, machine learning inference and geospatial processing into a functional agricultural intelligence prototype.

The long-term objective is hyperspectral crop disease forecasting using a hybrid 3D-CNN and Vision Transformer architecture.

## 3. Team Responsibilities

| Member | Responsibility |
|---|---|
| Anshika Patel | Frontend, GIS visualization and system integration |
| Alphia | Backend APIs, raster processing and hyperspectral models |
| Nainesh | RGB machine learning, data preparation and model evaluation |

## 4. Integrated Components

### Machine Learning
- Trained RGB 3D-CNN classification model.
- Four grapevine disease and health classes.
- Prediction confidence and class probabilities.
- Separate RGB Vision Transformer evaluation.
- Standalone hyperspectral 3D-CNN checkpoint for 16 Salinas crop and land-cover classes.
- Trained hybrid 3D-CNN + DeiT architecture, checkpoint and API adapter, validated with real Salinas pixels.

### Backend
- FastAPI health and inference endpoints.
- GeoTIFF metadata extraction.
- Sampled spectral band statistics.
- Raster tiling and stitching.
- Local development CORS configuration.
- MATLAB cube pixel-classification endpoints for standalone and hybrid models.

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
- Hyperspectral model selection, MATLAB upload, pixel-coordinate input and classification results.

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

- Hyperspectral inference is integrated for Salinas crop/land-cover categories; disease-labelled spectral data and validated disease inference are not available.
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
- Local sparse-valid multi-GB raster inference and reported MPS/173 MB synthetic stress-test results are documented below. Fully dense multi-GB service engineering stress testing is now verified separately; actual trained-model dense multi-GB throughput, multi-GB HTTP uploads and accelerator performance remain unverified.
- Satellite imagery availability and production licensing require verification.
- Frontend bundle-size and Rasterio deprecation warnings remain non-blocking.
- Fresh-environment installation has not been independently verified.

## 12. Pending Deliverables

- Technical demonstration video.
- Product demonstration video.
- Final source control synchronization.
- Final merge tracked in [pull request #13](https://github.com/Anshika-Patel21/TerraSpectra-/pull/13).

## 13. Conclusion

The TerraSpectra integrated prototype combines RGB disease classification, standalone and trained hybrid hyperspectral crop classification, raster metadata inspection, exploratory spectral analysis, GIS visualization and historical inspection tracking.

Local integration tests and backend unit tests passed without blocking errors.

The frontend, GIS and current backend integration are ready for prototype demonstration.

The hybrid 3D-CNN + DeiT model is operational and verified from checkpoint through API to dashboard. Full hyperspectral disease forecasting requires suitable disease-labelled spectral and temporal data.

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

### Handoff Status (superseded by the final hybrid validation below)
The initial revision lacked the trained checkpoint and required preprocessing, constructor and Transformers compatibility corrections. These were addressed in the subsequent integration.
- Fresh dependency installation has not been independently verified.
- Standalone hyperspectral inference classifies crop and land-cover categories, not diseases.
- Synthetic input confidence does not represent model accuracy.
- Full hyperspectral disease forecasting remains unvalidated.

## Final Hybrid Validation — December 19–20, 2026 (IST)

The trained hybrid checkpoint and evaluation metrics were merged into `integration-midweek` (commit `2285921`). Commit `631548d` added strict checkpoint restoration compatibility across Transformers 4/5. The training and inference adapters both standardize each spectral band using matching mean and standard deviation calculations; the constructor arguments match the model signature. No weights were retrained or omitted by the compatibility fix.

### Reported hybrid evaluation (Alphia)

| Metric | Result |
|---|---:|
| Training pixels | 37,890 |
| Validation pixels | 8,119 |
| Test pixels | 8,120 |
| Best validation accuracy | 99.21% |
| Test accuracy | 99.03% |
| Macro F1 | 0.99543 |
| Weighted F1 | 0.99024 |

Source: [`backend/hybrid_salinas_metrics.json`](../backend/hybrid_salinas_metrics.json). These are reported training/evaluation results, not a new independent replication. The same-scene random split can include overlapping patches, so the metrics cannot establish generalization to new fields or scenes.

### Local integration verification (Anshika)

Environment: Windows, Python 3.11, CPU PyTorch 2.16.0, Transformers 4.51.3, SciPy 1.15.3, NumPy 2.2.6, TensorFlow 2.21.0, Rasterio 1.4.4, Safetensors 0.5.3.

Real Salinas cube shape: 512 × 217 × 204; ground-truth shape: 512 × 217. Three labelled interior/representative pixels were selected for a smoke test against `Salinas_gt.mat` (not a held-out sample evaluation).

| Row | Column | Ground truth | Predicted | Confidence | Result |
|---:|---:|---|---|---:|---|
| 273 | 0 | Brocoli Green Weeds 1 | Brocoli Green Weeds 1 | 100% | Correct |
| 155 | 71 | Grapes Untrained | Grapes Untrained | 99.99% | Correct |
| 275 | 46 | Lettuce Romaine 4wk | Lettuce Romaine 4wk | 100% | Correct |

- Strict hybrid model load: passed.
- Hybrid REST API, row 155 and column 71: HTTP 200, class ID 8 and confidence 0.9999.
- React hybrid classification: displayed matching class, confidence, 204 bands, shape and coordinates.
- Regression: 19/19 backend unit tests, `pip check`, frontend ESLint and production build passed.
- RGB labelled sample `leaf blight001.jpg`: Leaf blight, 49.91% confidence; scores match earlier reported inference. A visually healthy-looking external image was classified as Esca with 60.73% confidence; its ground truth was not confirmed, highlighting the need for out-of-distribution validation.
- Synthetic GeoTIFF inspection: 64 × 64 × 204, EPSG:4326, spectral profile and zero mean-value outliers as observed.
- Remaining manual checks (standalone real-data prediction, invalid input, GIS and timeline) were confirmed passed by the integrator on December 20, 2026 (IST); the standalone class output and confidence were not separately logged in this report.

### Final Hybrid Acceptance Checklist

- [x] Receive the trained hybrid checkpoint, corrected source and evaluation metrics.
- [x] Verify strict checkpoint loading in the tested local environment.
- [x] Confirm matching training and hybrid inference normalization in source.
- [x] Test labelled real Salinas pixels with the trained hybrid adapter.
- [x] Verify successful hybrid API response and frontend results; rerun automated regression tests.
- [x] Update model status and evaluation evidence using observed results only.

Random pixel splits in the same scene can have spatial overlap and autocorrelation; they do not establish spatially independent generalization. A successful crop classification is not evidence of disease forecasting.

## Frontend and GIS Refinement — December 21, 2026 (IST)

Anshika’s personal-branch improvements extend the integrated prototype with:

- PCA dimensionality reduction UI connected to the PCA API contributed by Alphia. Results show original and reduced dimensions, per-component and cumulative explained variance, and the percentage reduction in bands. Added the missing scikit-learn dependency to backend requirements, consistent with the repository ML lock.
- 2D and tilted camera presets and an independent 3D terrain toggle using a Mapzen Terrarium elevation source; native MapLibre polygon layers preserve geographic geometry and picking over the elevation mesh. Flat mode continues to use Deck.gl. Elevation-source failures restore the flat map.
- Historical spectral profile comparison on a common scale, matching finite band indices and reporting exploratory differences; incompatible band counts or unavailable profiles are handled and spatial grid differences are flagged.
- Lazy-loaded GIS and analysis panels. The production entry JavaScript chunk decreased from approximately 2,023.54 kB to 242.62 kB before gzip. Map-dependent chunks remain large; total application download size was not reduced by this percentage.

### Additional verification

| Check | Result |
|---|---|
| Frontend automated unit tests | 13/13 passed |
| PCA service unit tests | 4/4 passed in the isolated service environment |
| Frontend lint and production build | Passed |
| Production browser smoke test | Passed with controlled street/satellite/DEM tiles and inspection fixtures |
| Camera preset toggling, terrain overlay/tooltip, basemap and raster switches | Passed in browser fixture test |
| DEM HTTP error fallback | Passed in browser fixture test |
| Actual PCA API route and frontend result | Passed in isolated FastAPI server, generated 16 × 16 × 204 cube reduced to 16 × 16 × 30 |
| Invalid PCA file and paired historical profiles | Passed in browser fixture test |

The PCA test used the actual route and service without loading unrelated model adapters. The isolated environment used its installed scientific packages, not a fresh installation of the complete pinned backend environment. At that stage, no real Salinas PCA run, live DEM provider coverage test or new prediction-accuracy evaluation was performed. Subsequent real Salinas PCA and spatial evaluation are documented below. The historical comparison is not evidence of dated disease progression. See the [frontend live acceptance checklist](../frontend/README.md#live-acceptance-checklist).

## Windowed Backend Raster Engineering — December 21, 2026 (IST)

Anshika extended the existing full-raster hybrid API, preserving Alphia's trained checkpoint and crop/land-cover classification contract. The original full-cube path was replaced with global valid-only streaming normalization, overlapping spatial context, bounded patch batches, directly stitched georeferenced output and NoData handling. TIFF upload copies are chunked, raw extraction and stitching are windowed, and failure cleanup and input validation are covered by regression tests.

| Verification | Observed result |
|---|---|
| Complete backend suite, real-checkpoint test enabled | 43/43 passed |
| Previous full-cube vs tiled trained-model API classification | All 77 synthetic fixture class IDs matched |
| Pipeline benchmark source | Synthetic 1700 × 1700 × 204 uncompressed BigTIFF |
| Input on disk | 2.269 GiB |
| Valid pixels classified | 64 / 64 |
| NoData pixels preserved | 2,889,936 |
| CRS, affine transform, dimensions | Preserved |
| CPU run, tile 64, batch 8 | 19.84 s including model load |
| Peak process resident memory (Linux) | 1123.64 MiB |
| Installed dependency compatibility | pip check passed |

The large fixture was mostly NoData and generated temporarily; it was not a dense satellite scene. This demonstrates bounded-window large-file service processing and real model execution, not production-scale dense inference, multi-GB HTTP upload, agricultural accuracy or forecasting. CUDA was unavailable. The benchmark script supports a future CUDA run with `--device cuda`. NoData neighbor mean filling is an explicit engineering choice; its scientific validity needs external evaluation. The browser's 50 MiB upload and 262,144-pixel classification limits remain in place; TIFF API upload copying has an 8 GiB cap. The code and reproduction instructions are in the backend documentation.

## Alphia benchmark and backend reconciliation — 22 December 2026 (IST)

Alphia's five additional commits were integrated with the existing bounded-window, NoData-safe pipeline. The hybrid adapter supports explicit `TERRASPECTRA_DEVICE=auto|cpu|mps|cuda`, optional valid scene-wide normalization statistics, and the service exposes the valid-pixel count. The stronger existing all-band validity mask, numerically stable streaming statistics, bounded windows, locked model loading, atomic output and cleanup were retained. The duplicate root-level CNN module was functionally equivalent to the existing backend model, and the checkpoint blob was identical; the canonical backend copies alone are retained.

Alphia's [GPU and raster stress-test report](../backend/BENCHMARK_REPORT.md) records the following on her original branch (not an independent rerun of the reconciled code):

| Check | Reported result |
|---|---|
| Apple M5 MPS with CPU fallback, Salinas 512 × 217 × 204 | 111,104 pixels, 331.71 s |
| CPU/MPS output agreement | 100%, not ground-truth accuracy |
| MPS memory after inference | Approximately 1132.73 MB, not peak memory |
| NoData fixture | 111,004 valid predictions; 100 NoData pixels preserved |
| Dense synthetic stress test, 1024 × 434 × 204 | Approximately 173 MB; all 444,416 pixels classified in 1337.32 s |

Independent integrated-revision validation: 48/48 backend tests passed on CPU (including trained-checkpoint API parity and device configuration tests), with dependency consistency verified via pip check. The added RGB 40-image API runner is included; Alphia's commit does not include a new results CSV, and this reconciliation does not claim a new 40-image evaluation.

MPS uses CPU fallback for unsupported operations; the supplied timings are not native GPU-only results. The remaining evaluation gaps are dense multi-GB trained-model inference and large HTTP upload; final accelerator rerun (MPS/CUDA); full independent hybrid and external-scene evaluation; and actual disease-labelled hyperspectral/temporal forecasting validation. The Salinas classifier still predicts crop/land-cover categories, and the GIS risk demonstration must not be represented as a validated disease forecast.

## Additional validation

The [independent validation report](INDEPENDENT_VALIDATION_AND_PERFORMANCE.md) records fully dense synthetic raster engineering verification, real trained-model small-raster API timings, real Salinas spatial-block baseline/pilot evaluation, and the revised 51-test backend suite. The [disease dataset preparation report](HYPERSPECTRAL_DISEASE_DATASET_PREPARATION.md) documents the verified source catalogs and synthetic preprocessing verification.

## Backend training memory and real spectral raster validation

Anshika optimized the hybrid training data loader to avoid full-scene padding per sample and validated a real Salinas batch of 64 with a fresh full hybrid model through three successful backward passes and optimizer updates. Peak process RSS was 2,261.80 MiB on CPU. A separate real Salinas raster roundtrip verified 32 tiles and exact preservation of all 22,665,216 spectral values (no geographic CRS). The backend suite passed 54/54 tests. See [backend training audit](../backend/docs/TRAINING_MEMORY_AND_REAL_RASTER_VALIDATION.md). This does not claim multi-GiB GPU inference, full training convergence, or real disease forecasting.
