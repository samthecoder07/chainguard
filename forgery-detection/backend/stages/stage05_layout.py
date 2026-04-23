from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pdfplumber
import pytesseract

from ocr_config import configure_tesseract


def _pdf_layout(file_path: Path) -> list[dict]:
    regions = []
    with pdfplumber.open(str(file_path)) as pdf:
        for page in pdf.pages:
            for word in page.extract_words():
                regions.append(
                    {
                        "x": int(word["x0"]),
                        "y": int(word["top"]),
                        "w": int(word["x1"] - word["x0"]),
                        "h": int(word["bottom"] - word["top"]),
                    }
                )
    return regions


def _image_layout(image: np.ndarray) -> list[dict]:
    configure_tesseract()
    data = pytesseract.image_to_data(image, config="--psm 3", output_type=pytesseract.Output.DICT)
    regions = []
    for i, text in enumerate(data["text"]):
        if not text.strip():
            continue
        regions.append(
            {
                "x": int(data["left"][i]),
                "y": int(data["top"][i]),
                "w": int(data["width"][i]),
                "h": int(data["height"][i]),
            }
        )
    return regions


def run(image: np.ndarray, context: dict) -> dict:
    file_path = Path(context["file_path"])
    boxes = _pdf_layout(file_path) if file_path.suffix.lower() == ".pdf" else _image_layout(image)
    if not boxes:
        return {
            "stage": "Structural Layout Analysis",
            "flagged": False,
            "confidence": 0.0,
            "tamper_type": "No anomaly detected",
            "regions": [],
            "details": "No text boxes detected for layout analysis",
        }
    lefts = np.array([box["x"] for box in boxes], dtype=np.float32)
    baseline = float(np.median(lefts))
    regions = []
    for box in boxes:
        if abs(box["x"] - baseline) > 15 and box["w"] > 30 and box["h"] > 10:
            regions.append({**box, "label": "Layout Inconsistency Detected"})
    lines = cv2.HoughLinesP(cv2.Canny(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), 50, 150), 1, np.pi / 180, 80, minLineLength=120, maxLineGap=20)
    if lines is not None and len(lines) > 200:
        confidence_bonus = 0.1
    else:
        confidence_bonus = 0.0
    flagged = bool(regions)
    confidence = min(0.9, 0.25 + len(regions) * 0.01 + confidence_bonus) if flagged else 0.0
    return {
        "stage": "Structural Layout Analysis",
        "flagged": flagged,
        "confidence": confidence,
        "tamper_type": "Layout inconsistency" if flagged else "No anomaly detected",
        "regions": regions[:30],
        "details": f"Detected {len(boxes)} text boxes; baseline left margin={baseline:.1f}; flagged={len(regions)}",
    }
