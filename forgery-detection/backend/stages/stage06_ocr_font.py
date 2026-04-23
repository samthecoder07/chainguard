from __future__ import annotations

import cv2
import numpy as np
import pytesseract

from ocr_config import configure_tesseract


def _stroke_width(region: np.ndarray) -> float:
    gray = cv2.cvtColor(region, cv2.COLOR_RGB2GRAY)
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    distance = cv2.distanceTransform(thresh, cv2.DIST_L2, 3)
    values = distance[distance > 0]
    return float(values.mean() * 2) if values.size else 0.0


def run(image: np.ndarray, context: dict) -> dict:
    configure_tesseract()
    data = pytesseract.image_to_data(image, config="--psm 6", output_type=pytesseract.Output.DICT)
    metrics = []
    for i, text in enumerate(data["text"]):
        if not text.strip():
            continue
        x, y, w, h = (int(data["left"][i]), int(data["top"][i]), int(data["width"][i]), int(data["height"][i]))
        roi = image[y : y + h, x : x + w]
        if roi.size == 0:
            continue
        metrics.append(
            {
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "stroke": _stroke_width(roi),
                "height": h,
                "spacing": w / max(len(text.strip()), 1),
            }
        )
    if not metrics:
        return {
            "stage": "OCR + Font Analysis",
            "flagged": False,
            "confidence": 0.0,
            "tamper_type": "No anomaly detected",
            "regions": [],
            "details": "No OCR word boxes found",
        }
    stroke_values = np.array([m["stroke"] for m in metrics], dtype=np.float32)
    height_values = np.array([m["height"] for m in metrics], dtype=np.float32)
    spacing_values = np.array([m["spacing"] for m in metrics], dtype=np.float32)
    stroke_med, stroke_std = float(np.median(stroke_values)), float(np.std(stroke_values) or 1.0)
    height_med, height_std = float(np.median(height_values)), float(np.std(height_values) or 1.0)
    spacing_med, spacing_std = float(np.median(spacing_values)), float(np.std(spacing_values) or 1.0)
    regions = []
    for metric in metrics:
        label = None
        if abs(metric["stroke"] - stroke_med) > 2 * stroke_std or abs(metric["height"] - height_med) > 2 * height_std:
            label = "Font Inconsistency"
        elif abs(metric["spacing"] - spacing_med) > 2 * spacing_std:
            label = "Irregular Spacing"
        if label:
            regions.append({k: metric[k] for k in ("x", "y", "w", "h")} | {"label": label})
    flagged = bool(regions)
    confidence = min(0.92, 0.3 + len(regions) * 0.02) if flagged else 0.0
    return {
        "stage": "OCR + Font Analysis",
        "flagged": flagged,
        "confidence": confidence,
        "tamper_type": "Font mismatch or spacing irregularity" if flagged else "No anomaly detected",
        "regions": regions[:40],
        "details": f"Stroke baseline={stroke_med:.2f}, height baseline={height_med:.2f}, spacing baseline={spacing_med:.2f}, flagged={len(regions)}",
    }
