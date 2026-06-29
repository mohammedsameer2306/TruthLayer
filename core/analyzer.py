"""
TruthLayer — Analysis Orchestrator
=====================================
Central pipeline that coordinates all forensic modules
and produces a complete TrustReport.
"""

from __future__ import annotations
import time
from pathlib import Path
from typing import Optional

from core.image_forensics import ImageForensicsAnalyzer
from core.heatmap_engine import HeatmapEngine
from core.metadata_engine import MetadataEngine
from core.trust_engine import TrustReport, ForensicSignal
from config import SUPPORTED_IMAGES, SUPPORTED_VIDEOS, SUPPORTED_AUDIO


def _metadata_signal(metadata: dict) -> ForensicSignal:
    """Expose metadata integrity as a weighted forensic domain."""
    integrity = float(metadata.get("integrity_score", 50.0))
    flags = metadata.get("flags", [])
    severity = "LOW" if integrity >= 72 else "MEDIUM" if integrity >= 45 else "HIGH"
    if "ai_software_signature" in flags:
        severity = "CRITICAL"
    evidence = [f"Metadata integrity score: {integrity:.1f}%"]
    if flags:
        evidence.append(f"{len(flags)} integrity flag(s): {', '.join(flags[:4])}")
    else:
        evidence.append("No metadata integrity violations detected")
    return ForensicSignal(
        name="metadata_integrity",
        score=integrity,
        confidence=0.90 if metadata.get("has_exif") is not False else 0.75,
        description="EXIF and provenance integrity analysis",
        severity=severity,
        evidence=evidence,
    )


class ForensicsOrchestrator:
    """
    Coordinates all forensic analysis modules.
    Returns a complete TrustReport with all signals and visualizations.
    """

    def __init__(self, file_path: str | Path):
        self.path = Path(file_path)
        self.ext = self.path.suffix.lower()
        self.media_type = self._detect_media_type()

    def _detect_media_type(self) -> str:
        if self.ext in SUPPORTED_IMAGES:
            return "image"
        if self.ext in SUPPORTED_VIDEOS:
            return "video"
        if self.ext in SUPPORTED_AUDIO:
            return "audio"
        return "unknown"

    def analyze(self, progress_callback=None) -> dict:
        """
        Run the full forensic analysis pipeline.

        Returns:
            {
                "report":     TrustReport,
                "metadata":   dict,
                "heatmaps":   { "composite": bytes, "ela": bytes, ... },
                "overlay":    PIL.Image,
                "timing_ms":  float,
            }
        """
        start = time.time()

        def _progress(step: str, pct: int):
            if progress_callback:
                progress_callback(step, pct)

        result = {"report": None, "metadata": {}, "heatmaps": {}, "overlay": None}

        # ── 1. Metadata analysis ──────────────────────────────────
        _progress("Analyzing metadata...", 15)
        meta_engine = MetadataEngine(self.path)
        metadata = meta_engine.analyze()
        meta_flags = metadata.get("flags", [])
        result["metadata"] = metadata
        result["metadata_rows"] = meta_engine.get_summary_rows()
        result["meta_flags"] = meta_engine.get_flags_display()

        signals: list[ForensicSignal] = [_metadata_signal(metadata)]

        if self.media_type == "image":
            _progress("Running image forensic vectors...", 35)
            from core.ai_classifier import classify_image

            signals.append(classify_image(self.path))
            img_analyzer = ImageForensicsAnalyzer(self.path)
            signals.extend(img_analyzer.run_full_analysis())

            _progress("Generating forensic heatmaps...", 55)
            hmap_engine = HeatmapEngine(self.path)

            composite_arr, composite_overlay, composite_fig = hmap_engine.composite_heatmap()
            _, ela_overlay, ela_fig = hmap_engine.ela_heatmap()
            _, noise_overlay, noise_fig = hmap_engine.noise_heatmap()

            result["heatmaps"] = {
                "composite": hmap_engine.fig_to_bytes(composite_fig),
                "ela": hmap_engine.fig_to_bytes(ela_fig),
                "noise": hmap_engine.fig_to_bytes(noise_fig),
            }
            result["overlay"] = composite_overlay

            hmap_suspicion = hmap_engine.compute_suspicion_score(composite_arr)
            signals.append(
                ForensicSignal(
                    name="heatmap_analysis",
                    score=round(max(0, 100 - hmap_suspicion), 1),
                    confidence=0.88,
                    description=f"Spatial anomaly heatmap — {hmap_suspicion:.0f}% suspicious density",
                    severity=(
                        "HIGH" if hmap_suspicion > 60
                        else "MEDIUM" if hmap_suspicion > 35
                        else "LOW"
                    ),
                    evidence=[
                        f"Composite heatmap anomaly density: {hmap_suspicion:.1f}%"
                    ],
                )
            )

        elif self.media_type == "video":
            _progress("Running video forensic vectors...", 40)
            from core.video_forensics import VideoForensicsAnalyzer

            signals.extend(VideoForensicsAnalyzer(self.path).run_full_analysis())
            result["heatmaps"] = {}

        elif self.media_type == "audio":
            _progress("Running audio forensic vectors...", 40)
            from core.audio_forensics import AudioForensicsAnalyzer

            signals.extend(AudioForensicsAnalyzer(self.path).run_full_analysis())
            result["heatmaps"] = {}

        else:
            signals.append(
                ForensicSignal(
                    name="noise_analysis",
                    score=0.0,
                    confidence=0.1,
                    description="Unsupported media format",
                    severity="CRITICAL",
                    evidence=[f"Extension {self.ext} is not supported for forensic analysis"],
                )
            )

        _progress("Computing trust score...", 85)
        raw_scores = {
            "metadata_flags": meta_flags,
            "media_type": self.media_type,
            "filename": self.path.name,
        }
        report = TrustReport(
            media_type=self.media_type,
            filename=self.path.name,
            signals=signals,
            metadata_flags=meta_flags,
            raw_scores=raw_scores,
        )

        result["report"] = report
        result["timing_ms"] = round((time.time() - start) * 1000, 1)

        _progress("Analysis complete.", 100)
        return result
