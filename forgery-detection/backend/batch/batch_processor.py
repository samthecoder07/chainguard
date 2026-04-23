from __future__ import annotations

import json
from pathlib import Path

from pipeline import RESULTS_DIR, STAGE_RUNNERS, finalize_analysis, load_saved_image, save_normalized_image
from stages.stage04_image_hash import build_hash_registry, compute_region_hashes, run_from_hashes


DATASET_DIR = Path(__file__).resolve().parents[2] / "dataset"
SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
NON_HASH_STAGE_RUNNERS = [(stage_key, runner) for stage_key, runner in STAGE_RUNNERS if stage_key != "stage_4_image_hashing"]


def _dataset_files(dataset_dir: Path = DATASET_DIR) -> list[Path]:
    return sorted(path for path in dataset_dir.rglob("*") if path.suffix.lower() in SUPPORTED_EXTENSIONS)


def run_batch(dataset_dir: Path = DATASET_DIR) -> dict:
    files = _dataset_files(dataset_dir)
    print(f"[batch] starting dataset batch with {len(files)} files from {dataset_dir}", flush=True)
    scratch_dir = RESULTS_DIR / "_batch_normalized_cache"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    prepared = []
    failures = []
    results = []
    try:
        for index, path in enumerate(files, start=1):
            try:
                from preprocessing.normalizer import normalize_document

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
                            scratch_dir / f"{index:05d}_{path.stem}_normalized.png",
                        ),
                        "stage_results": stage_results,
                        "region_hashes": compute_region_hashes(normalized.normalized_page),
                    }
                )
                if index == 1 or index % 25 == 0 or index == len(files):
                    print(f"[batch] pre-hash pass {index}/{len(files)}: {path.name}", flush=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[batch] pre-hash failed for {path.name}: {exc}", flush=True)
                failures.append({"filename": path.name, "error": str(exc)})
        hash_registry = build_hash_registry(prepared)
        print(f"[batch] built hash registry with {len(hash_registry)} unique candidate hashes", flush=True)
        for index, item in enumerate(prepared, start=1):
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
                results.append(
                    finalize_analysis(
                        item["filename"],
                        stage_results,
                        load_saved_image(item["normalized_image_path"]),
                        persist=True,
                    )
                )
                if index == 1 or index % 10 == 0 or index == len(prepared):
                    print(f"[batch] analysis pass {index}/{len(prepared)}: {item['filename']}", flush=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[batch] analysis failed for {item['filename']}: {exc}", flush=True)
                failures.append({"filename": item["filename"], "error": str(exc)})
    finally:
        import shutil

        shutil.rmtree(scratch_dir, ignore_errors=True)
    results.sort(key=lambda item: item["confidence"], reverse=True)
    summary = {"total_files": len(files), "processed": len(results), "failed": failures, "results": results}
    with open(RESULTS_DIR / "batch_summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    print(
        f"[batch] completed dataset batch: processed={len(results)} failed={len(failures)} summary={RESULTS_DIR / 'batch_summary.json'}",
        flush=True,
    )
    return summary
