import os
import numpy as np
import torch
import torch.nn.functional as F

from pathlib import Path
from threading import Lock
from scipy.io import loadmat

from models.hyperspectral_hybrid import Hybrid3DCNNDeiT


# The trained checkpoint uses Transformers 5 parameter names. Transformers 4
# has equivalent layers with different names. Rename only those exact modules.
_VIT_MODULE_NAMES = {
    "attention.q_proj": "attention.attention.query",
    "attention.k_proj": "attention.attention.key",
    "attention.v_proj": "attention.attention.value",
    "attention.o_proj": "attention.output.dense",
    "mlp.fc1": "intermediate.dense",
    "mlp.fc2": "output.dense",
}


def _compatible_state_dict(state_dict, target_keys):
    target_keys = set(target_keys)
    aliases = {
        **_VIT_MODULE_NAMES,
        **{old: new for new, old in _VIT_MODULE_NAMES.items()},
    }
    converted = {}
    for key, value in state_dict.items():
        destination = key
        if key not in target_keys and key.startswith("hf_layers."):
            prefix, index, relative = key.split(".", 2)
            module, parameter = relative.rsplit(".", 1)
            if module in aliases:
                candidate = f"{prefix}.{index}.{aliases[module]}.{parameter}"
                if candidate in target_keys:
                    destination = candidate
        if destination in converted:
            raise RuntimeError(f"Duplicate hybrid checkpoint key: {destination}")
        converted[destination] = value
    return converted


