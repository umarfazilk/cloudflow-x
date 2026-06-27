from pathlib import Path
import shutil
import h5py
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles


PROJECT_ROOT = Path(__file__).resolve().parents[1]

UPLOAD_ROOT = PROJECT_ROOT / "data" / "raw" / "uploaded_triplets"
LATEST_UPLOAD_DIR = UPLOAD_ROOT / "latest"

REQUIRED_VARIABLE = "CMI"

app = FastAPI(
    title="CloudFlow-X Upload Server",
    description="Upload real satellite NetCDF triplets for CloudFlow-X processing.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def clean_latest_upload_folder():
    LATEST_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    for item in LATEST_UPLOAD_DIR.iterdir():
        if item.is_file():
            item.unlink()


def save_upload_file(upload_file: UploadFile, destination: Path):
    with destination.open("wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)


def inspect_netcdf_file(path: Path):
    try:
        with h5py.File(path, "r") as file:
            variables = list(file.keys())

            if REQUIRED_VARIABLE not in file:
                raise HTTPException(
                    status_code=400,
                    detail=f"{path.name} does not contain required variable '{REQUIRED_VARIABLE}'.",
                )

            shape = file[REQUIRED_VARIABLE].shape
            dtype = str(file[REQUIRED_VARIABLE].dtype)

            return {
                "filename": path.name,
                "valid": True,
                "variables": variables,
                "cmi_shape": shape,
                "cmi_dtype": dtype,
                "size_mb": round(path.stat().st_size / (1024 * 1024), 3),
            }

    except OSError:
        raise HTTPException(
            status_code=400,
            detail=f"{path.name} is not a readable NetCDF/HDF5 file.",
        )


def validate_same_shape(file_infos):
    shapes = [tuple(info["cmi_shape"]) for info in file_infos]

    if len(set(shapes)) != 1:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Uploaded files do not have the same CMI shape.",
                "shapes": {
                    info["filename"]: info["cmi_shape"]
                    for info in file_infos
                },
            },
        )


@app.get("/")
def root():
    return {
        "project": "CloudFlow-X",
        "message": "Upload server is running.",
        "upload_endpoint": "/api/upload-triplet",
        "latest_triplet_folder": str(LATEST_UPLOAD_DIR),
    }


@app.post("/api/upload-triplet")
async def upload_triplet(
    frame_t0: UploadFile = File(...),
    frame_tmid: UploadFile = File(...),
    frame_t1: UploadFile = File(...),
):
    uploaded_files = [frame_t0, frame_tmid, frame_t1]

    for upload_file in uploaded_files:
        if not upload_file.filename.lower().endswith((".nc", ".h5", ".hdf5")):
            raise HTTPException(
                status_code=400,
                detail=f"{upload_file.filename} is not a .nc/.h5/.hdf5 file.",
            )

    clean_latest_upload_folder()

    save_map = {
        "frame_t0.nc": frame_t0,
        "frame_tmid.nc": frame_tmid,
        "frame_t1.nc": frame_t1,
    }

    saved_paths = []

    for final_name, upload_file in save_map.items():
        destination = LATEST_UPLOAD_DIR / final_name
        save_upload_file(upload_file, destination)
        saved_paths.append(destination)

    file_infos = [inspect_netcdf_file(path) for path in saved_paths]
    validate_same_shape(file_infos)

    return {
        "status": "success",
        "message": "Satellite triplet uploaded successfully.",
        "saved_folder": str(LATEST_UPLOAD_DIR),
        "files": file_infos,
        "next_step": "Run processing pipeline using uploaded_triplets/latest.",
    }


@app.get("/api/latest-upload")
def latest_upload_status():
    expected_files = [
        LATEST_UPLOAD_DIR / "frame_t0.nc",
        LATEST_UPLOAD_DIR / "frame_tmid.nc",
        LATEST_UPLOAD_DIR / "frame_t1.nc",
    ]

    if not all(path.exists() for path in expected_files):
        return {
            "status": "empty",
            "message": "No complete uploaded triplet found.",
            "folder": str(LATEST_UPLOAD_DIR),
        }

    file_infos = [inspect_netcdf_file(path) for path in expected_files]

    return {
        "status": "available",
        "message": "Latest uploaded triplet is available.",
        "folder": str(LATEST_UPLOAD_DIR),
        "files": file_infos,
    }


import threading
from src.process_uploaded_triplet_512 import process_uploaded_triplet_512


PROCESSING_LOCK = threading.Lock()


@app.post("/api/process-uploaded-triplet")
def process_uploaded_triplet_endpoint():
    if not PROCESSING_LOCK.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Processing is already running.",
                "suggestion": "Please wait for the current processing job to finish before starting another one.",
            },
        )

    try:
        result = process_uploaded_triplet_512()
        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail={
                "message": "Uploaded triplet processing failed.",
                "error": str(error),
            },
        )

    finally:
        PROCESSING_LOCK.release()

# Serve dashboard result images and exported files
RESULTS_DIR = PROJECT_ROOT / "ui" / "public" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

if not any(getattr(route, "path", None) == "/results" for route in app.routes):
    app.mount("/results", StaticFiles(directory=str(RESULTS_DIR)), name="results")

