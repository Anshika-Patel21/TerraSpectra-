from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

from app.services.hyperspectral_hybrid_adapter import (
    HyperspectralHybridAdapter
)


def predict_raster(
    input_path: str,
    output_path: str,
    batch_size: int = 32,
    tile_size: int = 256
):
    """
    Memory-efficient tile-wise inference for 204-band GeoTIFFs.

    Features:
    - Tile-wise raster processing
    - Global per-band normalization
    - NoData-aware statistics
    - Invalid pixel exclusion
    - 9x9 patch context using halo
    - NoData pixels preserved as 0
    """

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input raster not found: {input_path}"
        )

    if batch_size <= 0 or tile_size <= 0:
        raise ValueError(
            "Batch size and tile size must be positive."
        )

    adapter = HyperspectralHybridAdapter()
    adapter.load_model()

    halo = adapter.patch_size // 2

    with rasterio.open(input_path) as src:

        if src.count != adapter.spectral_bands:
            raise ValueError(
                f"Expected {adapter.spectral_bands} bands, "
                f"got {src.count}."
            )

        height = src.height
        width = src.width
        total_pixels = height * width

        # -----------------------------------------
        # PASS 1: Calculate NoData-aware statistics
        # -----------------------------------------

        band_sum = np.zeros(
            src.count,
            dtype=np.float64
        )

        band_sum_sq = np.zeros(
            src.count,
            dtype=np.float64
        )

        pixel_count = 0

        for _, window in src.block_windows(1):

            block = src.read(
                window=window
            ).astype(np.float64)

            # Dataset-level validity mask
            valid_mask = (
                src.dataset_mask(window=window) > 0
            )

            # Exclude explicit NoData pixels
            if src.nodata is not None:
                valid_mask &= ~np.all(
                    block == src.nodata,
                    axis=0
                )

            # Exclude NaN and infinite pixels
            valid_mask &= np.isfinite(
                block
            ).all(axis=0)

            if not np.any(valid_mask):
                continue

            # Shape: (valid_pixels, bands)
            pixels = block[:, valid_mask].T

            band_sum += pixels.sum(axis=0)

            band_sum_sq += np.square(
                pixels
            ).sum(axis=0)

            pixel_count += pixels.shape[0]

        if pixel_count == 0:
            raise ValueError(
                "Raster contains no valid pixels."
            )

        # Global per-band mean and standard deviation
        mean = band_sum / pixel_count

        variance = (
            band_sum_sq / pixel_count
        ) - np.square(mean)

        std = np.sqrt(
            np.maximum(variance, 0.0)
        )

        mean = mean.reshape(
            1, 1, -1
        ).astype(np.float32)

        std = std.reshape(
            1, 1, -1
        ).astype(np.float32)

        normalization_stats = (
            mean,
            std
        )

        # -----------------------------------------
        # PREPARE OUTPUT RASTER
        # -----------------------------------------

        output_profile = src.profile.copy()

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

        valid_pixels = 0
        predicted_pixels = 0
        classes_detected = set()

        # -----------------------------------------
        # PASS 2: Tile-wise inference
        # -----------------------------------------

        with rasterio.open(
            output_path,
            "w",
            **output_profile
        ) as dst:

            for row in range(
                0, height, tile_size
            ):

                for col in range(
                    0, width, tile_size
                ):

                    core_height = min(
                        tile_size,
                        height - row
                    )

                    core_width = min(
                        tile_size,
                        width - col
                    )

                    # Read expanded window with halo
                    read_row = max(
                        0,
                        row - halo
                    )

                    read_col = max(
                        0,
                        col - halo
                    )

                    read_bottom = min(
                        height,
                        row + core_height + halo
                    )

                    read_right = min(
                        width,
                        col + core_width + halo
                    )

                    read_window = Window(
                        read_col,
                        read_row,
                        read_right - read_col,
                        read_bottom - read_row
                    )

                    # Read tile data
                    cube = np.moveaxis(
                        src.read(
                            window=read_window
                        ),
                        0,
                        -1
                    ).astype(np.float32)

                    # Identify valid pixels
                    read_mask = (
                        src.dataset_mask(
                            window=read_window
                        ) > 0
                    )

                    if src.nodata is not None:
                        read_mask &= ~np.all(
                            cube == src.nodata,
                            axis=2
                        )

                    finite_mask = np.isfinite(
                        cube
                    ).all(axis=2)

                    read_mask &= finite_mask

                    # Replace invalid pixel spectra with
                    # global per-band means.
                    # This prevents NaN/Inf/NoData values
                    # from entering model patches.
                    cube[~read_mask] = mean.reshape(-1)

                    # Core tile coordinates inside read window
                    local_row = row - read_row
                    local_col = col - read_col

                    core_mask = read_mask[
                        local_row:
                        local_row + core_height,
                        local_col:
                        local_col + core_width
                    ]

                    coordinates = [
                        (
                            int(r + local_row),
                            int(c + local_col)
                        )
                        for r, c in np.argwhere(
                            core_mask
                        )
                    ]

                    tile_prediction = np.zeros(
                        (core_height, core_width),
                        dtype=np.uint8
                    )

                    if coordinates:

                        results = adapter.predict_pixels(
                            cube,
                            coordinates,
                            batch_size=batch_size,
                            normalization_stats=normalization_stats
                        )

                        for result in results:

                            output_row = (
                                result["row"] - local_row
                            )

                            output_col = (
                                result["column"] - local_col
                            )

                            class_id = (
                                result["dataset_class_id"]
                            )

                            tile_prediction[
                                output_row,
                                output_col
                            ] = class_id

                            classes_detected.add(
                                class_id
                            )

                        predicted_pixels += len(
                            results
                        )

                    valid_pixels += len(
                        coordinates
                    )

                    # Write only the core tile
                    core_window = Window(
                        col,
                        row,
                        core_width,
                        core_height
                    )

                    dst.write(
                        tile_prediction,
                        1,
                        window=core_window
                    )

    return {
        "input_file": input_path.name,
        "output_file": output_path.name,
        "height": height,
        "width": width,
        "total_pixels": total_pixels,
        "valid_pixels": valid_pixels,
        "predicted_pixels": predicted_pixels,
        "nodata_pixels": (
            total_pixels - valid_pixels
        ),
        "classes_detected": sorted(
            int(x)
            for x in classes_detected
        ),
        "tile_size": tile_size,
        "model": "Hybrid 3D-CNN + DeiT",
        "status": "success"
    }