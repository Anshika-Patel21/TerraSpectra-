import numpy as np
import rasterio
from pathlib import Path
from rasterio.errors import RasterioIOError


def inspect_raster(file_path: str):

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("Raster file not found")

    try:
        with rasterio.open(path) as src:

            metadata = {
                "file_name": path.name,
                "width": src.width,
                "height": src.height,
                "band_count": src.count,
                "crs": str(src.crs) if src.crs else None,
                "has_georeferencing": src.crs is not None,

                "resolution": {
                    "x": abs(src.transform.a),
                    "y": abs(src.transform.e)
                },

                "bounds": {
                    "left": src.bounds.left,
                    "bottom": src.bounds.bottom,
                    "right": src.bounds.right,
                    "top": src.bounds.top
                },

                "transform": list(src.transform)[:6],

                "data_types": list(src.dtypes),
                # JSON cannot represent NaN or infinity as numeric values.
                "no_data_value": (src.nodata if src.nodata is None or np.isfinite(src.nodata)
                                  else None),
                "no_data_special": (str(src.nodata) if src.nodata is not None
                                    and not np.isfinite(src.nodata) else None)
            }

            # Bounded-resolution spectral sampling
            sample_height = min(src.height, 128)
            sample_width = min(src.width, 128)
            spectral_profile = []

            for band in range(1, src.count + 1):
                samples = src.read(
                    band,
                    out_shape=(sample_height, sample_width),
                    masked=True
                )

                values = samples.compressed()
                values = values[np.isfinite(values)]

                if values.size == 0:
                    spectral_profile.append({
                        "band": band,
                        "mean": None,
                        "std": None
                    })
                    continue

                spectral_profile.append({
                    "band": band,
                    "mean": float(np.mean(values, dtype=np.float64)),
                    "std": float(np.std(values, dtype=np.float64))
                })

            metadata["spectral_profile"] = spectral_profile

            metadata["spectral_sampling"] = {
                "width": sample_width,
                "height": sample_height,
                "method": "sampled band statistics"
            }

            return metadata

    except RasterioIOError:
        raise ValueError("Invalid or unsupported raster file")
