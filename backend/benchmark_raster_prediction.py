"""Reproducible sparse-valid raster benchmark using the real trained model.

Run from backend: python benchmark_raster_prediction.py --size 1700
The generated uncompressed BigTIFF is >2 GiB and contains only 64
valid pixels by default. This tests large-raster I/O and bounded-memory
inference, not dense multi-GB throughput or classification accuracy.
Temporary files are removed on completion/failure.
"""

import argparse
import json
import tempfile
import time
from pathlib import Path

import numpy as np
import rasterio
import torch
from rasterio.transform import from_origin
from rasterio.windows import Window

from app.services.hyperspectral_hybrid_adapter import HyperspectralHybridAdapter
from app.services.raster_prediction_service import predict_raster


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=256, help="Square raster width/height")
    parser.add_argument("--valid-size", type=int, default=8, help="Square valid patch width")
    parser.add_argument("--tile-size", type=int, default=64)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--device", choices=("auto", "cpu", "mps", "cuda"), default="auto")
    args = parser.parse_args()
    if not 5 <= args.size <= 2048 or not 1 <= args.valid_size <= min(128, args.size):
        parser.error("size must be 5–2048 and valid-size 1–128, no larger than size")
    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA requested but unavailable")
    if args.device == "mps" and not torch.backends.mps.is_available():
        parser.error("MPS requested but unavailable")
    adapter = HyperspectralHybridAdapter(device=args.device)
    if adapter.device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(adapter.device)

    with tempfile.TemporaryDirectory(prefix="terraspectra_benchmark_") as directory:
        source = Path(directory) / "synthetic.tif"
        output = Path(directory) / "classes.tif"
        offset = min(62, args.size - args.valid_size)
        with rasterio.open(source, "w", driver="GTiff", count=204,
                           width=args.size, height=args.size, crs="EPSG:4326",
                           transform=from_origin(79.95, 23.19, .0001, .0001),
                           dtype="float32", nodata=0, tiled=True,
                           blockxsize=64, blockysize=64, BIGTIFF="YES",
                           SPARSE_OK="FALSE") as dst:
            values = np.random.default_rng(42).uniform(
                1, 100, (204, args.valid_size, args.valid_size)).astype("float32")
            dst.write(values, window=Window(offset, offset, args.valid_size, args.valid_size))

        file_size = source.stat().st_size
        print(f"Input: {file_size / 1024**3:.3f} GiB on disk; "
              f"{args.valid_size**2} valid pixels", flush=True)
        started = time.perf_counter()
        summary = predict_raster(source, output, batch_size=args.batch_size,
                                 tile_size=args.tile_size, adapter=adapter)
        if adapter.device.type == "cuda":
            torch.cuda.synchronize(adapter.device)
        elif adapter.device.type == "mps":
            torch.mps.synchronize()
        seconds = time.perf_counter() - started
        with rasterio.open(source) as src, rasterio.open(output) as dst:
            assert src.crs == dst.crs and src.transform == dst.transform
            assert src.shape == dst.shape
            classes = dst.read(1)
            assert np.count_nonzero(classes) == args.valid_size**2
            assert np.all((classes >= 0) & (classes <= 16))
            assert summary["predicted_pixels"] == args.valid_size**2
            assert summary["nodata_pixels"] == args.size**2 - args.valid_size**2

        report = {
            **summary,
            "device": str(adapter.device),
            "source_file_bytes": file_size,
            "decoded_cube_bytes": args.size**2 * 204 * 4,
            "seconds_including_model_load": round(seconds, 3),
            "fixture": "synthetic sparse-valid raster; not disease validation",
        }
        if adapter.device.type == "cuda":
            report["peak_cuda_allocated_MiB"] = round(
                torch.cuda.max_memory_allocated(adapter.device) / 1024**2, 2)
        elif adapter.device.type == "mps":
            report["mps_allocated_after_inference_MiB"] = round(
                torch.mps.current_allocated_memory() / 1024**2, 2)
        try:
            import resource
            import sys
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            report["peak_process_rss_MiB"] = round(
                peak / (1024**2 if sys.platform == "darwin" else 1024), 2)
        except ImportError:
            pass
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
