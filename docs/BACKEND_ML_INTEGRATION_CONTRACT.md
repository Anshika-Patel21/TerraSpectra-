# ML-to-Backend Integration Contract

**Project:** TerraSpectra  
**Owner:** ML Team  
**Branch:** nainesh  
**Last Updated:** 3 December 2026

---

## 1. Purpose

This document defines the current machine learning model interface and the information required by the backend team for integration.

It describes the available dataset, preprocessing pipeline, model input, checkpoint, prediction output and limitations.

An important distinction is that the current implementation uses RGB grapevine images. It is not a validated hyperspectral raster classification pipeline.

## 2. Dataset Information

The current experiments use the GVLiD grapevine leaf image dataset.

| Property | Details |
|---|---|
| Image format | JPEG |
| Image type | RGB |
| Original image dimensions | 1080 x 1080 |
| Total images | 3,477 |
| Number of classes | 4 |
| Dataset type | RGB leaf images |

### 2.1 Disease Classes

| Class index | Class name |
|---:|---|
| 0 | Black rot |
| 1 | Esca |
| 2 | Healthy |
| 3 | Leaf blight |

### 2.2 Hyperspectral Data Availability

The current project experiments do not include a validated multi-band hyperspectral GeoTIFF or HDF5 dataset.

Consequently, the following are not currently available:

- Hyperspectral band count and wavelength metadata.
- Hyperspectral band ordering.
- Hyperspectral-specific normalization.
- Georeferenced hyperspectral training samples.
- A model trained and validated on multi-band hyperspectral imagery.

The RGB channels must not be interpreted as actual spectral bands.

## 3. Model Information

The primary experimental model selected for the current inference handoff is the RGB 3D-CNN.

| Property | Details |
|---|---|
| Architecture | 3D Convolutional Neural Network |
| Input image | RGB |
| Number of classes | 4 |
| Input tensor | (3, 64, 64, 1) |
| Checkpoint | `models/terraspectra_rgb_3dcnn_best.keras` |
| Inference script | `src/inference_3dcnn.py` |
| Evaluation script | `src/evaluate_3dcnn.py` |

The 3D-CNN achieved 88.10% accuracy and 0.7834 macro F1-score on the 336-image held-out test set.

## 4. Preprocessing Contract

The RGB 3D-CNN inference pipeline uses the following steps:

1. Load the input leaf image as an RGB image.
2. Resize the image to 64 x 64 pixels.
3. Convert pixel values to float32.
4. Normalize pixel values by dividing by 255.
5. Rearrange the image dimensions from (64, 64, 3) to (3, 64, 64).
6. Add a final singleton channel dimension.

### 4.1 Input Shape

Single-image tensor:

`(3, 64, 64, 1)`

Batched model input:

`(batch_size, 3, 64, 64, 1)`

The three depth positions represent the RGB channels after rearrangement. They do not represent wavelengths or hyperspectral bands.

The backend should use the existing inference preprocessing implementation rather than independently approximating it.

## 5. Prediction Output Contract

The current inference implementation provides:

| Field | Description |
|---|---|
| `predicted_disease` | Predicted disease class |
| `confidence` | Probability associated with the predicted class |
| `probabilities` | Class probabilities for all four classes |

The class probability mapping follows:

- Black rot
- Esca
- Healthy
- Leaf blight

The probabilities are model outputs and should not be interpreted as guaranteed diagnostic certainty.

## 6. Geographic Information and Raster Output

The current ML model performs image-level classification.

It does not independently generate:

- Geographic coordinates.
- GeoJSON geometry.
- Raster tile boundaries.
- Zone IDs.
- Coordinate reference systems (CRS).
- Geographic disease-area measurements.

If the backend processes georeferenced raster tiles in a future workflow, it must preserve the spatial metadata and associate each model prediction with the corresponding tile or geographic zone.

The backend may maintain zone identifiers and geographic metadata, but these values must come from the raster/geospatial processing pipeline rather than being fabricated by the classifier.

## 7. API Sample Inference Evaluation

A 40-image sample was prepared from the existing held-out test partition for integration-related inference checks.

| Class | Correct | Total | Accuracy |
|---|---:|---:|---:|
| Black rot | 9 | 10 | 90% |
| Esca | 8 | 10 | 80% |
| Healthy | 9 | 10 | 90% |
| Leaf blight | 7 | 10 | 70% |
| **Overall** | **33** | **40** | **82.50%** |

Evidence files:

- `src/prepare_api_test_dataset.py`
- `src/evaluate_api_test_dataset.py`
- `reports/api_test_dataset_40_predictions.csv`
- `api_test_dataset_40.zip`

**Evaluation limitation:** These 40 images are a subset of the existing 336-image test partition. They are not a separate independent test dataset. The 82.50% sample result does not replace the official 88.10% test accuracy.

This evaluation was performed locally using the model checkpoint. It does not establish that the FastAPI endpoint has been tested.

## 8. Backend Integration Responsibilities

The backend team can use the current model contract for RGB image inference.

The following backend activities remain separate from the ML model:

1. FastAPI endpoint implementation.
2. Input file and request validation.
3. Model loading and inference integration.
4. Prediction response serialization.
5. Error handling and endpoint testing.
6. Raster ingestion and geospatial metadata handling.
7. Tile-to-zone association and geographic output generation.
8. Performance and end-to-end integration testing.

Actual multi-band hyperspectral inference requires a compatible dataset, agreed band metadata, a validated preprocessing pipeline and a model trained for that input.

## 9. Reproducibility and Dependencies

Relevant files:

| File | Purpose |
|---|---|
| `src/train_3dcnn.py` | RGB 3D-CNN training |
| `src/evaluate_3dcnn.py` | Independent model evaluation |
| `src/inference_3dcnn.py` | Single-image inference |
| `requirements-ml.txt` | TensorFlow and ML dependencies |
| `docs/ML_DELIVERABLES.md` | Detailed ML documentation |
| `docs/FINAL_ML_HANDOFF.md` | Final ML handoff summary |

The backend should use the project's compatible ML environment and preserve the preprocessing contract.

## 10. Current Handoff Status

- [x] RGB dataset and four-class mapping documented.
- [x] RGB 3D-CNN input shape documented.
- [x] Preprocessing and normalization documented.
- [x] Model checkpoint and inference script identified.
- [x] Prediction output fields documented.
- [x] API sample inference results documented.
- [ ] Backend confirms successful checkpoint loading.
- [ ] FastAPI endpoint inference verified.
- [ ] Team confirms the RGB-only scope and hyperspectral limitations.
- [ ] End-to-end model, API and dashboard integration verified.

---

**Final clarification:** The current ML deliverable supports RGB grapevine leaf image classification. It must not be represented as a completed hyperspectral raster inference system.
