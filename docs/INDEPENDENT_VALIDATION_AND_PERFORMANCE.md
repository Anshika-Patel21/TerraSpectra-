# Independent spatial evaluation and dense raster engineering validation

Validation performed locally in the integration workspace on CPU. Evidence
JSON files are in [reports/independent_validation](../reports/independent_validation/).
No production model weights were replaced, and raw datasets are not committed.

## 1. Fully dense multi-GiB raster

A temporary uncompressed 1700 × 1700 × 204 float32 GeoTIFF had
2,436,573,458 on-disk bytes (2.269 GiB), with all 2,890,000 pixels valid and no
NoData. The actual windowed raster service processed it using 64-pixel tiles and
32-patch batches. A deliberately lightweight engineering adapter evaluated the
center of every extracted 9 × 9 patch. Independent expected checkerboard class
IDs matched every output pixel. CRS, transform, shape, NoData and fixture
metadata were checked.

| Measure | Observed |
| --- | --- |
| Generation | 4.161 s |
| Processing | 52.655 s |
| Verified service throughput | 54,885.63 pixels/s |
| Peak process RSS (Linux) | 401.12 MiB |

This proves fully dense large-file service I/O, normalization, patch batching
and output stitching, **not full trained-model dense multi-GiB throughput**.
The fixture is tagged as synthetic in its output. Files are deleted after
testing.

```bash
cd backend
python benchmark_dense_raster.py --size 1700 --report dense_engineering.json
# Explicit opt-in for actual dense trained-model compute; can take hours:
python benchmark_dense_raster.py --size 1700 --trained --device cuda --report dense_trained.json
```

## 2. Memory and API optimization

- Dense windows use contiguous reshape rather than boolean gather for scene
  moments; all-valid halos avoid masked gather and unneeded edge copies.
- Patch views and bounded vectorized batches replace per-center Python
  extraction. Empty tiles exit without allocating patches. No entire dense
  raster patch tensor is created.
- The API rejects a second simultaneous raster inference with HTTP 503 and
  Retry-After, before copying a second multi-GiB input into a job directory.
  Multipart parsing may already have spooled the input; service/process
  concurrency, upload quotas and network ingress limits are still required in
  production. FileResponse cleanup is retained.
- The API exposes copy and inference durations in the Server-Timing header.

The true trained hybrid API was benchmarked on a dense synthetic 32 × 32
× 204 raster via FastAPI TestClient: HTTP 200, 1,024 valid pixels every run,
cold 18.026 s; warm 10.730 s (95.43 pixels/s). This measures local application
latency, not network performance or agricultural accuracy. A real dense
multi-GiB inference run would take hours at this CPU rate; no such timing is
claimed. A separate 64 × 64 valid-tile patch extraction microbenchmark had
matching outputs and measured 74.77 ms old versus 66.56 ms vectorized median
over 12 trials (CPU, illustrative, not whole-model speedup). 51 backend tests
passed including trained-model raster parity and busy API/cleanup cases.

```bash
python benchmark_raster_api.py --size 32 --report api_performance.json
```

## 3. Spatial split on real Salinas

The uploaded `Salinas_corrected.mat` and `Salinas_gt.mat` matched the [dataset
archive](https://zenodo.org/records/15771735) checksums:
`485d8802f4a6b4ebc0767d48dd0da06b` and
`7b8da653a61bb0271b27b37fb926390f`. Actual cube: 512 × 217 × 204.
Ground truth: 512 × 217, 16 foreground crop/land-cover classes.

Fixed seed 42, 32-pixel spatial groups, 9 × 9 patch footprints (four pixels
excluded along each block edge). Groups are disjoint; no raw pixel belongs to
patches in different partitions. Of 54,129 labelled pixels, 23,540 were
excluded at block boundaries. Train: 18,930 centers / 47 blocks; validation:
5,835 / 16 blocks; test: 5,824 / 16 blocks. The validation set lacks class 16;
class support and confusion matrices are retained rather than hiding this fact.
The test contains all 16 classes.

Two **fresh** models were trained without existing Salinas checkpoints:

| Model | Test centers | Accuracy | Balanced accuracy | Macro F1 |
| --- | ---: | ---: | ---: | ---: |
| Logistic regression, 9 × 9 mean spectra | 5,824 | 87.36% | 90.83% | 88.25% |
| Hybrid 3D-CNN + DeiT, two-epoch CPU pilot | 512 random subset | 42.58% | 34.62% | 26.43% |

The baseline uses training-only StandardScaler. The hybrid pilot started from
random CNN and DeiT parameters, standardized with training-center moments,
trained on 512 sampled centers, selected its epoch on 512 validation centers,
and evaluated once on a 512-center test subset. It is deliberately compute
limited and does not replace the production checkpoint. Full retraining and
uncapped test evaluation are needed to establish the hybrid's spatial holdout
performance. The baseline and pilot are not directly comparable due to
different sample counts. Neither establishes independence across farms/scenes
or disease forecasting. Prior random-pixel checkpoint accuracy remains
a separate result.

```bash
python evaluate_spatial_salinas.py --cube Salinas_corrected.mat --labels Salinas_gt.mat --report spatial_baseline.json
python evaluate_spatial_hybrid.py --cube Salinas_corrected.mat --labels Salinas_gt.mat --epochs 2 --train-cap 512 --eval-cap 512 --report hybrid_pilot.json
# For full training and evaluation on suitable compute, set --train-cap 0 --eval-cap 0
# and predeclare a training schedule. Use --device cuda on a compatible GPU.
```

As a separate visualization-oriented test, the actual PCA API returned HTTP 200
for the real Salinas cube; 204 bands reduced to 30 components, with 99.9904%
explained variance and 1.827 s local elapsed time. This scene-wide PCA is
exploratory and is not used to fit the spatially separated models.

## 4. Disease-labelled hyperspectral data

Two appropriate datasets were identified, including a 204-band grapevine
reflectance dataset and a longitudinal downy-mildew dataset. Reproducible
ROI-mask sampling, group splits and train-only PCA/scaling have passed synthetic
ENVI regression tests. Real disease cubes were not downloadable in the workspace
and are not included. See [dataset selection and preparation](HYPERSPECTRAL_DISEASE_DATASET_PREPARATION.md).

## Remaining limitations

- Full dense multi-GiB inference with the actual trained checkpoint;
  multi-GiB HTTP upload/load tests; accelerator performance.
- Full fresh hybrid spatial retraining/evaluation and external scene/field validation.
- Real labelled disease reflectance preprocessing, disease training/validation,
  and prospective longitudinal prediction.
