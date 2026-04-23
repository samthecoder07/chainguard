from __future__ import annotations

import cv2
import numpy as np


def run(image: np.ndarray, context: dict) -> dict:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    laplacian_variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    edges = cv2.Canny(gray, 100, 200)
    edge_density = float(np.count_nonzero(edges)) / float(edges.size)
    small = cv2.resize(gray, (512, 512))
    texture_map = cv2.Laplacian(small, cv2.CV_64F)
    texture_uniformity = float(np.std(texture_map))
    dpi = context.get("dpi", 300)
    dpi_consistent = dpi in {300, 600}

    triggers = []
    if laplacian_variance < 50:
        triggers.append("very low document noise")
    if edge_density > 0.12:
        triggers.append("sharper-than-expected text edges")
    if texture_uniformity < 8:
        triggers.append("uniform background texture")
    if dpi_consistent:
        triggers.append("perfect dpi consistency")

    flagged = len(triggers) >= 3
    confidence = min(0.99, max(0.0, len(triggers) / 4))
    regions = []
    if flagged:
        h, w = image.shape[:2]
        regions.append({"x": 0, "y": 0, "w": w, "h": h, "label": "AI Generated Document Suspected"})

    return {
        "stage": "AI-Generated Document Detection",
        "flagged": flagged,
        "confidence": confidence if flagged else 0.0,
        "tamper_type": "AI-generated document indicators" if flagged else "No anomaly detected",
        "regions": regions,
        "details": f"Laplacian variance={laplacian_variance:.2f}, edge density={edge_density:.4f}, texture std={texture_uniformity:.2f}; checks: {', '.join(triggers) if triggers else 'none'}",
    }
