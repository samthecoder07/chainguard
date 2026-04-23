from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from preprocessing.normalizer import NormalizedDocument, normalize_document
from reporting.report_generator import generate_report
from scoring.risk_scorer import calculate_risk_score
from stages import (
    stage01_ai_generated,
    stage02_partial_ai,
    stage03_edge_boundary,
    stage04_image_hash,
    stage05_layout,
    stage06_ocr_font,
    stage07_noise,
    stage08_ela,
    stage09_color,
    stage10_metadata,
)


RESULTS_DIR = Path(__file__).resolve().parent / "storage" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


STAGE_RUNNERS = [
    ("stage_1_ai_generated", stage01_ai_generated.run),
    ("stage_2_partial_ai", stage02_partial_ai.run),
    ("stage_3_edge_boundary", stage03_edge_boundary.run),
    ("stage_4_image_hashing", stage04_image_hash.run),
    ("stage_5_layout", stage05_layout.run),
    ("stage_6_ocr_font", stage06_ocr_font.run),
    ("stage_7_noise", stage07_noise.run),
    ("stage_8_ela", stage08_ela.run),
    ("stage_9_color", stage09_color.run),
    ("stage_10_metadata", stage10_metadata.run),
]


def build_context(normalized: NormalizedDocument, hash_registry: dict | None = None) -> dict:
    return {
        "file_path": str(normalized.file_path),
        "filename": normalized.filename,
        "extension": normalized.extension,
        "dpi": 300,
        "hash_registry": hash_registry or {},
    }


def run_stage_pipeline(
    normalized: NormalizedDocument,
    hash_registry: dict | None = None,
    precomputed_stage_results: dict[str, dict] | None = None,
) -> dict[str, dict]:
    context = build_context(normalized, hash_registry=hash_registry)
    stage_results: dict[str, dict] = {}
    precomputed_stage_results = precomputed_stage_results or {}
    for stage_key, runner in STAGE_RUNNERS:
        if stage_key in precomputed_stage_results:
            result = precomputed_stage_results[stage_key]
        else:
            result = runner(normalized.normalized_page, context)
        stage_results[stage_key] = result
        if stage_key == "stage_4_image_hashing":
            context["current_region_hashes"] = result.get("region_hashes", [])
    return stage_results


def draw_bounding_boxes(image, boxes: list[dict], output_path: Path) -> str:
    canvas = image.copy()
    palette = [
        (220, 53, 69),
        (255, 159, 67),
        (0, 123, 255),
        (40, 167, 69),
        (111, 66, 193),
    ]
    for index, box in enumerate(boxes):
        color = palette[index % len(palette)]
        x, y, w, h = box["x"], box["y"], box["w"], box["h"]
        cv2.rectangle(canvas, (x, y), (x + w, y + h), color, 3)
        cv2.putText(canvas, box["label"], (x, max(20, y - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv2.LINE_AA)
    cv2.imwrite(str(output_path), cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR))
    return str(output_path)


def save_normalized_image(image: np.ndarray, output_path: str | Path) -> str:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output), cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
    return str(output)


def load_saved_image(image_path: str | Path) -> np.ndarray:
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(f"Saved image could not be loaded: {image_path}")
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def finalize_analysis(
    filename: str,
    stage_results: dict[str, dict],
    image: np.ndarray,
    persist: bool = True,
) -> dict:
    doc_id = str(uuid.uuid4())
    risk = calculate_risk_score(stage_results)
    verdict = "ORIGINAL" if risk["risk_score"] == "LOW" else "DUPLICATE / TAMPERED"
    boxes = []
    for stage_index, (stage_key, result) in enumerate(stage_results.items(), start=1):
        for region in result.get("regions", []):
            boxes.append({**region, "stage": stage_index, "stage_key": stage_key})
    annotated_path = RESULTS_DIR / f"{doc_id}_annotated.jpg"
    report_path = RESULTS_DIR / f"{doc_id}_report.pdf"
    draw_bounding_boxes(image, boxes, annotated_path)
    result = {
        "id": doc_id,
        "filename": filename,
        "timestamp": datetime.utcnow().replace(microsecond=0).isoformat(),
        "risk_score": risk["risk_score"],
        "verdict": verdict,
        "confidence": risk["confidence"],
        "color": risk["color"],
        "flagged_stages": risk["flagged_stages"],
        "stages": stage_results,
        "bounding_boxes": boxes,
        "annotated_image_path": f"/storage/results/{annotated_path.name}",
    }
    result["report_path"] = generate_report(result, report_path)
    if persist:
        json_path = RESULTS_DIR / f"{doc_id}.json"
        with open(json_path, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2)
        result["result_path"] = str(json_path)
    return result


def analyze_document(
    file_path: str | Path,
    hash_registry: dict | None = None,
    persist: bool = True,
    normalized: NormalizedDocument | None = None,
    precomputed_stage_results: dict[str, dict] | None = None,
) -> dict:
    normalized_document = normalized or normalize_document(file_path)
    stage_results = run_stage_pipeline(
        normalized_document,
        hash_registry=hash_registry,
        precomputed_stage_results=precomputed_stage_results,
    )
    return finalize_analysis(
        normalized_document.filename,
        stage_results,
        normalized_document.normalized_page,
        persist=persist,
    )
