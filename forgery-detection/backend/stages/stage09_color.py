from __future__ import annotations

import cv2
import numpy as np


def run(image: np.ndarray, context: dict) -> dict:
    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    h_channel, _, v_channel = cv2.split(hsv)
    block_size = 20
    brightness = []
    hue_values = []
    coords = []
    for y in range(0, v_channel.shape[0] - block_size + 1, block_size):
        for x in range(0, v_channel.shape[1] - block_size + 1, block_size):
            brightness.append(float(np.mean(v_channel[y : y + block_size, x : x + block_size])))
            hue_values.append(float(np.mean(h_channel[y : y + block_size, x : x + block_size])))
            coords.append((x, y))
    b_arr = np.array(brightness, dtype=np.float32)
    h_arr = np.array(hue_values, dtype=np.float32)
    b_med = float(np.median(b_arr))
    h_med = float(np.median(h_arr))
    mask = np.zeros_like(v_channel, dtype=np.uint8)
    for (x, y), b_val, h_val in zip(coords, brightness, hue_values):
        brightness_delta = abs(b_val - b_med) / max(b_med, 1)
        hue_delta = abs(h_val - h_med)
        if brightness_delta > 0.3 or hue_delta > 20:
            mask[y : y + block_size, x : x + block_size] = 255
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    regions = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w * h < 400:
            continue
        regions.append({"x": x, "y": y, "w": w, "h": h, "label": "Color/Illumination Inconsistency"})
    flagged = bool(regions)
    confidence = min(0.85, 0.25 + len(regions) * 0.03) if flagged else 0.0
    return {
        "stage": "Color & Illumination Analysis",
        "flagged": flagged,
        "confidence": confidence,
        "tamper_type": "Color or illumination anomaly" if flagged else "No anomaly detected",
        "regions": regions[:25],
        "details": f"Brightness baseline={b_med:.2f}, hue baseline={h_med:.2f}, flagged={len(regions)}",
    }
