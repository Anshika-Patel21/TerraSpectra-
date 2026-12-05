from pathlib import Path
from typing import Any, Protocol

import numpy as np


MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "terraspectra_rgb_3dcnn_best.keras"
)

IMAGE_SIZE = 64

CLASS_NAMES = [
    "Black rot",
    "Esca",
    "Healthy",
    "Leaf blight"
]


class ModelAdapter(Protocol):

    def load(self) -> None:
        ...

    def predict(self, image_path: str) -> dict[str, Any]:
        ...


class RGB3DCNNModelAdapter:
    """Adapter for TerraSpectra RGB 3D-CNN model."""

    def __init__(self, model_path: Path = MODEL_PATH):
        self.model_path = Path(model_path)
        self.model = None

    def load(self) -> None:
        import tensorflow as tf

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {self.model_path}"
            )

        self.model = tf.keras.models.load_model(
            self.model_path,
            compile=False
        )

        if self.model.input_shape[1:] != (3, 64, 64, 1):
            raise ValueError(
                f"Unexpected model input shape: {self.model.input_shape}"
            )

        if self.model.output_shape[-1] != len(CLASS_NAMES):
            raise ValueError("Unexpected model output dimensions")

    def predict(self, image_path: str) -> dict[str, Any]:
        import tensorflow as tf

        if self.model is None:
            self.load()

        image_path = Path(image_path)

        if not image_path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        image = tf.io.read_file(str(image_path))

        image = tf.io.decode_image(
            image,
            channels=3,
            expand_animations=False
        )

        image = tf.image.resize(
            image,
            [IMAGE_SIZE, IMAGE_SIZE]
        )

        image = tf.cast(image, tf.float32) / 255.0

        # Convert RGB: (64, 64, 3)
        # To 3D-CNN input: (3, 64, 64, 1)
        image = tf.transpose(
            image,
            perm=[2, 0, 1]
        )

        image = tf.expand_dims(
            image,
            axis=-1
        )

        image = tf.expand_dims(
            image,
            axis=0
        )

        probabilities = self.model.predict(
            image,
            verbose=0
        )[0]

        if len(probabilities) != len(CLASS_NAMES):
            raise ValueError(
                "Unexpected model output dimensions"
            )

        predicted_index = int(np.argmax(probabilities))

        return {
            "predicted_disease": CLASS_NAMES[predicted_index],
            "confidence": round(
                float(probabilities[predicted_index]), 4
            ),
            "probabilities": {
                name: round(float(score), 4)
                for name, score in zip(
                    CLASS_NAMES,
                    probabilities
                )
            },
            "prediction_type": "trained_model",
            "model_name": "RGB 3D-CNN",
            "status": "success"
        }