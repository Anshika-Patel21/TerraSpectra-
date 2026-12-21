# TerraSpectra – Backend Documentation

## Overview

TerraSpectra's FastAPI backend provides RGB grapevine disease classification, 204-band hyperspectral crop and land-cover classification, and geospatial raster services. Backend and hyperspectral development: Alphia. RGB model development: Nainesh. Frontend integration, validation and windowed backend raster engineering: Anshika Patel.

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
| POST /predict-raster | 204-band TIFF/GeoTIFF; tile_size 1–128 (default 64), batch_size 1–256 (default 32) | Georeferenced uint8 class-ID TIFF, NoData 0 |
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

The expanded suite passed 48/48 tests (including the opt-in real-checkpoint comparison) in the Linux CPU environment with Python 3.12, PyTorch 2.16.0+cpu and Rasterio 1.4.4. This covers regression, tiled patch equivalence, NoData/masks, input validation, upload chunking, HTTP responses/cleanup and trained-model parity; it is not a model accuracy evaluation. To include the trained-checkpoint test in PowerShell, set `$env:TERRASPECTRA_REAL_MODEL_TEST = "1"` before running the suite. On Linux, use `TERRASPECTRA_REAL_MODEL_TEST=1 python -m unittest discover -s tests -v`.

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

## Memory-efficient raster inference

- TIFF uploads for inspection, extraction and prediction are copied from FastAPI's spooled multipart file in 1 MiB chunks. The copy-stage limit is 8 GiB (HTTP 413); this is not a reverse-proxy ingress or disk quota. TIFF routes run in the worker threadpool. Temporary inference files are removed after a response completes or on processing failure.
- The prediction service uses two bounded passes: numerically stable scene-wide per-band mean and standard deviation across finite, GDAL-unmasked pixels, then normalization and classification of each tile. A four-pixel halo preserves the trained 9 × 9 patch context across internal tile borders. Reflection is applied only at the outer scene boundary. Minimum dimensions are 5 × 5.
- A center pixel is classified only if all 204 band values are valid and finite. Invalid neighbors are mean-filled (zero after normalization), a defined engineering policy whose agricultural accuracy is not independently validated. NoData receives class ID 0; classes 1–16 correspond to Salinas crop/land-cover categories. Entirely invalid scenes return a zero classification without loading the model.
- Bounded patch batches run on the selected PyTorch device with a reused, lazily loaded checkpoint; raster prediction jobs are serialized per process. Output tiles are written directly to an atomic output GeoTIFF, preserving CRS, affine transform and dimensions. Raw extraction copies subwindows of approximately 32 MiB or smaller (depending on band count), preserves dataset masks in tiled TIFF files, and raw stitching uses Rasterio's disk-backed merge with a 32 MB output-chunk target.
- The service's GDAL cache is capped at 64 MiB. Actual process memory also includes GDAL block decoding, model weights, activation buffers and upload parser resources; it is not a fixed whole-process memory guarantee. Concurrent workers, source storage blocks and batch size affect memory. Standalone raw merges retain Rasterio's normal overlap and NoData semantics.

Example (from backend, with a running API):

```powershell
curl.exe -X POST "http://127.0.0.1:8000/predict-raster?tile_size=64&batch_size=8" -F "file=@C:/path/to/cube.tif" -o crop_prediction.tif
```

For a reproducible large-file CPU benchmark (requires approximately 2.3 GiB temporary disk space; automatically removed when the script exits normally):

```powershell
python benchmark_raster_prediction.py --size 1700 --device cpu
```

Observed result: 1700 × 1700 × 204, uncompressed 2.269 GiB on disk, 64 valid and 2,889,936 NoData pixels; all valid pixels classified with the trained hybrid, same dimensions/CRS/affine. Default tile size 64, batch size 8, CPU, 19.84 seconds including model loading, peak process RSS 1123.64 MiB (Linux). The input file was synthetic and mostly NoData. The benchmark measures local service I/O and sparse-valid inference, not dense multi-GB throughput, network upload or disease accuracy. A CUDA-capable machine can rerun with `--device cuda`, or Apple Silicon with `PYTORCH_ENABLE_MPS_FALLBACK=1 python benchmark_raster_prediction.py --device mps`. No GPU was available for the recorded CPU test. The existing browser upload and pixel limits are unchanged.

## Accelerator settings and additional benchmark evidence

Hybrid inference accepts `TERRASPECTRA_DEVICE=auto|cpu|mps|cuda` before server startup. Auto prefers MPS, then CUDA, then CPU. Unavailable explicitly selected accelerators raise an error. On Apple Silicon, set `PYTORCH_ENABLE_MPS_FALLBACK=1` **before Python starts** for unsupported operations such as adaptive average pooling. This setting means CPU fallback may occur, not that all operations run on GPU. The benchmark CLI can explicitly select a device independently of the environment.

Alphia's original [benchmark report](../BENCHMARK_REPORT.md) records 100% CPU/MPS output agreement on 111,104 Salinas pixels, preservation of 100 NoData pixels and successful classification of 444,416 pixels in a dense synthetic 173 MB raster. These are reported branch-specific results, not newly verified GPU timings on the integrated revision. Fully dense multi-GB engineering verification has now been run; full dense multi-GB trained checkpoint inference and a final MPS/CUDA rerun are still needed.

The included `test_40_images.py` runner expects the extracted `api_test_dataset_40/ground_truth.csv` and images in the repository root. Start the backend, then run `python test_40_images.py` from the backend directory. Results are written to the local ignored dataset folder. No new independent RGB accuracy result is claimed by integrating the runner.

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
      raster_prediction_service.py
  models/
    hyperspectral_3dcnn.py
    hyperspectral_hybrid.py
    terraspectra_rgb_3dcnn_best.keras
    terraspectra_3dcnn_best.pth
    terraspectra_hybrid_3dcnn_deit_best.pth
  hybrid_salinas_metrics.json
  tests/
  train_hybrid_salinas.py
  benchmark_raster_prediction.py
  requirements.txt
  docs/
    BACKEND_DOCUMENTATION.md
```

For the full integration evidence and remaining limitations, see [Final integration report](../../docs/FINAL_INTEGRATION_REPORT.md).

## Additional performance and independent spatial evaluation

See [independent validation and performance](../../docs/INDEPENDENT_VALIDATION_AND_PERFORMANCE.md) for dense engineering benchmark, API throttling/Server-Timing, real Salinas blocked-split results, reproducible evaluation commands, and remaining gaps. See [disease dataset preparation](../../docs/HYPERSPECTRAL_DISEASE_DATASET_PREPARATION.md) for vetted datasets and train-only preprocessing.

## Backend training memory audit and real spectral raster roundtrip

The training dataset now performs bounded patch extraction with reflected edges instead of padding the full scene per sample. Real Salinas training batch size 64 completed three full hybrid optimizer steps with finite gradients and a measured CPU peak process RSS of 2,261.80 MiB. The complete real 512 × 217 × 204 cube was tiled into 32 tiles and stitched with all 22,665,216 spectral values preserved; it has no geographic CRS. All 54 backend tests passed. See [training memory and real raster validation](TRAINING_MEMORY_AND_REAL_RASTER_VALIDATION.md) for measurements and reproduction.
