import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import rasterio
from rasterio.transform import from_origin

from app.services import raster_prediction_service as service


class RecordingAdapter:
    patch_size = 9

    def __init__(self, record=True):
        self.calls = []
        self.loaded = 0
        self.record = record
        self.max_batch = 0

    def load_model(self):
        self.loaded += 1

    def predict_patch_classes(self, patches):
        self.max_batch = max(self.max_batch, len(patches))
        if self.record:
            self.calls.extend(patches.copy())
        # Vary class with the normalized central spectrum.
        return (patches[:, 0, 4, 4] > 0).astype(np.uint8) + 1


class TestRasterPrediction(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "source.tif"
        self.output = Path(self.temp.name) / "prediction.tif"
        self.transform = from_origin(79.95, 23.19, 0.0001, 0.0001)
        self.data = np.random.default_rng(42).normal(size=(204, 7, 11)).astype("float32")
        self.data[2] = 5  # constant band: finite normalized zero

    def write(self, data=None, nodata=None, mask=None):
        data = self.data if data is None else data
        with rasterio.open(self.source, "w", driver="GTiff",
                           width=data.shape[2], height=data.shape[1],
                           count=data.shape[0], dtype=data.dtype,
                           crs="EPSG:4326", transform=self.transform,
                           nodata=nodata) as dst:
            dst.write(data)
            if mask is not None:
                dst.write_mask(mask)

    def expected(self, valid):
        mean = self.data[:, valid].astype("float64").mean(axis=1)
        std = self.data[:, valid].astype("float64").std(axis=1)
        data = np.zeros_like(self.data)
        data[:, valid] = ((self.data[:, valid] - mean[:, None])
                          / np.maximum(std[:, None], 1e-6)).astype("float32")
        halo = np.pad(data, ((0, 0), (4, 4), (4, 4)), mode="reflect")
        result = np.zeros(valid.shape, dtype="uint8")
        result[valid] = (data[0, valid] > 0).astype("uint8") + 1
        return halo, result

    def assert_inference(self, valid, tile_size):
        adapter = RecordingAdapter()
        result = service.predict_raster(self.source, self.output,
                                        batch_size=4, tile_size=tile_size,
                                        adapter=adapter)
        halo, expected = self.expected(valid)
        index = 0
        for window in service._windows(7, 11, tile_size):
            row, col = int(window.row_off), int(window.col_off)
            for r, c in np.argwhere(valid[row:row+int(window.height),
                                          col:col+int(window.width)]):
                np.testing.assert_allclose(adapter.calls[index],
                                           halo[:, row+r:row+r+9, col+c:col+c+9],
                                           atol=2e-6, rtol=2e-6)
                index += 1
        self.assertEqual(index, int(valid.sum()))
        self.assertEqual(result["valid_pixels"], index)
        self.assertEqual(result["predicted_pixels"], index)
        self.assertEqual(result["nodata_pixels"], valid.size-index)
        self.assertEqual(adapter.loaded, 1)
        self.assertLessEqual(adapter.max_batch, 4)
        with rasterio.open(self.output) as src:
            self.assertEqual(src.crs.to_epsg(), 4326)
            self.assertEqual(src.transform, self.transform)
            self.assertEqual(src.nodata, 0)
            self.assertEqual(src.dtypes, ("uint8",))
            np.testing.assert_array_equal(src.read(1), expected)
            np.testing.assert_array_equal(src.read_masks(1) > 0, valid)
        return expected

    def test_tiled_context_matches_whole_scene(self):
        self.write()
        valid = np.ones((7, 11), dtype=bool)
        np.testing.assert_array_equal(self.assert_inference(valid, 3),
                                      self.assert_inference(valid, 7))

    def test_single_pixel_tiles_and_edge_reflection(self):
        self.write()
        self.assert_inference(np.ones((7, 11), dtype=bool), 1)

    def test_nodata_and_nonfinite_values(self):
        self.data[0, 0, 0] = -9999
        self.data[32, 2, 3] = np.nan
        self.data[100, 6, 10] = np.inf
        self.write(nodata=-9999)
        valid = np.ones((7, 11), dtype=bool)
        valid[0, 0] = valid[2, 3] = valid[6, 10] = False
        self.assert_inference(valid, 3)

    def test_explicit_gdal_mask(self):
        mask = np.full((7, 11), 255, dtype="uint8")
        mask[3:5, 2:4] = 0
        self.write(mask=mask)
        self.assert_inference(mask > 0, 4)

    def test_all_masked_does_not_load_model(self):
        self.write(np.zeros_like(self.data), nodata=0)
        adapter = RecordingAdapter()
        result = service.predict_raster(self.source, self.output, adapter=adapter)
        self.assertEqual(adapter.loaded, 0)
        self.assertEqual(result["predicted_pixels"], 0)
        self.assertEqual(result["nodata_pixels"], 77)
        self.assertEqual(result["classes_detected"], [])
        with rasterio.open(self.output) as src:
            self.assertFalse(src.read(1).any())

    def test_input_validation(self):
        with self.assertRaises(FileNotFoundError):
            service.predict_raster(self.source, self.output)
        self.write()
        for kw in ({"tile_size": 0}, {"tile_size": 129}, {"batch_size": 0},
                   {"batch_size": 257}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                service.predict_raster(self.source, self.output, **kw)
        with self.assertRaises(ValueError):
            service.predict_raster(self.source, self.source)
        self.write(self.data[:3])
        with self.assertRaisesRegex(ValueError, "204"):
            service.predict_raster(self.source, self.output)
        self.write(self.data[:, :4, :])
        with self.assertRaisesRegex(ValueError, "at least 5"):
            service.predict_raster(self.source, self.output)

    def test_failed_inference_preserves_existing_output(self):
        self.write()
        self.output.write_bytes(b"previous")
        adapter = RecordingAdapter()
        with patch.object(adapter, "predict_patch_classes", side_effect=RuntimeError("failed")):
            with self.assertRaises(RuntimeError):
                service.predict_raster(self.source, self.output, tile_size=3, adapter=adapter)
        self.assertEqual(self.output.read_bytes(), b"previous")
        self.assertEqual(set(Path(self.temp.name).iterdir()), {self.source, self.output})

    def test_invalid_model_class_is_rejected(self):
        self.write()
        adapter = RecordingAdapter()
        with patch.object(adapter, "predict_patch_classes",
                          side_effect=lambda p: np.full(len(p), 17)):
            with self.assertRaisesRegex(RuntimeError, "invalid class IDs"):
                service.predict_raster(self.source, self.output, adapter=adapter)
        self.assertFalse(self.output.exists())
