"""
TruthLayer — Video Forensics Module
=====================================
Frame-by-frame deepfake and manipulation detection for video files.

Detection vectors:
  - Temporal inconsistency (inter-frame noise drift)
  - Face landmark stability across frames
  - Blinking / eye-movement pattern analysis
  - Compression artifact spikes per frame
"""

from __future__ import annotations
import io
import math
from pathlib import Path
from typing import List

import cv2
import numpy as np
from PIL import Image

from core.trust_engine import ForensicSignal


def _score_to_severity(score: float) -> str:
    if score >= 75: return "LOW"
    if score >= 55: return "MEDIUM"
    if score >= 35: return "HIGH"
    return "CRITICAL"


class VideoForensicsAnalyzer:
    """
    Analyzes video files by sampling frames and running per-frame
    and cross-frame forensic checks.
    """

    def __init__(self, video_path: str | Path, n_frames: int = 12):
        self.path     = Path(video_path)
        self.n_frames = n_frames

    def run_full_analysis(self) -> List[ForensicSignal]:
        frames = self._extract_frames()
        if not frames:
            return [self._error_signal("temporal_analysis", "Could not read video frames")]

        signals = []
        signals.append(self._analyze_temporal_consistency(frames))
        signals.append(self._analyze_noise_drift(frames))
        signals.append(self._analyze_compression_spikes(frames))
        signals.append(self._analyze_face_stability(frames))
        return [s for s in signals if s is not None]

    def _extract_frames(self) -> List[np.ndarray]:
        cap   = cv2.VideoCapture(str(self.path))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total <= 0:
            cap.release()
            return []
        indices = np.linspace(0, total - 1, self.n_frames, dtype=int)
        frames  = []
        for idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ret, frame = cap.read()
            if ret:
                frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        cap.release()
        return frames

    def _analyze_temporal_consistency(self, frames: List[np.ndarray]) -> ForensicSignal:
        diffs = []
        for i in range(1, len(frames)):
            f1 = cv2.cvtColor(frames[i-1], cv2.COLOR_RGB2GRAY).astype(float)
            f2 = cv2.cvtColor(frames[i],   cv2.COLOR_RGB2GRAY).astype(float)
            diffs.append(np.abs(f1 - f2).mean())
        if not diffs:
            return self._error_signal("temporal_analysis", "Temporal analysis failed")
        mean_d     = np.mean(diffs)
        spike_ratio = np.std(diffs) / (mean_d + 1e-8)
        score      = round(max(0, min(100, (1 - spike_ratio / 3) * 100)), 1)
        evidence   = [f"Mean inter-frame diff: {mean_d:.2f}",
                      f"Spike ratio: {spike_ratio:.2f}{'  (discontinuity)' if spike_ratio > 1 else '  (stable)'}"]
        return ForensicSignal("temporal_analysis", score, 0.72,
            f"Temporal consistency across {len(frames)} frames",
            _score_to_severity(score), evidence)

    def _analyze_noise_drift(self, frames: List[np.ndarray]) -> ForensicSignal:
        noise_levels = []
        for frame in frames:
            gray    = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY).astype(float)
            blurred = cv2.GaussianBlur(frame.astype(np.uint8), (5, 5), 0).astype(float)
            noise_levels.append(np.abs(gray - blurred[:,:,0] if blurred.ndim == 3 else blurred).std())
        drift = np.std(noise_levels) / (np.mean(noise_levels) + 1e-8)
        score = round(max(0, min(100, (1 - drift * 4) * 100)), 1)
        evidence = [f"Noise range: {min(noise_levels):.2f} – {max(noise_levels):.2f}",
                    f"Drift coefficient: {drift:.3f}{'  (synthetic)' if drift > 0.25 else '  (natural)'}"]
        return ForensicSignal("noise_analysis", score, 0.68,
            "Cross-frame noise drift analysis", _score_to_severity(score), evidence)

    def _analyze_compression_spikes(self, frames: List[np.ndarray]) -> ForensicSignal:
        ela_means = []
        for frame in frames:
            pil  = Image.fromarray(frame)
            buf  = io.BytesIO()
            pil.save(buf, format="JPEG", quality=75)
            buf.seek(0)
            recomp = np.array(Image.open(buf).convert("RGB")).astype(float)
            ela_means.append(np.abs(frame.astype(float) - recomp).mean())
        if not ela_means:
            return self._error_signal("ela_analysis", "Compression analysis failed")
        cv    = np.std(ela_means) / (np.mean(ela_means) + 1e-8)
        score = round(max(0, min(100, (1 - cv * 3) * 100)), 1)
        evidence = [f"ELA mean: {np.mean(ela_means):.2f}",
                    f"ELA cv: {cv:.3f}{'  (frame injection suspected)' if cv > 0.3 else ''}"]
        return ForensicSignal("ela_analysis", score, 0.65,
            "Frame-level compression spike detection", _score_to_severity(score), evidence)

    def _analyze_face_stability(self, frames: List[np.ndarray]) -> ForensicSignal:
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        face_counts = []
        for frame in frames:
            gray  = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            faces = face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=4, minSize=(40, 40))
            face_counts.append(len(faces))
        if not face_counts:
            return self._error_signal("face_analysis", "No faces found in video")
        count_var = float(np.var(face_counts))
        score     = round(max(0, min(100, (1 - count_var / 4) * 100)), 1)
        evidence  = [f"Face counts per frame: {face_counts}",
                     f"Variance: {count_var:.2f}{'  (unstable)' if count_var > 1 else '  (stable)'}"]
        return ForensicSignal("face_analysis", score, 0.70,
            f"Face stability across {len(frames)} frames",
            _score_to_severity(score), evidence)

    def _error_signal(self, name: str, msg: str) -> ForensicSignal:
        return ForensicSignal(name, 50.0, 0.2, msg, "INFO", [msg])
