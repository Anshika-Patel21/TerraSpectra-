from pathlib import Path

import rasterio
from rasterio.errors import RasterioIOError
from rasterio.windows import Window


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
        with rasterio.open(input_path) as src:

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

                    tile_data = src.read(window=window)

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
                        "transform": tile_transform
                    })

                    with rasterio.open(
                        tile_path,
                        "w",
                        **profile
                    ) as dst:

                        dst.write(tile_data)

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

    datasets = []

    try:
        for tile_path in tile_paths:

            path = Path(tile_path)

            if not path.exists():
                raise FileNotFoundError(
                    f"Tile not found: {path}"
                )

            datasets.append(rasterio.open(path))

        mosaic, transform = merge(datasets)

        profile = datasets[0].profile.copy()

        profile.update({
            "height": mosaic.shape[1],
            "width": mosaic.shape[2],
            "transform": transform
        })

        output_path = Path(output_path)
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with rasterio.open(
            output_path,
            "w",
            **profile
        ) as dst:

            dst.write(mosaic)

        return str(output_path)

    finally:
        for dataset in datasets:
            dataset.close()