class HyperspectralHybridAdapter:

    def __init__(self, device=None):
        # Explicit selection supports reproducible device comparisons. An
        # unavailable requested accelerator must fail, not silently use CPU.
        requested_device = (device if device is not None else
                            os.getenv("TERRASPECTRA_DEVICE", "auto"))
        requested_device = str(requested_device).strip().lower()
        if requested_device == "auto":
            requested_device = (
                "mps" if torch.backends.mps.is_available()
                else "cuda" if torch.cuda.is_available()
                else "cpu"
            )
        if requested_device not in ("cpu", "mps", "cuda"):
            raise ValueError("Invalid TERRASPECTRA_DEVICE; use auto, cpu, mps or cuda.")
        if requested_device == "mps" and not torch.backends.mps.is_available():
            raise RuntimeError("MPS is not available")
        if requested_device == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA is not available")
        self.device = torch.device(requested_device)

        backend_dir = Path(__file__).resolve().parents[2]
        project_dir = Path(__file__).resolve().parents[3]

        self.cnn_checkpoint = (
            backend_dir / "models" / "terraspectra_3dcnn_best.pth"
        )

        self.deit_directory = (
            project_dir / "models" / "terraspectra_deit_tiny_best"
        )

        self.hybrid_checkpoint = (
            backend_dir / "models" / "terraspectra_hybrid_3dcnn_deit_best.pth"
        )

        self.model = None
        self._load_lock = Lock()

        self.patch_size = 9
        self.spectral_bands = 204

        self.class_names = {
            1: "Brocoli Green Weeds 1",
            2: "Brocoli Green Weeds 2",
            3: "Fallow",
            4: "Fallow Rough Plow",
            5: "Fallow Smooth",
            6: "Stubble",
            7: "Celery",
            8: "Grapes Untrained",
            9: "Soil Vineyard Develop",
            10: "Corn Senesced Green Weeds",
            11: "Lettuce Romaine 4wk",
            12: "Lettuce Romaine 5wk",
            13: "Lettuce Romaine 6wk",
            14: "Lettuce Romaine 7wk",
            15: "Vineyard Untrained",
            16: "Vineyard Vertical Trellis"
        }

        print("Hybrid adapter initialized.")
        print("Device:", self.device)

    def load_model(self):
        with self._load_lock:
            self._load_model()

    def _load_model(self):

        if self.model is not None:
            return

        if not self.hybrid_checkpoint.exists():
            raise FileNotFoundError(
                "Trained hybrid checkpoint is not available yet."
            )

        model = Hybrid3DCNNDeiT(
            num_classes=16,
            cnn_checkpoint_path=str(self.cnn_checkpoint),
            deit_dir=str(self.deit_directory),
            load_pretrained_deit=False,
        )

        checkpoint = torch.load(
            self.hybrid_checkpoint,
            map_location="cpu",
            weights_only=True
        )

        if "model_state_dict" in checkpoint:
            state_dict = checkpoint["model_state_dict"]
        elif "state_dict" in checkpoint:
            state_dict = checkpoint["state_dict"]
        else:
            state_dict = checkpoint

        state_dict = _compatible_state_dict(state_dict, model.state_dict().keys())
        # Fail on any missing, unexpected or shape-mismatched parameter.
        model.load_state_dict(state_dict, strict=True)

        model.to(self.device)
        model.eval()

        self.model = model

        print("Trained hybrid model loaded successfully.")

    def load_cube(self, mat_path):

        data = loadmat(mat_path)

        if "salinas_corrected" in data:
            cube = data["salinas_corrected"]
        else:
            candidates = [
                value for key, value in data.items()
                if not key.startswith("__")
                and isinstance(value, np.ndarray)
                and value.ndim == 3
            ]

            if len(candidates) != 1:
                raise ValueError(
                    "Could not identify a unique hyperspectral cube."
                )

            cube = candidates[0]

        cube = np.asarray(cube, dtype=np.float32)

        if cube.shape[-1] != self.spectral_bands:
            raise ValueError(
                f"Expected 204 bands, received {cube.shape}."
            )

        if not np.isfinite(cube).all():
            raise ValueError("Cube contains invalid values.")

        return cube

    def normalize_cube(self, cube):
        """
        Apply the same per-band standardization
        used during hybrid model training.
        """

        mean = cube.mean(axis=(0, 1), keepdims=True)

        std = cube.std(axis=(0, 1), keepdims=True)

        normalized = (
            (cube - mean) / np.maximum(std, 1e-6)
        )

        return normalized.astype(np.float32)

    def predict_pixel(self, cube, row, col):

        self.load_model()

        height, width, bands = cube.shape

        if not (0 <= row < height and 0 <= col < width):
            raise ValueError("Row or column is outside the cube.")

        if bands != self.spectral_bands:
            raise ValueError("Invalid spectral band count.")

        cube = self.normalize_cube(cube)

        cube_tensor = torch.from_numpy(
            np.ascontiguousarray(cube)
        ).permute(2, 0, 1)

        padding = self.patch_size // 2

        padded = F.pad(
            cube_tensor.unsqueeze(0),
            (padding, padding, padding, padding),
            mode="reflect"
        ).squeeze(0)

        patch = padded[
            :,
            row:row + self.patch_size,
            col:col + self.patch_size
        ]

        patch = patch.unsqueeze(0).unsqueeze(0)
        patch = patch.to(self.device)

        with torch.no_grad():

            outputs = self.model(patch)

            probabilities = torch.softmax(outputs, dim=1)

            confidence, prediction = probabilities.max(dim=1)

        class_index = int(prediction.item())
        dataset_class_id = class_index + 1

        return {
            "predicted_class_index": class_index,
            "dataset_class_id": dataset_class_id,
            "predicted_class_name": self.class_names[dataset_class_id],
            "confidence": round(float(confidence.item()), 4)
        }

    def predict_from_mat(self, mat_path, row, col):

        cube = self.load_cube(mat_path)

        result = self.predict_pixel(cube, row, col)

        result["input_shape"] = list(cube.shape)
        result["dataset"] = "Salinas"
        result["model"] = "Hybrid 3D-CNN + DeiT"

        return result
    def predict_pixels(self, cube, coordinates, batch_size=32, normalization_stats=None):

        self.load_model()

        cube = np.asarray(cube, dtype=np.float32)

        height, width, bands = cube.shape

        if bands != self.spectral_bands:
            raise ValueError(f"Expected 204 bands, received {bands}")

        if not np.isfinite(cube).all():
            raise ValueError("Cube contains invalid values.")

        if batch_size <= 0:
            raise ValueError("Batch size must be positive.")

        coordinates = [(int(r), int(c)) for r, c in coordinates]

        for row, col in coordinates:
            if not (0 <= row < height and 0 <= col < width):
                raise ValueError(f"Invalid coordinate: {(row, col)}")

        # Optional scene-wide normalization for callers supplying a cube
        # window. Full-raster inference uses the bounded normalized-patch API.
        if normalization_stats is None:
            normalized = self.normalize_cube(cube)
        else:
            try:
                mean, std = (np.asarray(v, dtype=np.float32) for v in normalization_stats)
            except (TypeError, ValueError) as exc:
                raise ValueError("Expected per-band mean and standard deviation.") from exc
            if (mean.shape not in ((bands,), (1, 1, bands))
                    or std.shape not in ((bands,), (1, 1, bands))
                    or not np.isfinite(mean).all() or not np.isfinite(std).all()
                    or (std < 0).any()):
                raise ValueError("Invalid global per-band normalization statistics.")
            normalized = ((cube - mean) / np.maximum(std, 1e-6)).astype(np.float32)
            if not np.isfinite(normalized).all():
                raise ValueError("Normalized cube contains invalid values.")

        cube_tensor = torch.from_numpy(
            np.ascontiguousarray(normalized)
        ).permute(2, 0, 1)

        padding = self.patch_size // 2

        padded = F.pad(
            cube_tensor.unsqueeze(0),
            (padding, padding, padding, padding),
            mode="reflect"
        ).squeeze(0)

        results = []

        # Process coordinates in batches
        with torch.inference_mode():

            for start in range(0, len(coordinates), batch_size):

                batch_coords = coordinates[start:start + batch_size]

                patches = torch.stack([
                    padded[:, r:r + self.patch_size,
                           c:c + self.patch_size]
                    for r, c in batch_coords
                ])

                patches = patches.unsqueeze(1).to(self.device)

                outputs = self.model(patches)

                probabilities = torch.softmax(outputs, dim=1)

                confidences, predictions = probabilities.max(dim=1)

                for i, (row, col) in enumerate(batch_coords):

                    class_index = int(predictions[i].item())
                    class_id = class_index + 1

                    results.append({
                        "row": row,
                        "column": col,
                        "predicted_class_index": class_index,
                        "dataset_class_id": class_id,
                        "predicted_class_name": self.class_names[class_id],
                        "confidence": round(
                            float(confidences[i].item()), 4
                        )
                    })

        return results

    def predict_patch_classes(self, patches):
        """Classify pre-standardized B x 204 x 9 x 9 patches without a new
        normalization pass. Return Salinas class IDs, not disease labels."""
        self.load_model()
        patches = np.asarray(patches, dtype=np.float32)
        if (patches.ndim != 4
                or patches.shape[1:] != (self.spectral_bands, self.patch_size, self.patch_size)
                or not len(patches)):
            raise ValueError("Invalid normalized patch batch shape.")
        if not np.isfinite(patches).all():
            raise ValueError("Normalized patch batch contains invalid values.")
        with torch.inference_mode():
            batch = torch.from_numpy(np.ascontiguousarray(patches)).unsqueeze(1)
            logits = self.model(batch.to(self.device))
            if not torch.isfinite(logits).all().item():
                raise RuntimeError("Hybrid model returned nonfinite logits.")
            return (logits.argmax(dim=1) + 1).cpu().numpy()
