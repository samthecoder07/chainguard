from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from batch_jobs import append_failure, append_result, update_job
from pipeline import STAGE_RUNNERS, finalize_analysis, load_saved_image, save_normalized_image
from preprocessing.normalizer import normalize_document
from stages.stage04_image_hash import build_hash_registry, compute_region_hashes, run_from_hashes


NON_HASH_STAGE_RUNNERS = [(stage_key, runner) for stage_key, runner in STAGE_RUNNERS if stage_key != "stage_4_image_hashing"]


def run_uploaded_batch_job(job_id: str, saved_files: list[Path], work_dir: Path) -> None:
    total_files = len(saved_files)
    print(f"[batch-job] {job_id} starting uploaded batch with {total_files} files", flush=True)
    update_job(job_id, status="processing", phase="preprocessing")

    prepared = []
    for index, path in enumerate(saved_files, start=1):
        try:
            normalized = normalize_document(path)
            stage_results = {}
            context = {
                "file_path": str(normalized.file_path),
                "filename": normalized.filename,
                "extension": normalized.extension,
                "dpi": 300,
                "hash_registry": {},
            }
            for stage_key, runner in NON_HASH_STAGE_RUNNERS:
                stage_results[stage_key] = runner(normalized.normalized_page, context)
            prepared.append(
                {
                    "filename": path.name,
                    "path": str(path),
                    "normalized_image_path": save_normalized_image(
                        normalized.normalized_page,
                        work_dir / f"{index:05d}_{path.stem}_normalized.png",
                    ),
                    "stage_results": stage_results,
                    "region_hashes": compute_region_hashes(normalized.normalized_page),
                }
            )
            if index == 1 or index % 25 == 0 or index == total_files:
                print(f"[batch-job] {job_id} pre-hash {index}/{total_files}: {path.name}", flush=True)
        except Exception as exc:  # noqa: BLE001
            append_failure(job_id, {"filename": path.name, "error": str(exc)})
            print(f"[batch-job] {job_id} pre-hash failed for {path.name}: {exc}", flush=True)

    hash_registry = build_hash_registry(prepared)
    update_job(job_id, phase="analysis")

    processed = 0
    for item in prepared:
        update_job(job_id, current_file=item["filename"])
        try:
            hash_stage = run_from_hashes(
                item["region_hashes"],
                {"hash_registry": hash_registry, "filename": item["filename"]},
            )
            stage_results = {
                "stage_1_ai_generated": item["stage_results"]["stage_1_ai_generated"],
                "stage_2_partial_ai": item["stage_results"]["stage_2_partial_ai"],
                "stage_3_edge_boundary": item["stage_results"]["stage_3_edge_boundary"],
                "stage_4_image_hashing": hash_stage,
                "stage_5_layout": item["stage_results"]["stage_5_layout"],
                "stage_6_ocr_font": item["stage_results"]["stage_6_ocr_font"],
                "stage_7_noise": item["stage_results"]["stage_7_noise"],
                "stage_8_ela": item["stage_results"]["stage_8_ela"],
                "stage_9_color": item["stage_results"]["stage_9_color"],
                "stage_10_metadata": item["stage_results"]["stage_10_metadata"],
            }
            result = finalize_analysis(
                item["filename"],
                stage_results,
                load_saved_image(item["normalized_image_path"]),
                persist=True,
            )
            append_result(job_id, result)
        except Exception as exc:  # noqa: BLE001
            append_failure(job_id, {"filename": item["filename"], "error": str(exc)})
            print(f"[batch-job] {job_id} analysis failed for {item['filename']}: {exc}", flush=True)
        processed += 1
        update_job(
            job_id,
            processed_files=processed,
            remaining_files=max(total_files - processed, 0),
        )
        if processed == 1 or processed % 10 == 0 or processed == total_files:
            print(f"[batch-job] {job_id} analysis {processed}/{total_files}: {item['filename']}", flush=True)

    update_job(
        job_id,
        status="completed",
        phase="completed",
        current_file=None,
        completed_at=datetime.utcnow().isoformat(),
    )
    print(f"[batch-job] {job_id} completed uploaded batch", flush=True)
    shutil.rmtree(work_dir, ignore_errors=True)
