# Backend training memory and real hyperspectral raster validation

Backend engineering and integration validation contribution: Anshika Patel.
This closes the CPU training-batch extraction audit at the configured batch
size and verifies actual hyperspectral raster values through the existing
geospatial tiling/stitching code. It does not change the delivered model
checkpoint or classification taxonomy.

## 1. Training patch extraction optimization

The earlier hybrid training dataset padded the full 204-band scene on every
individual sample. The new `SalinasPatchDataset` retains one source cube,
uses direct slices for interior pixels, reflects only the requested boundary
indices, and materializes one contiguous float32 9 × 9 × 204 patch per sample.
All three loaders in `train_hybrid_salinas.py` use this implementation.
Model normalization, seed, labels, split, training stages and hyperparameters
are unchanged by this optimization.

Exhaustive edge/interior parity on a small fixture, repeated reflection on
small dimensions, invalid inputs and batch shape tests passed. A real Salinas
64-patch comparison matched the previous full-padding implementation exactly.

| One measured batch of 64 patches (CPU) | Time |
| --- | ---: |
| Previous per-sample whole-scene padding | 1.52501 s |
| Bounded patch extraction and DataLoader batching | 0.02069 s |

This is approximately 74x faster in this specific extraction measurement,
not a whole-model training speedup or a multi-run benchmark.

## 2. Actual hybrid training-time memory audit

Using the supplied original Salinas cube (512 × 217 × 204) and its ground truth,
a fresh full 3D-CNN + DeiT model (5,378,512 parameters) performed three
forward, backward and AdamW optimizer steps with 64 labelled training centers
per batch. All gradients were finite, the classification weights updated
at every step, and normalization used training centers only from spatially
separated blocks. No weights were loaded from or written to the shipped
Salinas checkpoint.

| Metric | Observed result |
| --- | --- |
| Training batch tensor shape | 64 × 1 × 204 × 9 × 9 |
| Input tensor storage | 4,230,144 bytes |
| Completed optimizer updates | 3/3 |
| Training step time | 3.795, 2.562, 2.690 s |
| Peak process resident memory (Linux CPU) | 2,261.80 MiB |
| Full-scene float32 input | 90,660,864 bytes |

RSS is the process high-water mark for the invocation (including imports,
scene, old/new extraction comparison, model, optimizer, activations and other
runtime allocations); it is not GPU memory or isolated activation memory.
This is a bounded CPU training-batch audit, not a complete training run,
accuracy evaluation or GPU-scale memory audit.

```bash
cd backend
python benchmark_training_memory.py --cube Salinas_corrected.mat --labels Salinas_gt.mat --batch-size 64 --steps 3 --device cpu --report training-memory.json
# On a suitable Apple Silicon machine:
PYTORCH_ENABLE_MPS_FALLBACK=1 python benchmark_training_memory.py --cube Salinas_corrected.mat --labels Salinas_gt.mat --device mps --report training-memory-mps.json
```

## 3. Real hyperspectral raster roundtrip

The original Salinas MAT payload was converted losslessly to float32 TIFF
after checking every value against the original numeric array. A local
pixel-grid transform was used and CRS deliberately left unset because these
MAT files do not supply geographic registration. The existing Rasterio
inspection, windowed tiling and disk-backed stitching services processed the
entire cube. No GPS coordinates were fabricated.

| Metric | Observed result |
| --- | --- |
| Original cube | 512 × 217 × 204 |
| TIFF file | 106,958,407 bytes |
| 64-pixel tiles | 32 |
| Verified spatial pixels | 111,104 |
| Verified spectral values | 22,665,216 |
| Pixel/spectral values after stitching | Exact match |
| Spectral profile | All 204 bands |
| Conversion / tiling / stitching | 0.436 / 0.721 / 0.765 s |

The test uses real airborne hyperspectral data, not a georeferenced
multi-GiB satellite acquisition. Separate prior tests cover synthetic dense
multi-GiB service processing and sparse-valid trained-model inference.

```bash
python benchmark_real_salinas_raster.py --cube Salinas_corrected.mat --tile-size 64 --report raster-roundtrip.json
```

## 4. Regression and remaining scope

All 54 backend regression tests passed in the integrated Linux CPU environment,
including real trained-checkpoint raster API parity and new training patch tests.
Evidence: [training memory batch 64](../../reports/independent_validation/training_memory_batch64.json)
and [real Salinas raster roundtrip](../../reports/independent_validation/real_salinas_raster_roundtrip.json).

Remaining project-specific gaps are true dense multi-GiB trained-model GPU
inference, actual geographically registered satellite data, full hybrid
spatial/external evaluation, and disease-labelled longitudinal data/model
training capable of supplying validated disease-risk and historical outputs.
The CPU batch audit is not evidence of three-week disease forecasting.
