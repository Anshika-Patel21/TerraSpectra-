import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from app import main
from test_raster_prediction_service import RecordingAdapter


def fixture(bands=204, nodata=None):
    data = np.random.default_rng(12).normal(size=(bands, 7, 11)).astype("float32")
    if nodata is not None:
        data[:, 0, 0] = nodata
    with MemoryFile() as mem:
        with mem.open(driver="GTiff", width=11, height=7, count=bands,
                      dtype="float32", crs="EPSG:4326",
                      transform=from_origin(79.95, 23.19, .0001, .0001),
                      nodata=nodata) as dst:
            dst.write(data)
        return mem.read(), data


class TestRasterPredictionAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app, raise_server_exceptions=False)
        self.addCleanup(self.client.close)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.job_dir = Path(self.directory.name) / "job"
        self.job_dir.mkdir()
        self.addCleanup(lambda: self.job_dir.rmdir() if self.job_dir.exists() else None)

    def request_with_job(self, content, filename="input.tif", query=""):
        with patch.object(main.tempfile, "mkdtemp", return_value=str(self.job_dir)):
            response = self.client.post("/predict-raster" + query,
                                        files={"file": (filename, content, "image/tiff")})
        self.assertFalse(self.job_dir.exists(), "Temporary inference directory leaked")
        return response

    def test_success_response_and_cleanup(self):
        content, _ = fixture(nodata=-9999)
        with patch.object(main, "hybrid_adapter", RecordingAdapter()):
            response = self.request_with_job(content, query="?tile_size=3&batch_size=4")
        self.assertEqual(response.status_code, 200, response.text[:200])
        self.assertEqual(response.headers["content-type"], "image/tiff")
        self.assertIn("copy;dur=", response.headers["server-timing"])
        self.assertIn("inference;dur=", response.headers["server-timing"])
        self.assertIn("input_prediction.tif", response.headers["content-disposition"])
        with MemoryFile(response.content) as mem, mem.open() as src:
            output = src.read(1)
            self.assertEqual(output.shape, (7, 11))
            self.assertEqual(output[0, 0], 0)
            self.assertEqual(np.count_nonzero(output), 76)
            self.assertEqual(src.crs.to_epsg(), 4326)

    def test_inspect_nan_nodata_is_json_safe(self):
        content, _ = fixture(nodata=np.nan)
        response = self.client.post("/inspect-raster",
                                   files={"file": ("nan.tif", content)})
        self.assertEqual(response.status_code, 200)
        metadata = response.json()["metadata"]
        self.assertEqual(metadata["band_count"], 204)
        self.assertIsNone(metadata["no_data_value"])
        self.assertEqual(metadata["no_data_special"], "nan")

    def test_raw_tile_zip(self):
        import zipfile
        content, _ = fixture()
        with patch.object(main.tempfile, "mkdtemp", return_value=str(self.job_dir)):
            response = self.client.post("/tile-raster?tile_size=4",
                                       files={"file": ("input.tif", content)})
        self.assertFalse(self.job_dir.exists())
        self.assertEqual(response.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertEqual(len(archive.namelist()), 6)
            with MemoryFile(archive.read("input_row0_col0.tif")) as mem, mem.open() as src:
                self.assertEqual(src.count, 204)
                self.assertEqual(src.shape, (4, 4))
                self.assertEqual(src.crs.to_epsg(), 4326)

    def test_busy_job_rejects_without_second_copy(self):
        self.assertTrue(main._raster_job_slot.acquire(blocking=False))
        try:
            with patch.object(main, "_copy_raster_upload") as copy:
                response = self.client.post("/predict-raster", files={"file": ("busy.tif", b"test")})
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.headers["retry-after"], "10")
            copy.assert_not_called()
        finally:
            main._raster_job_slot.release()

    def test_empty_upload(self):
        self.assertEqual(self.request_with_job(b"").status_code, 400)

    def test_invalid_band_count(self):
        content, _ = fixture(bands=3)
        self.assertEqual(self.request_with_job(content).status_code, 400)

    def test_wrong_extension_and_query_bounds(self):
        self.assertEqual(self.client.post("/predict-raster",
                         files={"file": ("invalid.jpg", b"invalid")}).status_code, 400)
        for query in ("tile_size=0", "tile_size=129", "batch_size=257"):
            response = self.client.post("/predict-raster?" + query,
                                        files={"file": ("input.tif", b"invalid")})
            self.assertEqual(response.status_code, 422)

    def test_upload_limit_and_cleanup(self):
        with patch.object(main, "MAX_RASTER_UPLOAD_BYTES", 8):
            response = self.request_with_job(b"0123456789")
        self.assertEqual(response.status_code, 413)

    def test_chunked_upload(self):
        class BoundedReader(io.BytesIO):
            def read(self, size=-1):
                self.assert_size(size)
                return super().read(size)

            def assert_size(self, size):
                if not 0 < size <= main.RASTER_UPLOAD_CHUNK_BYTES:
                    raise AssertionError("Unbounded read")

        content = b"x" * (main.RASTER_UPLOAD_CHUNK_BYTES + 17)
        path = self.job_dir / "upload.tif"
        main._copy_raster_upload(BoundedReader(content), path)
        self.assertEqual(path.read_bytes(), content)
        path.unlink()

    def test_missing_model_cleanup(self):
        with patch.object(main, "predict_raster", side_effect=FileNotFoundError("missing checkpoint")):
            self.assertEqual(self.request_with_job(b"raster").status_code, 503)

    def test_unexpected_failure_cleanup(self):
        with patch.object(main, "predict_raster", side_effect=RuntimeError("inference failed")):
            self.assertEqual(self.request_with_job(b"raster").status_code, 500)


@unittest.skipUnless(os.getenv("TERRASPECTRA_REAL_MODEL_TEST") == "1",
                     "Opt in to trained-checkpoint inference with TERRASPECTRA_REAL_MODEL_TEST=1")
class TestTrainedModelParity(unittest.TestCase):
    def test_tiled_api_matches_previous_full_cube_inference(self):
        content, data = fixture()
        coords = [(r, c) for r in range(7) for c in range(11)]
        original = main.hybrid_adapter.predict_pixels(np.moveaxis(data, 0, -1), coords, batch_size=4)
        cube = np.moveaxis(data, 0, -1)
        stats = (cube.mean(axis=(0, 1), keepdims=True),
                 cube.std(axis=(0, 1), keepdims=True))
        with_stats = main.hybrid_adapter.predict_pixels(
            cube, coords[:3], batch_size=4, normalization_stats=stats)
        self.assertEqual(with_stats, original[:3])
        expected = np.asarray([x["dataset_class_id"] for x in original]).reshape(7, 11)
        with TestClient(main.app) as client:
            response = client.post("/predict-raster?tile_size=3&batch_size=4",
                                  files={"file": ("real_model_test.tif", content)})
        self.assertEqual(response.status_code, 200)
        with MemoryFile(response.content) as mem, mem.open() as src:
            np.testing.assert_array_equal(src.read(1), expected)
            self.assertEqual(src.crs.to_epsg(), 4326)
