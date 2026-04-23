from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

import cv2
import fitz
import numpy as np
from PIL import Image


SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


@dataclass
class NormalizedDocument:
    file_path: Path
    filename: str
    pages: List[Image.Image]
    normalized_pages: List[np.ndarray]
    original_page: np.ndarray
    normalized_page: np.ndarray
    channels: dict[str, np.ndarray]
    extension: str


def convert_pdf_to_images(file_path: str | Path) -> List[Image.Image]:
    doc = fitz.open(str(file_path))
    images: List[Image.Image] = []
    try:
        for page in doc:
            pix = page.get_pixmap(dpi=300, alpha=False)
            image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            images.append(image)
    finally:
        doc.close()
    return images


def _order_points(points: np.ndarray) -> np.ndarray:
    rect = np.zeros((4, 2), dtype="float32")
    s = points.sum(axis=1)
    rect[0] = points[np.argmin(s)]
    rect[2] = points[np.argmax(s)]
    diff = np.diff(points, axis=1)
    rect[1] = points[np.argmin(diff)]
    rect[3] = points[np.argmax(diff)]
    return rect


def correct_perspective(image: np.ndarray) -> np.ndarray:
    resized = image.copy()
    ratio = image.shape[0] / 800.0 if image.shape[0] > 800 else 1.0
    if ratio != 1.0:
        resized = cv2.resize(image, (int(image.shape[1] / ratio), 800))
    gray = cv2.cvtColor(resized, cv2.COLOR_RGB2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]
    for contour in contours:
        peri = cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, 0.02 * peri, True)
        if len(approx) == 4:
            pts = approx.reshape(4, 2).astype("float32") * ratio
            rect = _order_points(pts)
            width_a = np.linalg.norm(rect[2] - rect[3])
            width_b = np.linalg.norm(rect[1] - rect[0])
            height_a = np.linalg.norm(rect[1] - rect[2])
            height_b = np.linalg.norm(rect[0] - rect[3])
            max_width = int(max(width_a, width_b))
            max_height = int(max(height_a, height_b))
            if max_width < 10 or max_height < 10:
                break
            dst = np.array(
                [
                    [0, 0],
                    [max_width - 1, 0],
                    [max_width - 1, max_height - 1],
                    [0, max_height - 1],
                ],
                dtype="float32",
            )
            matrix = cv2.getPerspectiveTransform(rect, dst)
            return cv2.warpPerspective(image, matrix, (max_width, max_height))
    return image


def normalize_lighting(image: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_channel = clahe.apply(l_channel)
    merged = cv2.merge((l_channel, a_channel, b_channel))
    return cv2.cvtColor(merged, cv2.COLOR_LAB2RGB)


def deskew_image(image: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLines(edges, 1, np.pi / 180, 160)
    if lines is None:
        return image
    angles = []
    for line in lines[:80]:
        theta = line[0][1]
        angle = (theta * 180 / np.pi) - 90
        if -20 <= angle <= 20:
            angles.append(angle)
    if not angles:
        return image
    angle = float(np.median(angles))
    height, width = image.shape[:2]
    center = (width / 2, height / 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(
        image,
        matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )


def resize_normalize(image: np.ndarray) -> np.ndarray:
    pil_image = Image.fromarray(image)
    pil_image = pil_image.resize((2480, 3508), Image.Resampling.LANCZOS)
    return np.array(pil_image)


def extract_channels(image: np.ndarray) -> dict[str, np.ndarray]:
    bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    blue, green, red = cv2.split(bgr)
    return {"red": red, "green": green, "blue": blue}


def _load_images(file_path: Path) -> List[Image.Image]:
    if file_path.suffix.lower() == ".pdf":
        return convert_pdf_to_images(file_path)
    image = Image.open(file_path).convert("RGB")
    return [image]


def normalize_document(file_path: str | Path) -> NormalizedDocument:
    path = Path(file_path)
    pages = _load_images(path)
    normalized_pages: List[np.ndarray] = []
    for page in pages:
        np_page = np.array(page)
        normalized = correct_perspective(np_page)
        normalized = normalize_lighting(normalized)
        normalized = deskew_image(normalized)
        normalized = resize_normalize(normalized)
        normalized_pages.append(normalized)
    original_page = np.array(pages[0])
    normalized_page = normalized_pages[0]
    return NormalizedDocument(
        file_path=path,
        filename=path.name,
        pages=pages,
        normalized_pages=normalized_pages,
        original_page=original_page,
        normalized_page=normalized_page,
        channels=extract_channels(normalized_page),
        extension=path.suffix.lower(),
    )
