from __future__ import annotations

import cv2
import numpy as np


def run(image: np.ndarray, context: dict) -> dict:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 75, 200)
    contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    regions = []
    height, width = gray.shape
    for contour in contours:
        peri = cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, 0.03 * peri, True)
        if len(approx) != 4:
            continue
        x, y, w, h = cv2.boundingRect(approx)
        area_ratio = (w * h) / float(width * height)
        if area_ratio < 0.001 or area_ratio > 0.2:
            continue
        if w < 40 or h < 20:
            continue
        roi = gray[y : y + h, x : x + w]
        gradient = float(np.mean(cv2.Sobel(roi, cv2.CV_64F, 1, 1, ksize=3)))
        if abs(gradient) > 8 or (w / max(h, 1)) > 8 or (h / max(w, 1)) > 8:
            regions.append({"x": x, "y": y, "w": w, "h": h, "label": "Possible Pasted Region"})
    flagged = bool(regions)
    confidence = min(0.9, 0.3 + len(regions) * 0.05) if flagged else 0.0
    return {
        "stage": "Edge & Boundary Detection",
        "flagged": flagged,
        "confidence": confidence,
        "tamper_type": "Pasted boundary anomalies" if flagged else "No anomaly detected",
        "regions": regions[:20],
        "details": f"Detected {len(regions)} suspicious rectangular contours",
    }
