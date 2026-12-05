
from pathlib import Path
import pandas as pd
import shutil
import zipfile

# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

TEST_CSV = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "splits_final"
    / "test.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "api_test_dataset_40"
IMAGE_DIR = OUTPUT_DIR / "images"
ZIP_PATH = PROJECT_ROOT / "api_test_dataset_40.zip"

SAMPLES_PER_CLASS = 10

CLASS_MAPPING = {
    "Black rot": "Black_rot",
    "esca": "Esca",
    "healthy": "Healthy",
    "leaf blight": "Leaf_blight"
}


# ==========================================
# 2. VALIDATE INPUT
# ==========================================

def validate_input():

    if not TEST_CSV.exists():
        raise FileNotFoundError(
            f"Test CSV not found: {TEST_CSV}"
        )

    df = pd.read_csv(TEST_CSV)

    required_columns = [
        "filename",
        "label",
        "image_path",
        "sha256"
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing CSV columns: {missing}"
        )

    if df["sha256"].duplicated().any():
        raise ValueError(
            "Duplicate image hashes found in test CSV."
        )

    return df


# ==========================================
# 3. PREPARE OUTPUT DIRECTORIES
# ==========================================

def prepare_directories():

    if OUTPUT_DIR.exists():
        raise FileExistsError(
            f"Output folder already exists: {OUTPUT_DIR}\n"
            "Rename or move it before running again."
        )

    if ZIP_PATH.exists():
        raise FileExistsError(
            f"ZIP already exists: {ZIP_PATH}\n"
            "Rename or move it before running again."
        )

    IMAGE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


# ==========================================
# 4. SELECT AND COPY IMAGES
# ==========================================

def create_samples(df):

    ground_truth = []
    sample_number = 1

    for label, folder_name in CLASS_MAPPING.items():

        class_df = df[
            df["label"].astype(str).str.strip().str.lower()
            == label.lower()
        ].sort_values("filename")

        if len(class_df) < SAMPLES_PER_CLASS:
            raise ValueError(
                f"Not enough test images for {label}. "
                f"Available: {len(class_df)}"
            )

        selected = class_df.head(SAMPLES_PER_CLASS)

        destination_folder = IMAGE_DIR / folder_name
        destination_folder.mkdir(parents=True)

        print(f"\nProcessing {label}...")

        for _, row in selected.iterrows():

            source = Path(row["image_path"])

            if not source.is_absolute():
                source = PROJECT_ROOT / source

            if not source.is_file():
                raise FileNotFoundError(
                    f"Image not found: {source}"
                )

            destination = destination_folder / source.name

            shutil.copy2(source, destination)

            ground_truth.append({
                "sample_id": f"TS_{sample_number:03d}",
                "filename": source.name,
                "image_path": (
                    f"images/{folder_name}/{source.name}"
                ),
                "actual_class": label,
                "model_prediction": "",
                "confidence": "",
                "sha256": row["sha256"]
            })

            sample_number += 1

        print(
            f"Copied {len(selected)} images for {label}"
        )

    return pd.DataFrame(ground_truth)


# ==========================================
# 5. CREATE GROUND TRUTH CSV
# ==========================================

def save_ground_truth(ground_truth):

    csv_path = OUTPUT_DIR / "ground_truth.csv"

    ground_truth.to_csv(
        csv_path,
        index=False
    )

    print("\nGround truth CSV created.")


# ==========================================
# 6. CREATE README
# ==========================================

def create_readme():

    content = """
TerraSpectra - RGB 3D-CNN API Integration Dataset

Total images: 40
Images per class: 10

Classes:
1. Black rot
2. Esca
3. Healthy
4. Leaf blight

Source:
data/processed/splits_final/test.csv

These images were selected from the held-out test partition.

Files:
- images/: Sample grapevine images
- ground_truth.csv: Expected class labels
- README.txt: Dataset information

The model_prediction and confidence columns are
left blank for API testing.

Model input preprocessing must follow the
TerraSpectra RGB 3D-CNN inference pipeline.

Note:
This is an RGB dataset, not hyperspectral data.
"""

    (OUTPUT_DIR / "README.txt").write_text(
        content,
        encoding="utf-8"
    )


# ==========================================
# 7. CREATE ZIP PACKAGE
# ==========================================

def create_zip():

    with zipfile.ZipFile(
        ZIP_PATH,
        "w",
        compression=zipfile.ZIP_DEFLATED
    ) as zip_file:

        for file in OUTPUT_DIR.rglob("*"):

            if file.is_file():

                archive_name = (
                    Path(OUTPUT_DIR.name)
                    / file.relative_to(OUTPUT_DIR)
                )

                zip_file.write(
                    file,
                    archive_name
                )

    print("\nZIP package created.")


# ==========================================
# 8. VERIFY PACKAGE
# ==========================================

def verify_package(ground_truth):

    print("\n========== FINAL VERIFICATION ==========")

    print("Total samples:", len(ground_truth))

    print("\nClass distribution:")
    print(
        ground_truth["actual_class"]
        .value_counts()
        .to_string()
    )

    copied_images = list(IMAGE_DIR.rglob("*"))

    copied_images = [
        file for file in copied_images
        if file.is_file()
    ]

    if len(copied_images) != 40:
        raise RuntimeError(
            f"Expected 40 images, found {len(copied_images)}"
        )

    if len(ground_truth) != 40:
        raise RuntimeError(
            "Ground truth row count is incorrect."
        )

    if not ZIP_PATH.exists():
        raise RuntimeError("ZIP creation failed.")

    print("\nImage verification: PASSED")
    print("Ground truth verification: PASSED")
    print("ZIP verification: PASSED")

    print("\nOutput folder:", OUTPUT_DIR)
    print("ZIP package:", ZIP_PATH)


# ==========================================
# 9. MAIN
# ==========================================

def main():

    print("TerraSpectra API Dataset Preparation")
    print("------------------------------------")

    df = validate_input()

    print("Test CSV loaded:", len(df), "rows")

    prepare_directories()

    ground_truth = create_samples(df)

    save_ground_truth(ground_truth)

    create_readme()

    create_zip()

    verify_package(ground_truth)


if __name__ == "__main__":
    main()
