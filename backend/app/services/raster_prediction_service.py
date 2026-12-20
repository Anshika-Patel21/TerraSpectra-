from pathlib import Path

import numpy as np
import rasterio

from app.services.hyperspectral_hybrid_adapter import (
    HyperspectralHybridAdapter
)


def predict_raster(
    input_path: str,
    output_path: str,
    batch_size: int = 32
):
    """
    Run hybrid model inference on every pixel
    of a 204-band hyperspectral GeoTIFF.

    Saves a single-band classification GeoTIFF.
    """

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input raster not found: {input_path}"
        )

    if batch_size <= 0:
        raise ValueError("Batch size must be positive.")

    # 1. Read hyperspectral raster
    with rasterio.open(input_path) as src:

        if src.count != 204:
            raise ValueError(
                f"Expected 204 spectral bands, got {src.count}."
            )

        cube = np.moveaxis(
            src.read(),
            0,
            -1
        ).astype(np.float32)

        height = src.height
        width = src.width

        output_profile = src.profile.copy()

    if not np.isfinite(cube).all():
        raise ValueError("Raster contains invalid values.")

    # 2. Generate coordinates for every pixel
    coordinates = [
        (row, col)
        for row in range(height)
        for col in range(width)
    ]

    # 3. Load trained hybrid model
    adapter = HyperspectralHybridAdapter()

    # 4. Run batch inference
    results = adapter.predict_pixels(
        cube,
        coordinates,
        batch_size=batch_size
    )

    # 5. Create classification map
    prediction_map = np.zeros(
        (height, width),
        dtype=np.uint8
    )

    for result in results:

        row = result["row"]
        col = result["column"]

        prediction_map[row, col] = (
            result["dataset_class_id"]
        )

    # 6. Prepare output GeoTIFF
    output_profile.update(
        driver="GTiff",
        count=1,
        dtype="uint8",
        nodata=0,
        compress="deflate"
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # 7. Save prediction map
    with rasterio.open(
        output_path,
        "w",
        **output_profile
    ) as dst:

        dst.write(prediction_map, 1)

    return {
        "input_file": input_path.name,
        "output_file": output_path.name,
        "height": height,
        "width": width,
        "total_pixels": height * width,
        "predicted_pixels": len(results),
        "classes_detected": sorted(
            np.unique(prediction_map).tolist()
        ),
        "model": "Hybrid 3D-CNN + DeiT",
        "status": "success"
    }