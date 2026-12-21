# Hyperspectral disease dataset selection and preprocessing

## Primary candidate: grapevine symptoms, INRAE (2023)

[Dataset DOI 10.57745/WW7TY7](https://doi.org/10.57745/WW7TY7) |
[Scientific Data article](https://doi.org/10.1038/s41597-023-02642-w).
The repository identifies healthy leaves and leaves with biotic/abiotic symptoms
from seven grapevine varieties. The article describes 204 acquisitions of
512 × 512 pixels with 204 spectral channels, reflectance data in ENVI
`.dat`/`.hdr` pairs, accompanying reference measurements and description tables.
Each reflectance binary is approximately 214 MB. The repository indicates
Etalab Open License 2.0. Cite the original authors and review terms before redistribution.

This is substantially closer to the disease-classification goal than Salinas,
which labels crops and land cover. A matching number of bands is not proof
of wavelength or calibration compatibility. The existing trained Salinas
checkpoint cannot be used as a disease classifier. The controlled leaf
acquisitions alone do not establish field-scale or future disease prediction.

Download only a selected labelled subset initially instead of the full archive:
1. Obtain the original description CSV, variable definitions, and README.
2. Select independently sourced healthy and disease-labelled leaf acquisitions
   from several distinct plants (and preferably vineyards). Keep water/stress
   classes distinct; use the documented labels, not filename guesses.
3. Download the matching reflectance binary and header (not raw radiance).
   Extract wavelength values in nm from each associated header into a one-column
   CSV with no header. Preserve full source metadata and licensing.
4. Generate/audit binary ROI masks of actual leaf tissue using the source's
   annotations or documented segmentation. Do not label background or an
   unannotated region as diseased. Match pixel grid, transform and CRS.
5. Build the manifest below with verified group IDs and dates. Use plant or
   vineyard rather than leaf ID if multiple leaves or dates share a plant/site.
   Missing plant/site identity must be reported; do not manufacture independence.

## Temporal candidate: grapevine downy mildew

[Dataset DOI 10.57745/AV1ETI](https://doi.org/10.57745/AV1ETI) |
[actual archive index](https://bioinfo.insa-lyon.fr/sdata/mildew_hyperspectral_images/) |
[related research](https://doi.org/10.3390/ijms231710012).
The source records three mildew strains over 0–9 days after inoculation.
The data host lists five archives of approximately 1.0–1.6 GB each and a
wavelength CSV. The catalog lists Etalab Open License 2.0. This is more useful
for timing-aware research, but it does not by itself prove a three-week forecast.
Review data documentation and format first, convert audited reflectance cubes to
ENVI/TIFF preserving wavelengths, and assign the same group ID for all repeat
measurements of a leaf/plant. For forecasting, define a future outcome and
prediction horizon from documented observation times; keep all post-cutoff
measurements out of input features.

## Reproducible preparation

`backend/preprocess_disease_hsi.py` accepts an audited manifest; it does not
automatically guess dataset labels or group identities.

```csv
sample_id,cube,mask,wavelengths_nm,label,group_id,capture_date
sample001,data/leaf001.dat,data/leaf001_roi.tif,data/wavelengths.csv,healthy,verified_plant_A,2023-06-01
```

This line is a schema example, **not a real dataset record**. Provide at least
three independent groups and two labels, ideally enough groups for each label
in every split. Paths are relative to the manifest directory.

```bash
cd backend
python preprocess_disease_hsi.py --manifest path/to/manifest.csv --output prepared_disease --max-pixels 512 --components 15
```

The script checks the wavelength grid, numeric values and raster/mask alignment,
samples finite ROI spectra in bounded 64-pixel windows with a uniform
random-priority reservoir, partitions by group, and fits standardization and
PCA exclusively on training groups. The NPZ contains original sampled spectra,
PCA scores, labels, dates, groups, spectral wavelengths, split and reproducible
transformation parameters. JSON summarizes class support and group assignments.
Never report pixel-level accuracy from the preprocessing result.

## Validation status

The INRAE catalog and scientific paper were checked. A direct data API
request from this execution environment timed out; the original disease
reflectance cubes and audited masks/manifest were not available locally.
A synthetic ENVI + GeoTIFF ROI fixture (12 acquisitions, six independent groups,
two labels, 24 wavelengths, 240 sampled spectra) passed the preprocessing
regression test, including group isolation and train-only scaling/PCA. This
verifies the code, not real disease data or disease-model performance. Actual
labelled reflectance acquisition, preprocessing, training, independent
evaluation and temporal forecasting remain pending.
