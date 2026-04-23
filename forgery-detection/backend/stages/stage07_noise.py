from __future__ import annotations

import cv2
import numpy as np
from scipy import stats


def run(image: np.ndarray, context: dict) -> dict:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    block_size = 30
    values = []
    coords = []
    for y in range(0, gray.shape[0] - block_size + 1, block_size):
        for x in range(0, gray.shape[1] - block_size + 1, block_size):
            block = gray[y : y + block_size, x : x + block_size]
            values.append(float(cv2.Laplacian(block, cv2.CV_64F).var()))
            coords.append((x, y))
    arr = np.array(values, dtype=np.float32)
    z_scores = np.abs(stats.zscore(arr, nan_policy="omit"))
    mask = np.zeros_like(gray, dtype=np.uint8)
    for (x, y), score in zip(coords, z_scores):
        if np.isnan(score):
            continue
        if score > 2.5:
            mask[y : y + block_size, x : x + block_size] = 255
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    regions = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w * h < 1200:
            continue
        regions.append({"x": x, "y": y, "w": w, "h": h, "label": "Noise Inconsistency - Possible Splice"})
    flagged = bool(regions)
    confidence = min(0.9, 0.28 + len(regions) * 0.05) if flagged else 0.0
    return {
        "stage": "Noise Pattern Analysis",
        "flagged": flagged,
        "confidence": confidence,
        "tamper_type": "Noise inconsistency" if flagged else "No anomaly detected",
        "regions": regions[:20],
        "details": f"Computed {len(values)} noise blocks; anomalous groups={len(regions)}",
    }
