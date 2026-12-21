"""Bounded-window hybrid inference for georeferenced 204-band rasters."""

import os
import tempfile
from pathlib import Path
from threading import Lock

import numpy as np
import rasterio
from rasterio.windows import Window

from app.services.hyperspectral_hybrid_adapter import HyperspectralHybridAdapter

SPECTRAL_BANDS = 204
DEFAULT_TILE_SIZE = 64
MAX_TILE_SIZE = 128
MAX_BATCH_SIZE = 256
GDAL_CACHE_BYTES = 64 * 1024 * 1024

# Serialize dense raster jobs to bound aggregate activation/tile memory per
# process. The model is reused rather than reloaded for every raster.
_raster_lock = Lock()
_default_adapter = None


def _windows(height, width, tile_size):
    for row in range(0, height, tile_size):
        for col in range(0, width, tile_size):
            yield Window(col, row, min(tile_size, width - col),
                         min(tile_size, height - row))


def _read_valid(src, window):
    """A center is valid only if all 204 bands are unmasked and finite."""
    masked = src.read(window=window, out_dtype="float32", masked=True)
    values = np.asarray(masked.data)
    valid = np.isfinite(values).all(axis=0)
    mask = np.ma.getmask(masked)
    if mask is not np.ma.nomask:
        valid &= ~np.asarray(mask).any(axis=0)
    return values, valid


def _scene_statistics(src, tile_size):
    """Merge tile moments in float64; never standardize each tile separately.

    Training standardized each band across the scene. Valid-only population
    moments retain that convention while excluding masked/nonfinite pixels.
    """
    count = 0
    mean = np.zeros(SPECTRAL_BANDS, dtype=np.float64)
    m2 = np.zeros_like(mean)
    for window in _windows(src.height, src.width, tile_size):
        data, valid = _read_valid(src, window)
        n = int(valid.sum())
        if not n:
            continue
        values = (data.reshape(SPECTRAL_BANDS, -1) if valid.all()
                  else data[:, valid]).astype(np.float64)
        tile_mean = values.mean(axis=1)
        values -= tile_mean[:, None]
        tile_m2 = np.einsum("ij,ij->i", values, values)
        combined = count + n
        delta = tile_mean - mean
        m2 += tile_m2 + delta**2 * (count * n / combined)
        mean += delta * (n / combined)
        count = combined
    std = np.sqrt(np.maximum(m2 / max(count, 1), 0))
    return mean, np.maximum(std, 1e-6), count


def _normalized_halo(src, window, padding, mean, std):
    """Read a core plus its real neighbors; reflect only at scene edges."""
    row, col = int(window.row_off), int(window.col_off)
    h, w = int(window.height), int(window.width)
    r0, c0 = max(0, row - padding), max(0, col - padding)
    r1 = min(src.height, row + h + padding)
    c1 = min(src.width, col + w + padding)
    data, valid = _read_valid(src, Window(c0, r0, c1 - c0, r1 - r0))
    core_valid = valid[row - r0:row - r0 + h, col - c0:col - c0 + w]
    if not core_valid.any():
        return None, core_valid
    # Mean substitution in standardized space is zero. Invalid centers are
    # never classified; this only supplies neutral context to valid neighbors.
    if valid.all():
        normalized = ((data - mean[:, None, None]) / std[:, None, None]).astype(np.float32)
    else:
        normalized = np.zeros(data.shape, dtype=np.float32)
        normalized[:, valid] = (
            (data[:, valid] - mean[:, None]) / std[:, None]
        ).astype(np.float32)
    pad = (
        (0, 0),
        (r0 - (row - padding), row + h + padding - r1),
        (c0 - (col - padding), col + w + padding - c1),
    )
    return (np.pad(normalized, pad, mode="reflect") if any(a or b for a, b in pad)
            else normalized), core_valid


def _classify_tile(adapter, halo, valid, batch_size):
    result = np.zeros(valid.shape, dtype=np.uint8)
    coordinates = np.argwhere(valid)
    patch_size = adapter.patch_size
    if not len(coordinates):
        return result
    windows = np.lib.stride_tricks.sliding_window_view(
        halo, (patch_size, patch_size), axis=(1, 2)).transpose(1, 2, 0, 3, 4)
    for start in range(0, len(coordinates), batch_size):
        batch = coordinates[start:start + batch_size]
        patches = np.ascontiguousarray(windows[batch[:, 0], batch[:, 1]])
        ids = np.asarray(adapter.predict_patch_classes(patches))
        if (ids.shape != (len(batch),) or not np.issubdtype(ids.dtype, np.integer)
                or np.any((ids < 1) | (ids > 16))):
            raise RuntimeError("Hybrid model returned invalid class IDs.")
        result[batch[:, 0], batch[:, 1]] = ids
    return result


