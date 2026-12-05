# TerraSpectra – Model Comparison and Experimental Learnings
 
**Branch:** `nainesh`

## 1. Introduction

This document summarizes the comparative evaluation of three deep learning architectures used for grapevine disease classification in TerraSpectra.

The evaluated architectures are:

1. MobileNetV2
2. RGB 3D-CNN
3. DeiT-Tiny Vision Transformer

The purpose of this comparison is to understand their performance on the same test dataset and identify areas requiring further improvement.

## 2. Dataset and Evaluation Setup

The experiments use an RGB grapevine leaf image dataset containing four classes:

- Black rot
- Esca
- Healthy
- Leaf blight

All three models were evaluated on the same test set containing 336 images.

Using the same test set provides a consistent basis for comparing the reported evaluation metrics.

The RGB 3D-CNN uses an input tensor of shape `(3, 64, 64, 1)`. The three depth positions correspond to RGB channels and are not hyperspectral bands.

## 3. Overall Model Performance

| Model | Accuracy | Macro F1 | Weighted F1 |
|---|---:|---:|---:|
| MobileNetV2 | 83.93% | 0.7610 | 0.8433 |
| RGB 3D-CNN | 88.10% | 0.7834 | 0.8706 |
| DeiT-Tiny | 81.25% | 0.6970 | 0.8146 |

### Observations

- RGB 3D-CNN achieved the highest accuracy among the three evaluated models.
- RGB 3D-CNN also achieved the highest macro F1 and weighted F1.
- MobileNetV2 provided a competitive baseline.
- DeiT-Tiny achieved lower test performance than the other two models in this experiment.

These results represent the performance of the trained checkpoints on the available test split. They do not establish that one architecture will perform best on every dataset or deployment environment.

## 4. Understanding the Evaluation Metrics

### Accuracy

Accuracy measures the proportion of correctly classified test images.

### Precision

Precision measures how many images predicted as a particular class actually belong to that class.

### Recall

Recall measures how many actual images of a particular class were correctly identified.

### F1-score

F1-score is the harmonic mean of precision and recall.

### Macro F1

Macro F1 calculates the F1-score independently for each class and averages the four class scores equally.

### Weighted F1

Weighted F1 averages the class F1-scores according to their support, meaning classes with more test samples contribute more to the final score.

Reporting both macro and weighted F1 is important because the dataset has an imbalanced class distribution.

## 5. Per-Class Findings

### RGB 3D-CNN

| Class | Precision | Recall | F1-score | Support |
|---|---:|---:|---:|---:|
| Black rot | 0.69 | 0.82 | 0.75 | 11 |
| Esca | 0.81 | 0.94 | 0.87 | 126 |
| Healthy | 1.00 | 0.99 | 1.00 | 150 |
| Leaf blight | 0.71 | 0.41 | 0.52 | 49 |

### Important observations

- Healthy images achieved very strong classification performance.
- Esca classification showed a strong recall of 0.94.
- Black rot results should be interpreted cautiously because the test support is only 11 images.
- Leaf blight recall was 0.41, indicating that several actual Leaf blight samples were missed.

The results indicate that overall accuracy alone does not fully represent class-wise model performance.

## 6. Experimental Learnings

The comparison produced several useful findings:

1. A higher overall accuracy does not necessarily mean that every disease class is classified equally well.
2. Macro F1 provides useful insight into performance across imbalanced classes.
3. The RGB 3D-CNN performed best among the evaluated checkpoints on this test set.
4. The DeiT-Tiny experiment demonstrates that using a Vision Transformer does not automatically guarantee better performance.
5. Per-class confusion matrices and classification reports are important for identifying misclassification patterns.

## 7. Limitations

The experiments have the following limitations:

- The dataset has an imbalanced class distribution.
- Some disease categories have limited test support.
- The evaluation uses RGB images rather than actual hyperspectral measurements.
- The RGB channel dimension in the 3D-CNN must not be interpreted as spectral depth.
- Performance on unseen vineyards, cameras, lighting conditions and field environments has not been established.
- Prediction probabilities are model confidence scores, not guaranteed diagnostic certainty.

## 8. Future Improvements

Potential future improvements include:

- Collecting more images for underrepresented disease categories.
- Improving Leaf blight recall through carefully validated training experiments.
- Evaluating generalisation on an independent external dataset.
- Testing additional augmentation and regularisation strategies.
- Exploring genuine hyperspectral data with documented wavelength and band information.
- Comparing models using consistent evaluation protocols and per-class metrics.

Any future model tuning should use training and validation data, while keeping the test set reserved for final evaluation.

## 9. Conclusion

The RGB 3D-CNN achieved the strongest overall test performance among MobileNetV2, RGB 3D-CNN and DeiT-Tiny in the current TerraSpectra experiment.

However, the lower Leaf blight recall and limited Black rot test support highlight the importance of further class-wise evaluation and external validation.

This comparison provides a documented record of the model experiments, their results and the improvements that can be explored in future project iterations.