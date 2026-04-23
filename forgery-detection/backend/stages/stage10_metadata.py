from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import exifread
import fitz


EDITORS = ("photoshop", "gimp", "canva", "paint")


def _parse_date(raw: str | None) -> datetime | None:
    if not raw:
        return None
    value = raw.replace("D:", "").replace("'", "")
    for fmt in ("%Y%m%d%H%M%S%z", "%Y:%m:%d %H:%M:%S", "%Y%m%d%H%M%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def _normalize_date(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def run(image, context: dict) -> dict:
    file_path = Path(context["file_path"])
    findings = []
    metadata = {}
    if file_path.suffix.lower() == ".pdf":
        doc = fitz.open(str(file_path))
        try:
            metadata = doc.metadata or {}
        finally:
            doc.close()
        creator = (metadata.get("creator") or "") + " " + (metadata.get("producer") or "")
        created = _parse_date(metadata.get("creationDate"))
        modified = _parse_date(metadata.get("modDate"))
        author = metadata.get("author") or ""
    else:
        with open(file_path, "rb") as handle:
            tags = exifread.process_file(handle, details=False)
        metadata = {str(k): str(v) for k, v in tags.items()}
        creator = metadata.get("Image Software", "")
        created = _parse_date(metadata.get("EXIF DateTimeOriginal"))
        modified = _parse_date(metadata.get("EXIF DateTimeDigitized"))
        author = metadata.get("Image Artist", "")

    created = _normalize_date(created)
    modified = _normalize_date(modified)

    if any(editor in creator.lower() for editor in EDITORS):
        findings.append("Image editor software found in metadata")
    if created and modified and modified < created:
        findings.append("Modification date precedes creation date")
    if not author and not creator.strip():
        findings.append("Author and creator fields are empty")
    if created and modified and creator and (modified - created).days > 1 and any(editor in creator.lower() for editor in EDITORS):
        findings.append("Edited more than one day after creation with image editor")

    flagged = bool(findings)
    confidence = min(0.9, 0.3 + len(findings) * 0.15) if flagged else 0.0
    return {
        "stage": "Metadata Forensics",
        "flagged": flagged,
        "confidence": confidence,
        "tamper_type": f"Metadata Anomaly: {findings[0]}" if flagged else "No anomaly detected",
        "regions": [],
        "details": "; ".join(findings) if findings else "No metadata anomaly detected",
        "metadata": metadata,
    }
