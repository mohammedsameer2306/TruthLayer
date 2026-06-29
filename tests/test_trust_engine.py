from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.trust_engine import ForensicSignal, TrustReport


def _report(signals, media_type="image", flags=None):
    return TrustReport(
        media_type=media_type,
        filename="sample.bin",
        signals=signals,
        metadata_flags=flags or [],
        raw_scores={"media_type": media_type, "metadata_flags": flags or []},
    )


def test_weak_evidence_becomes_inconclusive():
    report = _report([
        ForensicSignal(
            "metadata_integrity",
            60.0,
            0.25,
            "weak metadata signal",
            "MEDIUM",
            ["missing provenance"],
        )
    ])

    assert report.verdict == "INCONCLUSIVE"
    assert report.confidence_overall < 0.42


def test_strong_model_evidence_can_be_likely_ai():
    report = _report([
        ForensicSignal("ai_model_analysis", 8.0, 0.86, "model", "CRITICAL", ["high model probability"]),
        ForensicSignal("metadata_integrity", 45.0, 0.65, "metadata", "HIGH", ["ai marker"]),
        ForensicSignal("provenance_integrity", 28.0, 0.72, "provenance", "CRITICAL", ["ai watermark"]),
        ForensicSignal("noise_analysis", 22.0, 0.74, "noise", "CRITICAL", ["uniform noise"]),
        ForensicSignal("ela_analysis", 34.0, 0.70, "ela", "HIGH", ["local artifacts"]),
    ], flags=["ai_generation_hint"])

    assert report.verdict == "LIKELY_AI"
    assert report.synthetic_probability >= 70


def test_strong_benign_evidence_can_be_authentic():
    report = _report([
        ForensicSignal("ai_model_analysis", 92.0, 0.82, "model", "LOW", ["low model probability"]),
        ForensicSignal("metadata_integrity", 88.0, 0.70, "metadata", "LOW", ["camera metadata"]),
        ForensicSignal("provenance_integrity", 82.0, 0.45, "provenance", "LOW", ["c2pa marker"]),
        ForensicSignal("noise_analysis", 84.0, 0.76, "noise", "LOW", ["natural noise"]),
        ForensicSignal("ela_analysis", 86.0, 0.74, "ela", "LOW", ["low artifacts"]),
        ForensicSignal("compression_analysis", 82.0, 0.70, "compression", "LOW", ["normal dct"]),
    ])

    assert report.verdict == "AUTHENTIC"
    assert report.trust_score >= 78


def test_camera_like_image_outranks_ai_like_image():
    camera_like = _report([
        ForensicSignal("ai_model_analysis", 84.0, 0.62, "local model", "LOW", ["camera-like residuals"]),
        ForensicSignal("noise_analysis", 86.0, 0.75, "noise", "LOW", ["natural sensor noise"]),
        ForensicSignal("ela_analysis", 80.0, 0.70, "ela", "LOW", ["low artifacts"]),
        ForensicSignal("compression_analysis", 82.0, 0.65, "compression", "LOW", ["normal dct"]),
        ForensicSignal("metadata_integrity", 60.0, 0.35, "metadata", "MEDIUM", ["social app stripped EXIF"]),
        ForensicSignal("provenance_integrity", 60.0, 0.25, "provenance", "MEDIUM", ["no markers"]),
        ForensicSignal("copy_move_analysis", 95.0, 0.60, "copy move", "LOW", ["no duplicates"]),
        ForensicSignal("heatmap_analysis", 78.0, 0.80, "heatmap", "LOW", ["low anomaly density"]),
    ], flags=["no_exif_data"])

    ai_like = _report([
        ForensicSignal("ai_model_analysis", 24.0, 0.64, "local model", "CRITICAL", ["smooth uniform residuals"]),
        ForensicSignal("noise_analysis", 28.0, 0.75, "noise", "CRITICAL", ["uniform noise"]),
        ForensicSignal("ela_analysis", 48.0, 0.70, "ela", "HIGH", ["texture inconsistency"]),
        ForensicSignal("compression_analysis", 52.0, 0.65, "compression", "HIGH", ["frequency anomaly"]),
        ForensicSignal("metadata_integrity", 60.0, 0.35, "metadata", "MEDIUM", ["missing EXIF"]),
        ForensicSignal("provenance_integrity", 60.0, 0.25, "provenance", "MEDIUM", ["no markers"]),
        ForensicSignal("copy_move_analysis", 92.0, 0.60, "copy move", "LOW", ["no duplicates"]),
        ForensicSignal("heatmap_analysis", 45.0, 0.80, "heatmap", "HIGH", ["anomaly density"]),
    ], flags=["no_exif_data"])

    assert camera_like.trust_score > ai_like.trust_score
    assert camera_like.verdict == "AUTHENTIC"
    assert ai_like.verdict in {"LIKELY_AI", "SUSPICIOUS"}
    assert ai_like.verdict != "INCONCLUSIVE"
