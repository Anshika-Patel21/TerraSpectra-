import os
import tempfile
import time
from threading import BoundedSemaphore
import shutil
import zipfile
import numpy as np  # type: ignore[import-not-found]
from scipy.io import loadmat

from app.services.hyperspectral_pca import HyperspectralPCA
from app.services.raster_prediction_service import (
    predict_raster, DEFAULT_TILE_SIZE, MAX_TILE_SIZE
)
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.services.raster_tiling_service import tile_raster
from app.services.raster_service import inspect_raster

from app.services.model_adapter_3dcnn import RGB3DCNNModelAdapter
from app.services.hyperspectral_3dcnn_adapter import Hyperspectral3DCNNAdapter
from app.services.hyperspectral_hybrid_adapter import HyperspectralHybridAdapter


# ==========================================================
# FASTAPI APPLICATION
# ==========================================================

app = FastAPI(
    title="TerraSpectra API",
    description="Backend service for hyperspectral crop analysis",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================================
# MODEL INITIALIZATION
# ==========================================================

model_adapter = RGB3DCNNModelAdapter()

hyperspectral_adapter = Hyperspectral3DCNNAdapter()

hybrid_adapter = HyperspectralHybridAdapter()


# FastAPI spools multipart uploads; copy to the inference directory in chunks
# instead of materializing a second full upload in Python memory.
RASTER_UPLOAD_CHUNK_BYTES = 1024 * 1024
MAX_RASTER_UPLOAD_BYTES = 8 * 1024**3
# Avoid concurrent multi-GB inference copies in the same server process.
# Multipart parsing may already have spooled the request, so deployment-level
# request size and concurrency limits remain necessary.
_raster_job_slot = BoundedSemaphore(1)


def _copy_raster_upload(source, destination):
    total = 0
    with destination.open("wb") as output:
        while chunk := source.read(RASTER_UPLOAD_CHUNK_BYTES):
            total += len(chunk)
            if total > MAX_RASTER_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Raster exceeds the 8 GiB API limit.")
            output.write(chunk)
    if not total:
        raise HTTPException(status_code=400, detail="Empty raster uploaded")


# ==========================================================
# HOME
# ==========================================================

@app.get("/")
def home():
    return {
        "message": "Welcome to TerraSpectra API",
        "status": "Running"
    }


# ==========================================================
# HEALTH CHECK
# ==========================================================

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "TerraSpectra"
    }


# ==========================================================
# RGB IMAGE PREDICTION
# ==========================================================

