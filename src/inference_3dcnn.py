
"""
TerraSpectra - RGB 3D-CNN Image Inference

Usage:
    python src/inference_3dcnn.py "path/to/leaf_image.jpg"
"""

import sys
from pathlib import Path

import numpy as np
import tensorflow as tf


PROJECT_ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    PROJECT_ROOT
    / "models"
    / "terraspectra_rgb_3dcnn_best.keras"
)

IMAGE_SIZE = 64

CLASS_NAMES = [
    "Black rot",
    "Esca",
    "Healthy",
    "Leaf blight",
]

SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".bmp", ".gif"}


def load_model():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Model checkpoint not found: {MODEL_PATH}"
        )

    print(f"Loading model: {MODEL_PATH}")

    model = tf.keras.models.load_model(MODEL_PATH)

    expected_shape = (None, 3, 64, 64, 1)

    if tuple(model.input_shape) != expected_shape:
        raise ValueError(
            f"Unexpected model input shape: {model.input_shape}. "
            f"Expected: {expected_shape}"
        )

    print("Model loaded successfully.")
    return model


def preprocess_image(image_path):
    image_path = Path(image_path)

    if not image_path.is_file():
        raise FileNotFoundError(
            f"Image file does not exist: {image_path}"
        )

    if image_path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported image format: {image_path.suffix}. "
            f"Supported formats: {', '.join(sorted(SUPPORTED_FORMATS))}"
        )

    try:
        image_bytes = tf.io.read_file(str(image_path))

        # Decode common image formats into three RGB channels.
        image = tf.io.decode_image(
            image_bytes,
            channels=3,
            expand_animations=False,
        )

        image.set_shape([None, None, 3])

        original_shape = tf.shape(image).numpy()

        if original_shape[0] <= 0 or original_shape[1] <= 0:
            raise ValueError("Image has invalid dimensions.")

        image = tf.image.resize(
            image,
            [IMAGE_SIZE, IMAGE_SIZE],
        )

        image = tf.cast(image, tf.float32) / 255.0

        # (64, 64, 3) -> (3, 64, 64)
        image = tf.transpose(image, perm=[2, 0, 1])

        # (3, 64, 64) -> (3, 64, 64, 1)
        image = tf.expand_dims(image, axis=-1)

        # Add batch dimension.
        # (3, 64, 64, 1) -> (1, 3, 64, 64, 1)
        image = tf.expand_dims(image, axis=0)

        return image

    except (tf.errors.InvalidArgumentError, tf.errors.NotFoundError) as error:
        raise ValueError(
            "The image could not be decoded. Check that it is a valid "
            "and readable image file."
        ) from error


def predict_image(model, image_path):
    image = preprocess_image(image_path)

    probabilities = model.predict(image, verbose=0)[0]

    if probabilities.shape != (len(CLASS_NAMES),):
        raise ValueError(
            f"Unexpected prediction output shape: {probabilities.shape}"
        )

    if not np.all(np.isfinite(probabilities)):
        raise ValueError("Model returned invalid probability values.")

    predicted_index = int(np.argmax(probabilities))
    predicted_class = CLASS_NAMES[predicted_index]
    confidence = float(probabilities[predicted_index]) * 100

    print("\n" + "=" * 52)
    print("TERRASPECTRA RGB GRAPEVINE DISEASE PREDICTION")
    print("=" * 52)

    print(f"Image: {Path(image_path).name}")
    print(f"Predicted class: {predicted_class}")
    print(f"Model confidence score: {confidence:.2f}%")

    print("\nClass-wise model scores:")

    for index, class_name in enumerate(CLASS_NAMES):
        score = float(probabilities[index]) * 100
        print(f"{class_name:<15}: {score:.2f}%")

    print("\nNote: Model scores are not clinical certainty.")
    print("=" * 52)

    return {
        "predicted_class": predicted_class,
        "confidence": confidence,
        "probabilities": probabilities.tolist(),
    }


def main():
    if len(sys.argv) != 2:
        print(
            'Usage: python src/inference_3dcnn.py "path/to/leaf_image.jpg"'
        )
        return 2

    try:
        image_path = Path(sys.argv[1]).expanduser().resolve()

        model = load_model()
        predict_image(model, image_path)

        return 0

    except (FileNotFoundError, ValueError, OSError) as error:
        print(f"\nINPUT OR MODEL ERROR: {error}")
        return 1

    except Exception as error:
        print(f"\nINFERENCE FAILED: {type(error).__name__}: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
