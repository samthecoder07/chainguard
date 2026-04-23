from __future__ import annotations

from collections import defaultdict

import cv2
import imagehash
import numpy as np
from PIL import Image


def extract_candidate_regions(image: np.ndarray) -> list[dict]:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    regions = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        area = w * h
        aspect = w / max(h, 1)
        if 800 <= area <= 120000 and 0.5 <= aspect <= 8:
            regions.append({"x": x, "y": y, "w": w, "h": h})
    return regions[:40]


def compute_region_hashes(image: np.ndarray) -> list[dict]:
    hashes = []
    for region in extract_candidate_regions(image):
        x, y, w, h = region["x"], region["y"], region["w"], region["h"]
        roi = image[y : y + h, x : x + w]
        if roi.size == 0:
            continue
        phash = str(imagehash.phash(Image.fromarray(roi)))
        hashes.append({**region, "hash": phash})
    return hashes


def build_hash_registry(entries: list[dict]) -> dict[str, list[dict]]:
    registry: dict[str, list[dict]] = defaultdict(list)
    for entry in entries:
        for hashed in entry.get("region_hashes", []):
            registry[hashed["hash"]].append(
                {
                    "filename": entry["filename"],
                    "region": {k: hashed[k] for k in ("x", "y", "w", "h")},
                }
            )
    return registry


def run_from_hashes(region_hashes: list[dict], context: dict) -> dict:
    registry = context.get("hash_registry", {})
    filename = context.get("filename")
    regions = []
    for item in region_hashes:
        matches = registry.get(item["hash"], [])
        external_matches = [match for match in matches if match["filename"] != filename]
        if external_matches:
            regions.append(
                {
                    "x": item["x"],
                    "y": item["y"],
                    "w": item["w"],
                    "h": item["h"],
                    "label": "Duplicate Signature/Seal",
                }
            )
    flagged = bool(regions)
    confidence = min(0.95, 0.45 + len(regions) * 0.08) if flagged else 0.0
    return {
        "stage": "Image Hashing",
        "flagged": flagged,
        "confidence": confidence,
        "tamper_type": "Duplicate signature or seal reuse" if flagged else "No anomaly detected",
        "regions": regions[:20],
        "details": f"Computed {len(region_hashes)} candidate perceptual hashes; duplicates found={len(regions)}",
        "region_hashes": region_hashes,
    }


def run(image: np.ndarray, context: dict) -> dict:
    return run_from_hashes(compute_region_hashes(image), context)