@app.post("/predict")
async def predict(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    suffix = Path(file.filename).suffix.lower()

    if suffix not in [".jpg", ".jpeg", ".png"]:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, JPEG and PNG images are supported"
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty image uploaded"
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp:

            temp.write(contents)
            temp_path = temp.name

        result = model_adapter.predict(temp_path)

        result["filename"] = file.filename

        return result

    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# ==========================================================
# RASTER INSPECTION
# ==========================================================

@app.post("/inspect-raster")
def inspect_raster_endpoint(file: UploadFile = File(...)):
    try:
        suffix = Path(file.filename or "upload.tif").suffix.lower() or ".tif"
        if suffix not in [".tif", ".tiff"]:
            raise HTTPException(status_code=400, detail="Only TIFF and GeoTIFF files are supported")
        with tempfile.TemporaryDirectory(prefix="terraspectra_inspection_") as directory:
            path = Path(directory) / ("input" + suffix)
            _copy_raster_upload(file.file, path)
            metadata = inspect_raster(str(path))
            return {
                "message": "Raster inspection successful",
                "filename": file.filename,
                "metadata": metadata,
            }
    except (ValueError, OSError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        file.file.close()


# ==========================================================
# RASTER TILING
# ==========================================================

@app.post("/tile-raster")
def tile_raster_endpoint(
    file: UploadFile = File(...),
    tile_size: int = Query(256, gt=0, le=2048)
):
    temp_dir = None
    response_ready = False
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename is required")
        suffix = Path(file.filename).suffix.lower()
        if suffix not in [".tif", ".tiff"]:
            raise HTTPException(status_code=400, detail="Only TIFF and GeoTIFF files are supported")
        temp_dir = tempfile.mkdtemp(prefix="terraspectra_tiles_")
        input_path = Path(temp_dir) / f"input{suffix}"
        output_dir = Path(temp_dir) / "tiles"
        _copy_raster_upload(file.file, input_path)

        tile_paths = tile_raster(
            input_path=str(input_path),
            output_dir=str(output_dir),
            tile_size=tile_size,
        )
        zip_path = Path(temp_dir) / "raster_tiles.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
            for tile_path in tile_paths:
                archive.write(tile_path, arcname=Path(tile_path).name)

        response = FileResponse(
            path=zip_path,
            media_type="application/zip",
            filename=f"{Path(file.filename).stem}_tiles.zip",
            background=BackgroundTask(shutil.rmtree, temp_dir, ignore_errors=True),
        )
        response_ready = True
        return response
    except (ValueError, OSError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        try:
            file.file.close()
        finally:
            if temp_dir and not response_ready:
                shutil.rmtree(temp_dir, ignore_errors=True)


# ==========================================================
# ORIGINAL HYPERSPECTRAL 3D-CNN PREDICTION
# ==========================================================

@app.post("/predict-hyperspectral")
async def predict_hyperspectral(
    file: UploadFile = File(...),
    row: int = Query(..., ge=0),
    col: int = Query(..., ge=0)
):

    if not file.filename or Path(file.filename).suffix.lower() != ".mat":
        raise HTTPException(
            status_code=400,
            detail="Please upload a Salinas .mat hyperspectral file"
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty file uploaded"
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".mat"
        ) as temp:

            temp.write(contents)
            temp_path = temp.name

        result = hyperspectral_adapter.predict_from_mat(
            temp_path,
            row,
            col
        )

        result["filename"] = file.filename

        return result

    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# ==========================================================
# HYBRID 3D-CNN + DEIT PREDICTION
# ==========================================================

@app.post("/predict-hyperspectral-hybrid")
async def predict_hyperspectral_hybrid(
    file: UploadFile = File(...),
    row: int = Query(..., ge=0),
    col: int = Query(..., ge=0)
):

    if not file.filename or Path(file.filename).suffix.lower() != ".mat":
        raise HTTPException(
            status_code=400,
            detail="Please upload a Salinas .mat hyperspectral file"
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty file uploaded"
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".mat"
        ) as temp:

            temp.write(contents)
            temp_path = temp.name

        result = hybrid_adapter.predict_from_mat(
            temp_path,
            row,
            col
        )

        result["filename"] = file.filename

        return result

    except FileNotFoundError as e:
        raise HTTPException(
            status_code=503,
            detail=str(e)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

# ==========================================================
# HYPERSPECTRAL PCA DIMENSIONALITY REDUCTION
# ==========================================================

@app.post("/reduce-hyperspectral-pca")
async def reduce_hyperspectral_pca(
    file: UploadFile = File(...),
    n_components: int = Query(30, ge=1, le=204)
):

    if not file.filename or Path(file.filename).suffix.lower() != ".mat":
        raise HTTPException(
            status_code=400,
            detail="Please upload a MATLAB .mat hyperspectral file"
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty file uploaded"
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".mat"
        ) as temp:
            temp.write(contents)
            temp_path = temp.name

        data = loadmat(temp_path)

        if "salinas_corrected" in data:
            cube = data["salinas_corrected"]
        else:
            candidates = [
                value for key, value in data.items()
                if not key.startswith("__")
                and isinstance(value, np.ndarray)
                and value.ndim == 3
            ]

            if len(candidates) != 1:
                raise ValueError(
                    "Could not identify a unique 3D hyperspectral cube."
                )

            cube = candidates[0]

        cube = np.asarray(cube, dtype=np.float32)

        if not np.isfinite(cube).all():
            raise ValueError("Cube contains NaN or infinite values.")

        if n_components > cube.shape[2]:
            raise ValueError(
                "Number of components cannot exceed spectral bands."
            )

        pca = HyperspectralPCA(n_components=n_components)

        reduced_cube = pca.fit_transform(cube)

        return {
            "message": "PCA dimensionality reduction successful",
            "filename": file.filename,
            "original_shape": list(cube.shape),
            "reduced_shape": list(reduced_cube.shape),
            "original_bands": int(cube.shape[2]),
            "reduced_components": n_components,
            "explained_variance": pca.explained_variance()
        }

    except (ValueError, OSError) as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# ==========================================================
# FULL RASTER PREDICTION
# ==========================================================

@app.post("/predict-raster")
def predict_raster_endpoint(
    file: UploadFile = File(...),
    batch_size: int = Query(32, gt=0, le=256),
    tile_size: int = Query(DEFAULT_TILE_SIZE, gt=0, le=MAX_TILE_SIZE)
):
    # A synchronous route runs in FastAPI's worker threadpool, leaving
    # unrelated async endpoints responsive during CPU/GPU inference.
    temp_dir = None
    response_ready = False
    acquired = False
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename is required")
        suffix = Path(file.filename).suffix.lower()
        if suffix not in [".tif", ".tiff"]:
            raise HTTPException(status_code=400, detail="Only TIFF and GeoTIFF files are supported")

        acquired = _raster_job_slot.acquire(blocking=False)
        if not acquired:
            raise HTTPException(status_code=503, detail="Raster inference is busy; retry shortly.",
                                headers={"Retry-After": "10"})
        temp_dir = tempfile.mkdtemp(prefix="terraspectra_prediction_")
        input_path = Path(temp_dir) / f"input{suffix}"
        output_path = Path(temp_dir) / "prediction.tif"
        start_copy = time.perf_counter()
        _copy_raster_upload(file.file, input_path)
        start_inference = time.perf_counter()

        predict_raster(
            input_path=str(input_path),
            output_path=str(output_path),
            batch_size=batch_size,
            tile_size=tile_size,
            adapter=hybrid_adapter,
        )
        finished = time.perf_counter()
        response = FileResponse(
            path=output_path,
            media_type="image/tiff",
            headers={"Server-Timing": f"copy;dur={(start_inference-start_copy)*1000:.3f}, "
                                      f"inference;dur={(finished-start_inference)*1000:.3f}"},
            filename=f"{Path(file.filename).stem}_prediction.tif",
            background=BackgroundTask(shutil.rmtree, temp_dir, ignore_errors=True),
        )
        response_ready = True
        return response
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except (ValueError, OSError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        try:
            file.file.close()
        finally:
            if temp_dir and not response_ready:
                shutil.rmtree(temp_dir, ignore_errors=True)
            if acquired:
                _raster_job_slot.release()
