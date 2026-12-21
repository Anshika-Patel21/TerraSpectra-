import csv
import requests
from pathlib import Path
from collections import Counter

API_URL = "http://127.0.0.1:8000/predict"
DATASET_DIR = Path("../api_test_dataset_40")
CSV_PATH = DATASET_DIR / "ground_truth.csv"
RESULT_PATH = DATASET_DIR / "api_test_results.csv"


def main():
    results = []

    with open(CSV_PATH, newline="", encoding="utf-8") as file:
        samples = list(csv.DictReader(file))

    for sample in samples:
        image_path = DATASET_DIR / sample["image_path"]

        try:
            with open(image_path, "rb") as image:
                response = requests.post(
                    API_URL,
                    files={
                        "file": (
                            image_path.name,
                            image,
                            "image/jpeg"
                        )
                    },
                    timeout=60
                )

            response.raise_for_status()
            prediction = response.json()

            actual = sample["actual_class"]
            predicted = prediction["predicted_disease"]
            confidence = prediction["confidence"]

            results.append({
                "sample_id": sample["sample_id"],
                "filename": sample["filename"],
                "actual_class": actual,
                "predicted_class": predicted,
                "confidence": confidence,
                "correct": actual.lower() == predicted.lower(),
                "http_status": response.status_code
            })

            print(
                f'{sample["filename"]}: '
                f'{predicted} | Confidence: {confidence}'
            )

        except Exception as error:
            print(f'FAILED: {sample["filename"]}: {error}')

            results.append({
                "sample_id": sample["sample_id"],
                "filename": sample["filename"],
                "actual_class": sample["actual_class"],
                "predicted_class": "ERROR",
                "confidence": "",
                "correct": False,
                "http_status": "FAILED"
            })

    fields = [
        "sample_id",
        "filename",
        "actual_class",
        "predicted_class",
        "confidence",
        "correct",
        "http_status"
    ]

    with open(RESULT_PATH, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    successful = [r for r in results if r["predicted_class"] != "ERROR"]
    correct = sum(r["correct"] for r in successful)

    print("\n========== API TEST SUMMARY ==========")
    print(f"Total images: {len(results)}")
    print(f"Successful requests: {len(successful)}")
    print(f"Failed requests: {len(results) - len(successful)}")

    if successful:
        print(f"Correct predictions: {correct}")
        print(f"Accuracy: {correct / len(successful) * 100:.2f}%")

    print(f"\nResults saved to: {RESULT_PATH}")


if __name__ == "__main__":
    main()
