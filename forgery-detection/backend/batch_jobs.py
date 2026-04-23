from __future__ import annotations

from datetime import datetime
from threading import Lock
from typing import Any
from uuid import uuid4


_LOCK = Lock()
_JOBS: dict[str, dict[str, Any]] = {}


def create_job(total_files: int) -> dict[str, Any]:
    job_id = str(uuid4())
    job = {
        "id": job_id,
        "status": "queued",
        "phase": "queued",
        "total_files": total_files,
        "processed_files": 0,
        "remaining_files": total_files,
        "failed_files": 0,
        "current_file": None,
        "results": [],
        "failures": [],
        "created_at": datetime.utcnow().isoformat(),
        "completed_at": None,
    }
    with _LOCK:
        _JOBS[job_id] = job
    return job.copy()


def get_job(job_id: str) -> dict[str, Any] | None:
    with _LOCK:
        job = _JOBS.get(job_id)
        return None if job is None else job.copy()


def update_job(job_id: str, **updates: Any) -> dict[str, Any] | None:
    with _LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return None
        job.update(updates)
        return job.copy()


def append_result(job_id: str, result: dict[str, Any]) -> dict[str, Any] | None:
    with _LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return None
        job["results"].append(result)
        return job.copy()


def append_failure(job_id: str, failure: dict[str, Any]) -> dict[str, Any] | None:
    with _LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return None
        job["failures"].append(failure)
        job["failed_files"] = len(job["failures"])
        return job.copy()
