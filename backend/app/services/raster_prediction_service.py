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
    Run hybrid model inference on valid pixels
    of a 204-band hyperspectral GeoTIFF.

    NoData pixels are excluded from inference
    and preserved as 0 in the output map.
    """

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input raster not found: {input_path}"
        )

    if batch_size <= 0:
        raise ValueError("Batch size must be positive.")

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

        valid_mask = src.dataset_mask() > 0

        if src.nodata is not None:
            valid_mask &= ~np.all(
                cube == src.nodata,
                axis=2
            )

    finite_mask = np.isfinite(cube).all(axis=2)
    valid_mask &= finite_mask

    valid_coordinates = [
        (int(row), int(col))
        for row, col in np.argwhere(valid_mask)
    ]

    prediction_map = np.zeros(
        (height, width),
        dtype=np.uint8
    )

    if valid_coordinates:

        adapter = HyperspectralHybridAdapter()

        results = adapter.predict_pixels(
            cube,
            valid_coordinates,
            batch_size=batch_size
        )

        for result in results:

            row = result["row"]
            col = result["column"]

            prediction_map[row, col] = (
                result["dataset_class_id"]
            )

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

    with rasterio.open(
        output_path,
        "w",
        **output_profile
    ) as dst:

        dst.write(prediction_map, 1)

    predicted_pixels = int(np.count_nonzero(prediction_map))

    return {
        "input_file": input_path.name,
        "output_file": output_path.name,
        "height": height,
        "width": width,
        "total_pixels": height * width,
        "valid_pixels": len(valid_coordinates),
        "predicted_pixels": predicted_pixels,
        "nodata_pixels": int(
            height * width - len(valid_coordinates)
        ),
        "classes_detected": sorted(
            int(x)
            for x in np.unique(prediction_map)
            if x != 0
        ),
        "model": "Hybrid 3D-CNN + DeiT",
        "status": "success"
    }