def predict_raster(input_path: str, output_path: str, batch_size: int = 32,
                   tile_size: int = DEFAULT_TILE_SIZE, *, adapter=None):
    """Classify valid pixels in two bounded passes and stitch directly to disk.

    Output: uint8 class IDs 1–16; 0 is NoData. CRS, transform and dimensions
    match the input. No full cube or full-scene prediction map is allocated.
    The Salinas taxonomy is crop/land cover, not disease risk.
    """
    global _default_adapter
    model_name = getattr(adapter, "output_model_name", "Hybrid 3D-CNN + DeiT")
    taxonomy = getattr(adapter, "output_taxonomy", "Salinas")
    input_path, output_path = Path(input_path), Path(output_path)
    if not input_path.is_file():
        raise FileNotFoundError(f"Input raster not found: {input_path}")
    if input_path.resolve() == output_path.resolve():
        raise ValueError("Output must not overwrite the input raster.")
    if not isinstance(batch_size, int) or not 1 <= batch_size <= MAX_BATCH_SIZE:
        raise ValueError(f"Batch size must be between 1 and {MAX_BATCH_SIZE}.")
    if not isinstance(tile_size, int) or not 1 <= tile_size <= MAX_TILE_SIZE:
        raise ValueError(f"Tile size must be between 1 and {MAX_TILE_SIZE}.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # A failed job must not leave a partial classification at the output path.
    fd, temporary = tempfile.mkstemp(suffix=".tif", dir=output_path.parent)
    os.close(fd)
    try:
        with _raster_lock, rasterio.Env(GDAL_CACHEMAX=GDAL_CACHE_BYTES):
            with rasterio.open(input_path) as src:
                if src.count != SPECTRAL_BANDS:
                    raise ValueError(f"Expected 204 spectral bands, got {src.count}.")
                if any(np.dtype(dtype).kind not in "uif" for dtype in src.dtypes):
                    raise ValueError("Raster bands must contain real numeric values.")
                height, width = src.height, src.width
                # Match the trained model's 9x9 reflect padding requirement.
                if min(height, width) < 5:
                    raise ValueError("Raster width and height must be at least 5 pixels.")
                mean, std, valid_count = _scene_statistics(src, tile_size)
                if valid_count:
                    if adapter is None:
                        if _default_adapter is None:
                            _default_adapter = HyperspectralHybridAdapter()
                        adapter = _default_adapter
                    padding = adapter.patch_size // 2
                    adapter.load_model()
                profile = dict(driver="GTiff", height=height, width=width,
                               count=1, dtype="uint8", nodata=0, compress="deflate",
                               crs=src.crs, transform=src.transform, tiled=True,
                               blockxsize=128, blockysize=128, BIGTIFF="IF_SAFER")
                classes = set()
                predicted = 0
                with rasterio.open(temporary, "w", **profile) as dst:
                    dst.update_tags(model=model_name, taxonomy=taxonomy,
                                    nodata_policy="all_bands_valid; mean_filled_context")
                    for window in _windows(height, width, tile_size):
                        if valid_count:
                            halo, valid = _normalized_halo(src, window, padding, mean, std)
                            tile = _classify_tile(adapter, halo, valid, batch_size)
                        else:
                            tile = np.zeros((int(window.height), int(window.width)),
                                            dtype=np.uint8)
                        predicted += int(np.count_nonzero(tile))
                        classes.update(int(x) for x in np.unique(tile) if x)
                        dst.write(tile, 1, window=window)
                if predicted != valid_count:
                    raise RuntimeError("Raster validity changed during inference.")
        os.replace(temporary, output_path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return {
        "input_file": input_path.name,
        "output_file": output_path.name,
        "height": height,
        "width": width,
        "total_pixels": height * width,
        "valid_pixels": valid_count,
        "predicted_pixels": predicted,
        "nodata_pixels": height * width - predicted,
        "classes_detected": sorted(classes),
        "tile_size": tile_size,
        "batch_size": batch_size,
        "model": model_name,
        "status": "success",
    }
