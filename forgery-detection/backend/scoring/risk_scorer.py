from __future__ import annotations


STAGE_WEIGHTS = {
    "stage_1_ai_generated": 0.15,
    "stage_2_partial_ai": 0.15,
    "stage_3_edge_boundary": 0.10,
    "stage_4_image_hashing": 0.10,
    "stage_5_layout": 0.10,
    "stage_6_ocr_font": 0.10,
    "stage_7_noise": 0.10,
    "stage_8_ela": 0.10,
    "stage_9_color": 0.05,
    "stage_10_metadata": 0.05,
}


def calculate_risk_score(stage_results: dict[str, dict]) -> dict:
    weighted_score = 0.0
    flagged_stages = []
    for stage_key, weight in STAGE_WEIGHTS.items():
        result = stage_results.get(stage_key, {})
        if result.get("flagged"):
            confidence = float(result.get("confidence", 0.0))
            weighted_score += confidence * weight
            flagged_stages.append(
                {
                    "key": stage_key,
                    "name": result.get("stage", stage_key),
                    "confidence": confidence,
                    "weight": weight,
                }
            )
    if weighted_score >= 0.7:
        risk_level = "HIGH"
        color = "red"
    elif weighted_score >= 0.4:
        risk_level = "MEDIUM"
        color = "orange"
    else:
        risk_level = "LOW"
        color = "green"
    return {
        "risk_score": risk_level,
        "confidence": round(weighted_score, 4),
        "color": color,
        "flagged_stages": flagged_stages,
    }
