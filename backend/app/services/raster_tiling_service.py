from pathlib import Path
import math
import os
import tempfile

import numpy as np
from rasterio.enums import MaskFlags

import rasterio
from rasterio.errors import RasterioIOError
from rasterio.windows import Window


COPY_WINDOW_BYTES = 32 * 1024**2
MAX_COPY_SIDE = 256
GDAL_CACHE_BYTES = 64 * 1024**2


def tile_raster(
    input_path: str,
    output_dir: str,
    tile_size: int = 256
) -> list[str]:

    input_path = Path(input_path)
    output_dir = Path(output_dir)

    if not input_path.exists():
        raise FileNotFoundError("Input raster not found")

    if tile_size <= 0:
        raise ValueError("Tile size must be greater than zero")

    output_dir.mkdir(parents=True, exist_ok=True)

    tile_paths = []

    try:
        with rasterio.Env(GDAL_CACHEMAX=GDAL_CACHE_BYTES, GDAL_TIFF_INTERNAL_MASK=True), rasterio.open(input_path) as src:
            bytes_per_pixel = sum(np.dtype(dtype).itemsize for dtype in src.dtypes)
            copy_side = min(MAX_COPY_SIDE, max(1, math.isqrt(COPY_WINDOW_BYTES // bytes_per_pixel)))
            has_dataset_mask = any(MaskFlags.per_dataset in flags for flags in src.mask_flag_enums)

            for row in range(0, src.height, tile_size):
                for col in range(0, src.width, tile_size):

                    width = min(tile_size, src.width - col)
                    height = min(tile_size, src.height - row)

                    window = Window(
                        col,
                        row,
                        width,
                        height
                    )

                    tile_transform = src.window_transform(window)

                    tile_name = (
                        f"{input_path.stem}_"
                        f"row{row}_col{col}.tif"
                    )

                    tile_path = output_dir / tile_name

                    profile = src.profile.copy()

                    profile.update({
                        "width": width,
                        "height": height,
                        "transform": tile_transform,
                        "driver": "GTiff",
                        "BIGTIFF": "IF_SAFER"
                    })

                    with rasterio.open(
                        tile_path,
                        "w",
                        **profile
                    ) as dst:

                        # Large logical tiles are copied in smaller subwindows.
                        for y in range(0, height, copy_side):
                            for x in range(0, width, copy_side):
                                w, h = min(copy_side, width-x), min(copy_side, height-y)
                                source_window = Window(col+x, row+y, w, h)
                                dest_window = Window(x, y, w, h)
                                dst.write(src.read(window=source_window), window=dest_window)
                                if has_dataset_mask:
                                    dst.write_mask(src.dataset_mask(window=source_window),
                                                   window=dest_window)

                    tile_paths.append(str(tile_path))

    except RasterioIOError as exc:
        raise ValueError("Unable to read input raster") from exc

    return tile_paths


def stitch_tiles(
    tile_paths: list[str],
    output_path: str
) -> str:

    if not tile_paths:
        raise ValueError("No tiles provided")

    from rasterio.merge import merge

    paths = [Path(tile_path) for tile_path in tile_paths]
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(f"Tile not found: {path}")
    output_path = Path(output_path)
    if any(path.resolve() == output_path.resolve() for path in paths):
        raise ValueError("Output must not overwrite an input tile.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(suffix=".tif", dir=output_path.parent)
    os.close(fd)
    try:
        # Supplying dst_path makes Rasterio write chunks to disk rather than
        # returning a full-scene NumPy mosaic. File paths avoid holding open
        # all tile handles simultaneously.
        with rasterio.Env(GDAL_CACHEMAX=GDAL_CACHE_BYTES):
            merge(paths, dst_path=temporary, mem_limit=32,
                  dst_kwds={"driver": "GTiff", "BIGTIFF": "IF_SAFER"})
        os.replace(temporary, output_path)
        return str(output_path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
