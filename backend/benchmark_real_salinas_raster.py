"""Real Salinas spectral data -> unreferenced TIFF -> tiles -> stitched TIFF.

Salinas MAT arrays lack geographic affine/CRS metadata. The TIFF uses a local
pixel grid with CRS unset. This verifies spectral values and stitching, NOT
real farm coordinates or satellite acquisition provenance.
"""
import argparse
import hashlib
import json
import tempfile
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.windows import Window
from scipy.io import loadmat

from app.services.raster_service import inspect_raster
from app.services.raster_tiling_service import stitch_tiles, tile_raster


def benchmark(source_mat, tile_size):
    data = loadmat(source_mat)["salinas_corrected"]
    if data.ndim != 3 or data.shape[-1] != 204 or not np.isfinite(data).all():
        raise ValueError("Expected a finite real 204-band Salinas cube")
    cube = data.astype(np.float32)
    if not np.array_equal(cube, data):
        raise ValueError("float32 conversion would change original spectral values")
    del data
    height, width, bands = cube.shape
    transform = from_origin(0, height, 1, 1)  # synthetic local pixel grid, not GPS
    with tempfile.TemporaryDirectory(prefix="terraspectra_salinas_roundtrip_") as directory:
        root = Path(directory)
        source = root/"salinas_pixel_grid.tif"
        stitched = root/"stitched.tif"
        t = time.perf_counter()
        with rasterio.open(source, "w", driver="GTiff", count=bands,
                           height=height, width=width, dtype="float32",
                           transform=transform, tiled=True, blockxsize=64,
                           blockysize=64) as dst:
            for row in range(0, height, 64):
                for col in range(0, width, 64):
                    h, w = min(64,height-row), min(64,width-col)
                    dst.write(cube[row:row+h,col:col+w].transpose(2,0,1),
                              window=Window(col,row,w,h))
            dst.update_tags(source_dataset="Salinas corrected",
                            coordinate_system="local pixel grid; no geographic CRS")
        convert_seconds = time.perf_counter()-t
        metadata = inspect_raster(source)
        if metadata["band_count"] != bands or metadata["has_georeferencing"]:
            raise RuntimeError("Unexpected raster metadata")
        if len(metadata["spectral_profile"]) != bands:
            raise RuntimeError("Spectral profile incomplete")
        t = time.perf_counter()
        paths = tile_raster(source, root/"tiles", tile_size=tile_size)
        tiling_seconds = time.perf_counter()-t
        expected_tiles = ((height+tile_size-1)//tile_size)*((width+tile_size-1)//tile_size)
        if len(paths) != expected_tiles:
            raise RuntimeError("Incorrect tile count")
        t = time.perf_counter()
        stitch_tiles(paths, stitched)
        stitching_seconds = time.perf_counter()-t
        verified = 0
        with rasterio.open(stitched) as src:
            if (src.shape != (height,width) or src.count != bands or
                    src.transform != transform or src.crs is not None):
                raise RuntimeError("Raster roundtrip changed shape or local grid")
            for row in range(0,height,64):
                for col in range(0,width,64):
                    h,w = min(64,height-row), min(64,width-col)
                    actual = src.read(window=Window(col,row,w,h)).transpose(1,2,0)
                    if not np.array_equal(actual,cube[row:row+h,col:col+w]):
                        raise RuntimeError("Raster roundtrip changed spectral values")
                    verified += actual.size
        return {"dataset":"Real Salinas corrected, airborne hyperspectral benchmark",
                "source_sha256":hashlib.sha256(Path(source_mat).read_bytes()).hexdigest(),
                "shape":[height,width,bands],"source_tiff_bytes":source.stat().st_size,
                "tile_size":tile_size,"tile_count":len(paths),
                "pixels_verified":height*width,"spectral_values_verified":verified,
                "exact_roundtrip":True,"georeferenced":False,
                "spectral_profile_bands":len(metadata["spectral_profile"]),
                "convert_seconds":round(convert_seconds,3),
                "tiling_seconds":round(tiling_seconds,3),
                "stitching_seconds":round(stitching_seconds,3),
                "scope":"Real spectral data, local pixel grid only; not actual satellite GPS or multi-GiB input."}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cube", required=True, type=Path)
    p.add_argument("--tile-size", type=int, default=64)
    p.add_argument("--report", required=True, type=Path)
    args = p.parse_args()
    if args.tile_size < 1:
        p.error("Tile size must be positive")
    report = benchmark(args.cube,args.tile_size)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
