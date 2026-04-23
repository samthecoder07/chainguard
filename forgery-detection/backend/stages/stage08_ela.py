from __future__ import annotations

from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageChops


def run(image: np.ndarray, context: dict) -> dict:
    pil_image = Image.fromarray(image)
    buffer = BytesIO()
    pil_image.save(buffer, format="JPEG", quality=90)
    buffer.seek(0)
    recompressed = Image.open(buffer).convert("RGB")
    diff = ImageChops.difference(pil_image, recompressed)
    diff_np = np.array(diff, dtype=np.float32) * 10.0
    diff_np = np.clip(diff_np, 0, 255).astype(np.uint8)
    gray = cv2.cvtColor(diff_np, cv2.COLOR_RGB2GRAY)
    _, thresh = cv2.threshold(gray, 25, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    regions = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w * h < 600:
            continue
        regions.append({"x": x, "y": y, "w": w, "h": h, "label": "ELA Anomaly Detected"})
    flagged = bool(regions)
    confidence = min(0.95, 0.35 + len(regions) * 0.04) if flagged else 0.0
    return {
        "stage": "Error Level Analysis",
        "flagged": flagged,
        "confidence": confidence,
        "tamper_type": "ELA anomaly" if flagged else "No anomaly detected",
        "regions": regions[:30],
        "details": f"Thresholded ELA heatmap yielded {len(regions)} suspicious regions",
    }
