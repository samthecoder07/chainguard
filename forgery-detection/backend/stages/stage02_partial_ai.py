from __future__ import annotations

import cv2
import numpy as np


def _group_blocks(mask: np.ndarray, block_size: int) -> list[dict]:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    regions = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w * h < (block_size * block_size * 2):
            continue
        regions.append({"x": x, "y": y, "w": w, "h": h, "label": "Partial AI Edit Detected"})
    return regions


def run(image: np.ndarray, context: dict) -> dict:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    block_size = 50
    variances = []
    coords = []
    for y in range(0, gray.shape[0] - block_size + 1, block_size):
        for x in range(0, gray.shape[1] - block_size + 1, block_size):
            block = gray[y : y + block_size, x : x + block_size]
            variances.append(float(cv2.Laplacian(block, cv2.CV_64F).var()))
            coords.append((x, y))
    variances_np = np.array(variances, dtype=np.float32)
    baseline = float(np.median(variances_np))
    std = float(np.std(variances_np) or 1.0)
    threshold = baseline - (3 * std)
    mask = np.zeros_like(gray, dtype=np.uint8)
    for (x, y), variance in zip(coords, variances):
        region = gray[y : y + block_size, x : x + block_size]
        sharpness = float(np.mean(cv2.Canny(region, 100, 200)))
        if variance < threshold and sharpness > 18:
            mask[y : y + block_size, x : x + block_size] = 255
    regions = _group_blocks(mask, block_size)
    flagged = bool(regions)
    confidence = min(0.95, 0.35 + (len(regions) * 0.08)) if flagged else 0.0
    return {
        "stage": "Partial AI Edit Detection",
        "flagged": flagged,
        "confidence": confidence,
        "tamper_type": "Localized AI-edited regions" if flagged else "No anomaly detected",
        "regions": regions,
        "details": f"Median noise baseline={baseline:.2f}, std={std:.2f}, threshold={threshold:.2f}, candidate regions={len(regions)}",
    }
