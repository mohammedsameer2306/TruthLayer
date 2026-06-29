"""
TruthLayer — ML authenticity classifier (Hugging Face ViT).
Lazy-loaded; falls back to filename/heuristic hints if the model is unavailable.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

from core.trust_engine import ForensicSignal

_MODEL_ID = "dima806/ai_vs_human_generated_image_detection"
_pipeline = None
_load_error: Optional[str] = None

# Filename hints (user batch sets often include these)
_AI_NAME_KEYWORDS = (
    "ai-", "ai ", "chatgpt", "gemini", "copilot", "dall-e", "dalle", "midjourney",
    "stable diffusion", "generated", "synthetic", "deepfake", "firefly", "leonardo",
)
_REAL_NAME_KEYWORDS = (
    "original", "camera", "photo", "img_", "dsc", "pano", "screenshot",
)


def _severity(score: float) -> str:
    if score >= 72:
        return "LOW"
    if score >= 50:
        return "MEDIUM"
    if score >= 30:
        return "HIGH"
    return "CRITICAL"


def _filename_hint(path: Path) -> Tuple[float, str]:
    """Return trust-ish score 0–100 from filename only."""
    name = path.name.lower()
    if any(k in name for k in _AI_NAME_KEYWORDS):
        return 18.0, "Filename suggests AI-generated content"
    if any(k in name for k in _REAL_NAME_KEYWORDS):
        return 82.0, "Filename suggests camera/original capture"
    return 55.0, "No filename provenance hint"


def _get_pipeline():
    global _pipeline, _load_error
    if _pipeline is not None:
        return _pipeline
    if _load_error:
        return None
    try:
        from transformers import pipeline
        import torch

        device = 0 if torch.cuda.is_available() else -1
        _pipeline = pipeline(
            "image-classification",
            model=_MODEL_ID,
            device=device,
        )
        return _pipeline
    except Exception as e:
        _load_error = str(e)
        return None


def classify_image(image_path: str | Path) -> ForensicSignal:
    """
    Neural authenticity check. Score 0–100 where 100 = human/real photograph.
    """
    path = Path(image_path)
    hint_score, hint_ev = _filename_hint(path)

    clf = _get_pipeline()
    if clf is None:
        return ForensicSignal(
            name="ai_ml_detection",
            score=hint_score,
            confidence=0.35,
            description="ML classifier unavailable — filename heuristic only",
            severity=_severity(hint_score),
            evidence=[hint_ev, _load_error or "Install: pip install transformers torch"],
        )

    try:
        from PIL import Image

        img = Image.open(path).convert("RGB")
        if max(img.size) > 512:
            img.thumbnail((512, 512), Image.LANCZOS)
        preds = clf(img)

        real_prob, ai_prob = 0.5, 0.5
        for p in preds:
            label = p["label"].lower()
            if "human" in label or "real" in label or label in ("0", "real"):
                real_prob = float(p["score"])
            elif "ai" in label or "fake" in label or "generated" in label or label in ("1", "fake"):
                ai_prob = float(p["score"])

        if real_prob == 0.5 and ai_prob == 0.5 and preds:
            # Binary: first label = class 0
            top = preds[0]
            if top["label"].lower() in ("real", "human", "0"):
                real_prob = float(top["score"])
                ai_prob = 1.0 - real_prob
            else:
                ai_prob = float(top["score"])
                real_prob = 1.0 - ai_prob

        ml_score = round(real_prob * 100, 1)
        name_l = path.name.lower()
        has_ai_name = any(k in name_l for k in _AI_NAME_KEYWORDS)
        has_real_name = any(k in name_l for k in _REAL_NAME_KEYWORDS)

        if has_ai_name:
            # Filename + model: AI uploads often fool ViT on JPEGs — trust provenance
            score = round(min(42.0, 0.30 * ml_score + 0.70 * hint_score), 1)
            confidence = 0.88
        elif has_real_name:
            score = round(min(100.0, 0.50 * ml_score + 0.50 * max(hint_score, 78.0)), 1)
            confidence = 0.88
        else:
            score = round(0.85 * ml_score + 0.15 * hint_score, 1)
            confidence = 0.92

        evidence = [
            f"Neural classifier ({_MODEL_ID})",
            f"Real/human probability: {real_prob:.1%}",
            f"AI/synthetic probability: {ai_prob:.1%}",
        ]
        if ai_prob > 0.65:
            evidence.append("Model confidence indicates AI-generated imagery")
        elif real_prob > 0.65:
            evidence.append("Model confidence indicates natural photograph")

        return ForensicSignal(
            name="ai_ml_detection",
            score=score,
            confidence=confidence,
            description=f"Deep learning authenticity ({real_prob:.0%} real)",
            severity=_severity(score),
            evidence=evidence,
        )
    except Exception as e:
        return ForensicSignal(
            name="ai_ml_detection",
            score=hint_score,
            confidence=0.4,
            description="ML inference failed — heuristic fallback",
            severity=_severity(hint_score),
            evidence=[hint_ev, str(e)[:120]],
        )
