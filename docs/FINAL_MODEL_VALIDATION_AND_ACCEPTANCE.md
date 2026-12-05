# Final Model Validation and Project Acceptance

**Project:** TerraSpectra  
**ML Contributor:** Nainesh  
**Branch:** nainesh  
**Last Updated:** 4 December 2026

---

## 1. Purpose

This document consolidates the available model validation evidence, dataset integrity checks, experimental comparisons, reproducibility information and outstanding acceptance requirements.

It distinguishes completed ML experiments from pending backend and team integration activities.

## 2. Dataset Validation

The current experiments use the RGB GVLiD grapevine leaf image dataset.

| Property | Value |
|---|---|
| Total images | 3,477 |
| Image format | JPEG |
| Image dimensions | 1080 x 1080 |
| Image channels | RGB |
| Number of classes | 4 |

### 2.1 Class Distribution

| Class | Images |
|---|---:|
| Black rot | 808 |
| Esca | 888 |
| Healthy | 1,109 |
| Leaf blight | 672 |
| **Total** | **3,477** |

### 2.2 Split Integrity Checks

The final split files were checked for image availability and overlap.

| Validation check | Result |
|---|---|
| Test partition size | 336 images |
| Missing test images | 0 |
| Train-test hash overlap | 0 |
| Validation-test hash overlap | 0 |
| Test partition class distribution | Black rot: 11, Esca: 126, Healthy: 150, Leaf blight: 49 |

The split CSV files define the actual partitions. A stale `split` metadata column inside the test CSV must not be used to filter or redefine the partition.

## 3. Model Evaluation Comparison

Three architectures were evaluated on the same 336-image held-out test partition.

| Model | Accuracy | Macro F1 | Weighted F1 |
|---|---:|---:|---:|
| MobileNetV2 | 83.93% | 0.7610 | 0.8433 |
| RGB 3D-CNN | 88.10% | 0.7834 | 0.8706 |
| DeiT-Tiny | 81.25% | 0.6970 | 0.8146 |

The RGB 3D-CNN achieved the highest overall accuracy and macro F1 among these experiments.

These results represent performance on the current RGB dataset and should not be generalized to hyperspectral imagery or unseen vineyard conditions without further validation.

## 4. RGB 3D-CNN Class-wise Validation

| Class | Precision | Recall | F1-score | Support |
|---|---:|---:|---:|---:|
| Black rot | 0.69 | 0.82 | 0.75 | 11 |
| Esca | 0.81 | 0.94 | 0.87 | 126 |
| Healthy | 1.00 | 0.99 | 1.00 | 150 |
| Leaf blight | 0.71 | 0.41 | 0.52 | 49 |

### Observations

- Healthy images achieved the strongest classification performance.
- Esca classification achieved a recall of 0.94.
- Leaf blight recall is relatively weak at 0.41.
- Black rot has only 11 samples in the test partition, so its metrics have substantial sampling uncertainty.
- Class imbalance and limited test support should be considered when interpreting the results.

## 5. API Sample Inference Validation

A 40-image sample was prepared from the existing held-out test partition.

| Class | Correct | Total | Accuracy |
|---|---:|---:|---:|
| Black rot | 9 | 10 | 90% |
| Esca | 8 | 10 | 80% |
| Healthy | 9 | 10 | 90% |
| Leaf blight | 7 | 10 | 70% |
| **Overall** | **33** | **40** | **82.50%** |

Evidence:

- `src/prepare_api_test_dataset.py`
- `src/evaluate_api_test_dataset.py`
- `reports/api_test_dataset_40_predictions.csv`
- `api_test_dataset_40.zip`

The 40 images are a deterministic subset of the existing 336-image test partition. This is a sample inference check, not a separate independent evaluation.

The 82.50% sample result does not replace the official 88.10% test accuracy.

This test used local model inference. It does not confirm FastAPI endpoint functionality, API response validation or backend performance.

## 6. Inference and Reproducibility

### 6.1 Selected Experimental Model

- Architecture: RGB 3D-CNN
- Checkpoint: `models/terraspectra_rgb_3dcnn_best.keras`
- Inference script: `src/inference_3dcnn.py`
- Evaluation script: `src/evaluate_3dcnn.py`

### 6.2 Input Contract

The model uses RGB images resized to 64 x 64 pixels.

Preprocessing:

1. Load image in RGB format.
2. Resize to 64 x 64.
3. Convert to float32.
4. Normalize pixel values to the 0-1 range by dividing by 255.
5. Rearrange RGB dimensions into a depth dimension.
6. Add the singleton channel dimension.

Expected batched input shape:

`(batch_size, 3, 64, 64, 1)`

The three depth positions represent RGB channels, not hyperspectral wavelengths.

### 6.3 Prediction Contract

The inference output includes:

- `predicted_disease`
- `confidence`
- `probabilities`

The four output classes are Black rot, Esca, Healthy and Leaf blight.

Confidence scores are model probabilities and are not guarantees of diagnostic certainty.

## 7. Environment and Dependencies

The documented ML environment includes:

| Component | Version |
|---|---|
| Python | 3.13.3 |
| TensorFlow | 2.21.0 |
| NumPy | 2.3.3 |
| Pandas | 2.3.3 |
| Scikit-learn | 1.7.2 |
| Matplotlib | 3.10.6 |

The DeiT-Tiny experiment uses the separately documented PyTorch and Transformers dependencies.

Dependency files:

- `requirements-ml.txt`
- `requirements-ml-lock.txt`
- `requirements-vit.txt`

The experiments were conducted using CPU execution. A fresh environment installation should be verified before claiming clean-environment reproducibility.

## 8. Scope and Scientific Limitations

The current implementation is an RGB grapevine leaf image classification experiment.

The following capabilities have not been validated:

- Multi-band hyperspectral GeoTIFF or HDF5 ingestion.
- Actual spectral band and wavelength processing.
- Hyperspectral-specific PCA preprocessing.
- A trained CNN-ViT hybrid model.
- Geospatial disease prediction and raster stitching.
- Disease outbreak forecasting using temporal observations.

The current classifier does not generate coordinates, GeoJSON geometry, CRS information or geographic zone IDs.

These limitations must remain explicit in project demonstrations and technical documentation.

## 9. Final Acceptance Checklist

### ML deliverables

- [x] RGB dataset exploration and class documentation.
- [x] Dataset preprocessing and split preparation.
- [x] Split integrity checks.
- [x] MobileNetV2 baseline training and evaluation.
- [x] RGB 3D-CNN training and evaluation.
- [x] DeiT-Tiny comparison.
- [x] Model comparison and class-wise evaluation.
- [x] Inference script and checkpoint preparation.
- [x] API sample inference evaluation.
- [x] ML deliverables and handoff documentation.
- [x] ML-to-backend integration contract.

### Team-side verification

- [ ] Backend confirms successful model checkpoint loading.
- [ ] FastAPI endpoint is tested with sample images.
- [ ] API response schema is verified.
- [ ] Geospatial processing is validated with suitable georeferenced data.
- [ ] Dashboard integration is verified.
- [ ] End-to-end model, API and dashboard workflow is demonstrated.

## 10. Final Assessment

The RGB-based ML experiments, evaluation evidence, inference implementation and documentation are available on the working branch.

The RGB 3D-CNN is the strongest model among the three evaluated architectures on the current test partition.

Final project acceptance still depends on backend checkpoint verification, API integration, dashboard integration and confirmation of the agreed project scope.

The current implementation must not be represented as a completed hyperspectral disease detection or geospatial forecasting system.

---

**Document status:** ML validation evidence consolidated; team-side integration acceptance remains pending.
