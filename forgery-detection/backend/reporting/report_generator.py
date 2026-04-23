from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas


def generate_report(result: dict, output_path: str | Path) -> str:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    verdict = result.get("verdict") or ("ORIGINAL" if result.get("risk_score") == "LOW" else "DUPLICATE / TAMPERED")
    c = canvas.Canvas(str(output), pagesize=A4)
    width, height = A4
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, height - 50, "Document Forgery & DeepFake Detection System")
    c.setFont("Helvetica", 10)
    c.drawString(40, height - 70, f"Document: {result['filename']}")
    c.drawString(40, height - 85, f"Timestamp: {result['timestamp']}")
    c.drawString(40, height - 100, f"Overall Risk Score: {result['risk_score']} ({result['confidence']:.2%})")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, height - 118, f"Document Verdict: {verdict}")

    annotated_path = result.get("annotated_image_path")
    if annotated_path and Path(annotated_path).exists():
        c.drawImage(str(annotated_path), 40, height - 430, width=6.3 * inch, height=4.7 * inch, preserveAspectRatio=True, mask="auto")

    y = height - 450
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "Per-Stage Findings")
    y -= 20
    c.setFont("Helvetica", 9)
    for stage_key, stage in result["stages"].items():
        if y < 90:
            c.showPage()
            y = height - 60
            c.setFont("Helvetica", 9)
        c.drawString(40, y, stage.get("stage", stage_key))
        c.drawString(250, y, "Yes" if stage.get("flagged") else "No")
        c.drawString(300, y, f"{stage.get('confidence', 0.0):.2f}")
        c.drawString(360, y, stage.get("tamper_type", ""))
        y -= 14

    y -= 8
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "Detected Regions")
    y -= 20
    c.setFont("Helvetica", 9)
    for region in result.get("bounding_boxes", []):
        if y < 70:
            c.showPage()
            y = height - 60
            c.setFont("Helvetica", 9)
        line = f"({region['x']}, {region['y']}, {region['w']}, {region['h']}) - {region['label']} [{region['stage']}]"
        c.drawString(40, y, line[:110])
        y -= 12

    metadata_stage = result["stages"].get("stage_10_metadata")
    if metadata_stage and metadata_stage.get("flagged"):
        y -= 10
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, y, "Metadata Findings")
        y -= 18
        c.setFont("Helvetica", 9)
        c.drawString(40, y, metadata_stage.get("details", "")[:110])

    c.setFillColor(colors.grey)
    c.setFont("Helvetica", 9)
    c.drawString(40, 28, "PS3 Team | 2026-04-22")
    c.save()
    return str(output)
