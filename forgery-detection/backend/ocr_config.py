from __future__ import annotations

from pathlib import Path

import pytesseract


WINDOWS_TESSERACT_PATH = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def configure_tesseract() -> None:
    if WINDOWS_TESSERACT_PATH.exists():
        pytesseract.pytesseract.tesseract_cmd = str(WINDOWS_TESSERACT_PATH)
