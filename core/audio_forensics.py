"""
TruthLayer — Audio Forensics Module
=====================================
Detects cloned voices, synthetic speech, and audio manipulation.

Detection vectors:
  - Spectral flatness variation (TTS = unnaturally flat)
  - Pitch regularity (cloned voices have regular F0)
  - MFCC entropy (low entropy = synthetic vocal tract)
  - Silence pattern anomalies (TTS over-clips silence)
"""

from __future__ import annotations
import numpy as np
from pathlib import Path
from typing import List

from core.trust_engine import ForensicSignal


def _score_to_severity(score: float) -> str:
    if score >= 75: return "LOW"
    if score >= 55: return "MEDIUM"
    if score >= 35: return "HIGH"
    return "CRITICAL"


class AudioForensicsAnalyzer:
    """
    Forensic analysis for audio files.
    Requires: pip install librosa soundfile
    """

    def __init__(self, audio_path: str | Path):
        self.path   = Path(audio_path)
        self._audio = None
        self._sr    = None

    def _load(self):
        if self._audio is None:
            try:
                import librosa
                self._audio, self._sr = librosa.load(str(self.path), sr=None, mono=True)
            except Exception as e:
                raise RuntimeError(f"Audio load failed: {e}")

    def run_full_analysis(self) -> List[ForensicSignal]:
        try:
            self._load()
        except RuntimeError as e:
            return [ForensicSignal("noise_analysis", 50.0, 0.1,
                str(e), "INFO",
                ["Install librosa: pip install librosa soundfile"])]

        signals = []
        signals.append(self._analyze_spectral_flatness())
        signals.append(self._analyze_pitch_regularity())
        signals.append(self._analyze_mfcc_distribution())
        signals.append(self._analyze_silence_patterns())
        return [s for s in signals if s is not None]

    def _analyze_spectral_flatness(self) -> ForensicSignal:
        import librosa
        flatness  = librosa.feature.spectral_flatness(y=self._audio)[0]
        mean_flat = float(flatness.mean())
        std_flat  = float(flatness.std())
        cv        = std_flat / (mean_flat + 1e-8)
        score     = round(min(100, cv * 200), 1)
        evidence  = [f"Spectral flatness mean: {mean_flat:.4f}",
                     f"Variation (cv): {cv:.3f}{'  (TTS pattern)' if cv < 0.5 else '  (natural)'}"]
        return ForensicSignal("noise_analysis", score, 0.74,
            "Spectral flatness — synthetic speech detector",
            _score_to_severity(score), evidence)

    def _analyze_pitch_regularity(self) -> ForensicSignal:
        import librosa
        try:
            f0, voiced_flag, _ = librosa.pyin(
                self._audio, fmin=50, fmax=500, sr=self._sr, fill_na=0.0)
            voiced = f0[voiced_flag > 0.5] if voiced_flag is not None else f0[f0 > 0]
        except Exception:
            f0     = librosa.yin(self._audio, fmin=50, fmax=500, sr=self._sr)
            voiced = f0[f0 > 50]

        if len(voiced) < 10:
            return ForensicSignal("face_analysis", 55.0, 0.3,
                "Insufficient voiced segments", "INFO",
                ["Too little voiced speech for pitch analysis"])

        pitch_cv = float(np.std(voiced)) / (float(np.mean(voiced)) + 1e-8)
        score    = round(min(100, pitch_cv * 350), 1)
        evidence = [f"Pitch cv: {pitch_cv:.3f}",
                    f"Natural range: 0.15–0.35 · {'SYNTHETIC' if pitch_cv < 0.10 else 'OK'}"]
        return ForensicSignal("face_analysis", score, 0.79,
            f"Pitch regularity — {len(voiced)} voiced frames",
            _score_to_severity(score), evidence)

    def _analyze_mfcc_distribution(self) -> ForensicSignal:
        import librosa
        mfcc      = librosa.feature.mfcc(y=self._audio, sr=self._sr, n_mfcc=13)
        entropies = []
        for i in range(mfcc.shape[0]):
            hist, _ = np.histogram(mfcc[i], bins=30, density=True)
            hist    = hist[hist > 0]
            entropies.append(-np.sum(hist * np.log(hist + 1e-10)))
        mean_ent = float(np.mean(entropies))
        score    = round(min(100, mean_ent * 15), 1)
        evidence = [f"MFCC entropy: {mean_ent:.3f}",
                    f"Natural: >3.0 · {'LOW — cloned voice' if mean_ent < 2.5 else 'OK'}"]
        return ForensicSignal("compression_analysis", score, 0.70,
            "MFCC entropy — vocal tract diversity",
            _score_to_severity(score), evidence)

    def _analyze_silence_patterns(self) -> ForensicSignal:
        import librosa
        rms           = librosa.feature.rms(y=self._audio)[0]
        threshold     = rms.mean() * 0.1
        silence_ratio = (rms < threshold).sum() / (len(rms) + 1e-8)
        score         = round(max(0, min(100, (1 - silence_ratio * 1.5) * 100)), 1)
        evidence      = [f"Silence ratio: {silence_ratio:.2%}",
                         f"{'TTS padding detected' if silence_ratio > 0.4 else 'Natural silence distribution'}"]
        return ForensicSignal("ela_analysis", score, 0.62,
            "Silence pattern and breath analysis",
            _score_to_severity(score), evidence)
