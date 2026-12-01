
from pathlib import Path
import csv
import sys

import numpy as np
import tensorflow as tf

PROJECT_ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    PROJECT_ROOT / "models" / "terraspectra_rgb_3dcnn_best.keras"
)

DATASET_DIR = PROJECT_ROOT / "api_test_dataset_40"
GROUND_TRUTH_PATH = DATASET_DIR / "ground_truth.csv"

OUTPUT_PATH = (
    PROJECT_ROOT / "reports" / "api_test_dataset_40_predictions.csv"
)

IMAGE_SIZE = 64

CLASS_NAMES = [
    "Black rot",
    "Esca",
    "Healthy",
    "Leaf blight",
]


def preprocess_image(image_path):
    image_bytes = tf.io.read_file(str(image_path))
    image = tf.io.decode_jpeg(image_bytes, channels=3)

    image = tf.image.resize(
        image,
        [IMAGE_SIZE, IMAGE_SIZE]
    )

    image = tf.cast(image, tf.float32) / 255.0
    image = tf.transpose(image, perm=[2, 0, 1])
    image = tf.expand_dims(image, axis=-1)
    image = tf.expand_dims(image, axis=0)

    return image


def main():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(MODEL_PATH)

    if not GROUND_TRUTH_PATH.exists():
        raise FileNotFoundError(GROUND_TRUTH_PATH)

    print("Loading RGB 3D-CNN...")
    model = tf.keras.models.load_model(MODEL_PATH)

    with open(
        GROUND_TRUTH_PATH,
        newline="",
        encoding="utf-8"
    ) as file:
        samples = list(csv.DictReader(file))

    results = []

    for sample in samples:
        image_path = DATASET_DIR / sample["image_path"]

        if not image_path.is_file():
            raise FileNotFoundError(image_path)

        image = preprocess_image(image_path)

        probabilities = model.predict(
            image,
            verbose=0
        )[0]

        predicted_index = int(np.argmax(probabilities))
        predicted_class = CLASS_NAMES[predicted_index]
        confidence = float(probabilities[predicted_index])

        actual_class = sample["actual_class"]
        correct = predicted_class.lower() == actual_class.lower()

        results.append({
            "sample_id": sample["sample_id"],
            "filename": sample["filename"],
            "actual_class": actual_class,
            "predicted_class": predicted_class,
            "confidence": round(confidence, 6),
            "correct": correct,
        })

        print(
            f'{sample["filename"]}: '
            f'{predicted_class} '
            f'({confidence:.2%})'
        )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_PATH,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    correct_count = sum(row["correct"] for row in results)
    total = len(results)

    print("\n========== API DATASET EVALUATION ==========")
    print("Total images:", total)
    print("Correct predictions:", correct_count)
    print("Incorrect predictions:", total - correct_count)

    if total:
        print(
            "Sample accuracy:",
            f"{correct_count / total:.2%}"
        )

    print("\nClass-wise results:")

    for class_name in CLASS_NAMES:
        class_rows = [
            row for row in results
            if row["actual_class"].lower() == class_name.lower()
        ]

        class_correct = sum(row["correct"] for row in class_rows)

        print(
            f"{class_name}: "
            f"{class_correct}/{len(class_rows)} correct"
        )

    print("\nSaved:", OUTPUT_PATH)


if __name__ == "__main__":
    main()
