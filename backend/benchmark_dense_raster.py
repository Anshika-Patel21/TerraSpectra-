"""Dense, deterministic synthetic raster stress test; no trained-model claims."""
import argparse
import json
import tempfile
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.windows import Window

from app.services.raster_prediction_service import predict_raster


class EngineeringAdapter:
    """Exercise every 9x9 patch with deterministic, independently verifiable output."""
    patch_size = 9
    output_model_name = "Synthetic engineering fixture (not trained inference)"
    output_taxonomy = "Synthetic classes 1 and 2"

    def load_model(self):
        pass

    def predict_patch_classes(self, patches):
        # Every patch is extracted; use its center spectrum to verify placement.
        return np.where(patches[:, 0, 4, 4] > 0, 1, 2).astype(np.uint8)


def benchmark(size, tile_size, batch_size, *, trained=False, device="auto"):
    if trained:
        from app.services.hyperspectral_hybrid_adapter import HyperspectralHybridAdapter
        adapter = HyperspectralHybridAdapter(device=device)
    else:
        adapter = EngineeringAdapter()
    with tempfile.TemporaryDirectory(prefix="terraspectra_dense_") as directory:
        source = Path(directory) / "dense.tif"
        output = Path(directory) / "classes.tif"
        begin = time.perf_counter()
        with rasterio.open(source, "w", driver="GTiff", count=204,
                           width=size, height=size, crs="EPSG:4326",
                           transform=from_origin(79.95, 23.19, .0001, .0001),
                           dtype="float32", tiled=True, blockxsize=64,
                           blockysize=64, BIGTIFF="YES") as dst:
            for row in range(0, size, 64):
                for col in range(0, size, 64):
                    h, w = min(64, size-row), min(64, size-col)
                    pattern = ((np.arange(row, row+h)[:, None] +
                                np.arange(col, col+w)[None, :]) % 2).astype("float32")
                    values = np.arange(1, 205, dtype="float32")[:, None, None] + 2*pattern
                    dst.write(values, window=Window(col, row, w, h))
        generation_seconds = time.perf_counter() - begin
        file_size = source.stat().st_size
        print(f"Dense synthetic raster: {file_size / 1024**3:.3f} GiB, {size**2:,} valid pixels", flush=True)
        start = time.perf_counter()
        report = predict_raster(source, output, tile_size=tile_size,
                                batch_size=batch_size, adapter=adapter)
        elapsed = time.perf_counter() - start
        with rasterio.open(source) as src, rasterio.open(output) as dst:
            assert src.shape == dst.shape and src.crs == dst.crs
            assert src.transform == dst.transform and dst.nodata == 0
            assert dst.tags()["model"] == ("Hybrid 3D-CNN + DeiT" if trained else EngineeringAdapter.output_model_name)
            for row in range(0, size, 64):
                h = min(64, size-row)
                expected = np.where((np.arange(row, row+h)[:, None] +
                                     np.arange(size)[None, :]) % 2, 1, 2)
                actual = dst.read(1, window=Window(0, row, size, h))
                if trained:
                    assert np.all((actual >= 1) & (actual <= 16))
                else:
                    assert np.array_equal(actual, expected)
        assert report["valid_pixels"] == report["predicted_pixels"] == size**2
        assert report["nodata_pixels"] == 0
        report.update(source_file_bytes=file_size, decoded_cube_bytes=size**2*204*4,
                      generation_seconds=round(generation_seconds, 3),
                      inference_pipeline_seconds=round(elapsed, 3),
                      verified_pixels_per_second=round(size**2/elapsed, 2),
                      verified_every_pixel=True, trained_model=trained,
                      verification="valid class range" if trained else "exact expected class every pixel",
                      device=str(adapter.device) if trained else "CPU engineering fixture")
        try:
            import resource
            import sys
            report["peak_process_rss_MiB"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss /
                                                   (1024**2 if sys.platform == "darwin" else 1024), 2)
        except ImportError:
            pass
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=1700)
    parser.add_argument("--tile-size", type=int, default=64)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--trained", action="store_true",
                        help="Use actual hybrid; dense multi-GB inference may take hours")
    parser.add_argument("--device", choices=["auto","cpu","cuda","mps"], default="auto")
    args = parser.parse_args()
    if not 5 <= args.size <= 2048:
        parser.error("size must be from 5 to 2048")
    result = json.dumps(benchmark(args.size, args.tile_size, args.batch_size, trained=args.trained, device=args.device), indent=2)
    print(result)
    if args.report:
        args.report.write_text(result + "\n")
