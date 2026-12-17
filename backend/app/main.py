import os
import tempfile
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
import shutil
import zipfile

from fastapi import Query
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.services.raster_tiling_service import tile_raster

from app.services.raster_service import inspect_raster
from app.services.model_adapter_3dcnn import RGB3DCNNModelAdapter

app = FastAPI(
    title="TerraSpectra API",
    description="Backend service for grapevine disease detection",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
model_adapter = RGB3DCNNModelAdapter()


@app.get("/")
def home():
    return {
        "message": "Welcome to TerraSpectra API",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "TerraSpectra"
    }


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


@app.post("/inspect-raster")
async def inspect_raster_endpoint(file: UploadFile = File(...)):

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty file uploaded"
        )

    suffix = Path(file.filename or "upload.tif").suffix or ".tif"

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp:
            temp.write(contents)
            temp_path = temp.name

        metadata = inspect_raster(temp_path)

        return {
            "message": "Raster inspection successful",
            "filename": file.filename,
            "metadata": metadata
        }

    except (ValueError, OSError) as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
@app.post("/tile-raster")
async def tile_raster_endpoint(
    file: UploadFile = File(...),
    tile_size: int = Query(256, gt=0, le=2048)
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    suffix = Path(file.filename).suffix.lower()

    if suffix not in [".tif", ".tiff"]:
        raise HTTPException(
            status_code=400,
            detail="Only TIFF and GeoTIFF files are supported"
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty raster uploaded"
        )

    temp_dir = tempfile.mkdtemp(prefix="terraspectra_tiles_")

    try:
        input_path = Path(temp_dir) / f"input{suffix}"
        output_dir = Path(temp_dir) / "tiles"

        input_path.write_bytes(contents)

        tile_paths = tile_raster(
            input_path=str(input_path),
            output_dir=str(output_dir),
            tile_size=tile_size
        )

        zip_path = Path(temp_dir) / "raster_tiles.zip"

        with zipfile.ZipFile(
            zip_path,
            "w",
            zipfile.ZIP_DEFLATED
        ) as zip_file:

            for tile_path in tile_paths:
                zip_file.write(
                    tile_path,
                    arcname=Path(tile_path).name
                )

        return FileResponse(
            path=zip_path,
            media_type="application/zip",
            filename=f"{Path(file.filename).stem}_tiles.zip",
            background=BackgroundTask(
                shutil.rmtree,
                temp_dir,
                ignore_errors=True
            )
        )

    except (ValueError, FileNotFoundError, OSError) as e:
        shutil.rmtree(temp_dir, ignore_errors=True)

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
