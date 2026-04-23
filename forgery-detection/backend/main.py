from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from batch_jobs import create_job, get_job
from batch_runtime import run_uploaded_batch_job
from pipeline import RESULTS_DIR, analyze_document
from stages.stage04_image_hash import build_hash_registry


BASE_DIR = Path(__file__).resolve().parent
TEMP_DIR = BASE_DIR / "storage" / "temp"
TEMP_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Document Forgery & DeepFake Detection System")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/storage/results", StaticFiles(directory=RESULTS_DIR), name="results")


def _save_upload(file: UploadFile) -> Path:
    destination = TEMP_DIR / file.filename
    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return destination


def _load_result(result_id: str) -> dict:
    result_path = RESULTS_DIR / f"{result_id}.json"
    if not result_path.exists():
        raise HTTPException(status_code=404, detail="Result not found")
    with result_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


@app.get("/health")
def health() -> dict:
    return {"status": "OK"}


@app.post("/upload")
async def upload(file: UploadFile = File(...)) -> dict:
    saved_file = _save_upload(file)
    try:
        result = analyze_document(saved_file, hash_registry=build_hash_registry([]), persist=True)
        return result
    finally:
        saved_file.unlink(missing_ok=True)


@app.post("/batch")
async def batch(background_tasks: BackgroundTasks, files: list[UploadFile] = File(...)) -> dict:
    if not files:
        raise HTTPException(status_code=400, detail="No files were uploaded for batch analysis")
    job = create_job(len(files))
    job_dir = TEMP_DIR / f"batch_{job['id']}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{uuid4().hex[:6]}"
    job_dir.mkdir(parents=True, exist_ok=True)
    saved_files = []
    for file in files:
        destination = job_dir / file.filename
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        saved_files.append(destination)
    print(f"[api] received uploaded batch request {job['id']} with {len(saved_files)} files", flush=True)
    background_tasks.add_task(run_uploaded_batch_job, job["id"], saved_files, job_dir)
    return job


@app.get("/batch/{job_id}")
def get_batch_job(job_id: str) -> dict:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Batch job not found")
    return job


@app.get("/results/{result_id}")
def get_result(result_id: str) -> dict:
    return _load_result(result_id)


@app.get("/report/{result_id}")
def get_report(result_id: str):
    result = _load_result(result_id)
    report_path = Path(result["report_path"])
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(report_path, media_type="application/pdf", filename=report_path.name)

