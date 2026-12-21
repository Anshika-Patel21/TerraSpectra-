import unittest
import tempfile

import numpy as np
import rasterio

from pathlib import Path
from rasterio.transform import from_origin

from app.services.raster_tiling_service import (
    tile_raster,
    stitch_tiles
)


class TestRasterTilingService(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name)

        self.raster_path = self.base_path / "original.tif"
        self.tiles_dir = self.base_path / "tiles"
        self.stitched_path = self.base_path / "stitched.tif"

        self.original_data = np.arange(
            100, dtype=np.uint8
        ).reshape(1, 10, 10)

        with rasterio.open(
            self.raster_path,
            "w",
            driver="GTiff",
            width=10,
            height=10,
            count=1,
            dtype="uint8",
            crs="EPSG:4326",
            transform=from_origin(0, 10, 1, 1)
        ) as dst:
            dst.write(self.original_data)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_tile_count(self):
        tiles = tile_raster(
            str(self.raster_path),
            str(self.tiles_dir),
            tile_size=4
        )

        self.assertEqual(len(tiles), 9)

    def test_tile_dimensions(self):
        tiles = tile_raster(
            str(self.raster_path),
            str(self.tiles_dir),
            tile_size=4
        )

        with rasterio.open(tiles[0]) as src:
            self.assertEqual(src.width, 4)
            self.assertEqual(src.height, 4)

    def test_tile_crs(self):
        tiles = tile_raster(
            str(self.raster_path),
            str(self.tiles_dir),
            tile_size=4
        )

        with rasterio.open(tiles[0]) as src:
            self.assertEqual(src.crs.to_string(), "EPSG:4326")

    def test_tile_edge_dimensions(self):
        tiles = tile_raster(
            str(self.raster_path),
            str(self.tiles_dir),
            tile_size=4
        )

        edge_tile = tiles[-1]

        with rasterio.open(edge_tile) as src:
            self.assertEqual(src.width, 2)
            self.assertEqual(src.height, 2)

    def test_stitch_preserves_original_data(self):
        tiles = tile_raster(
            str(self.raster_path),
            str(self.tiles_dir),
            tile_size=4
        )

        stitch_tiles(
            tiles,
            str(self.stitched_path)
        )

        with rasterio.open(self.stitched_path) as src:
            stitched_data = src.read()

            np.testing.assert_array_equal(
                stitched_data,
                self.original_data
            )

            self.assertEqual(src.width, 10)
            self.assertEqual(src.height, 10)
            self.assertEqual(
                src.crs.to_string(),
                "EPSG:4326"
            )

    def test_subwindow_copy_and_dataset_mask(self):
        from unittest.mock import patch
        mask = np.full((10, 10), 255, dtype="uint8")
        mask[1:3, 2:4] = 0
        with rasterio.open(self.raster_path, "r+") as src:
            src.write_mask(mask)
        with patch("app.services.raster_tiling_service.MAX_COPY_SIDE", 2):
            paths = tile_raster(self.raster_path, self.tiles_dir, tile_size=4)
        with rasterio.open(paths[0]) as src:
            np.testing.assert_array_equal(src.read(), self.original_data[:, :4, :4])
            np.testing.assert_array_equal(src.dataset_mask(), mask[:4, :4])
        self.assertFalse(Path(paths[0] + ".msk").exists())

    def test_invalid_tile_size(self):
        with self.assertRaises(ValueError):
            tile_raster(
                str(self.raster_path),
                str(self.tiles_dir),
                tile_size=0
            )

    def test_missing_raster(self):
        with self.assertRaises(FileNotFoundError):
            tile_raster(
                str(self.base_path / "missing.tif"),
                str(self.tiles_dir)
            )

    def test_empty_tiles(self):
        with self.assertRaises(ValueError):
            stitch_tiles(
                [],
                str(self.stitched_path)
            )


if __name__ == "__main__":
    unittest.main()
