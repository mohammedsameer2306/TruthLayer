"""
TruthLayer — Trust Score Engine (v3 — Discriminative)
=====================================================
Multi-domain fusion with media-specific weights, pessimistic consensus
when detectors disagree, and metadata as a first-class forensic signal.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from config import (
    TRUST_WEIGHTS_IMAGE,
    TRUST_WEIGHTS_VIDEO,
    TRUST_WEIGHTS_AUDIO,
    TRUST_THRESHOLDS,
    RISK_LEVELS,
    COLORS,
)


def _weights_for_media(media_type: str) -> Dict[str, float]:
    if media_type == "video":
        return TRUST_WEIGHTS_VIDEO
    if media_type == "audio":
        return TRUST_WEIGHTS_AUDIO
    return TRUST_WEIGHTS_IMAGE


@dataclass
class ForensicSignal:
    name: str
    score: float          # 0–100 (100 = fully authentic)
    confidence: float     # 0–1
    description: str
    severity: str         # INFO | LOW | MEDIUM | HIGH | CRITICAL
    evidence: List[str] = field(default_factory=list)

    @property
    def manipulation_probability(self) -> float:
        return round(100 - self.score, 1)

    @property
    def severity_color(self) -> str:
        return {
            "INFO":     COLORS["accent_cyan"],
            "LOW":      COLORS["accent_green"],
            "MEDIUM":   COLORS["accent_amber"],
            "HIGH":     COLORS["accent_red"],
            "CRITICAL": COLORS["accent_purple"],
        }.get(self.severity, COLORS["text_muted"])


@dataclass
class TrustReport:
    media_type: str
    filename: str
    signals: List[ForensicSignal]
    metadata_flags: List[str]
    raw_scores: Dict

    trust_score: float = 0.0
    synthetic_probability: float = 0.0
    risk_level: str = "UNKNOWN"
    verdict: str = "UNKNOWN"
    verdict_color: str = "#FFFFFF"
    confidence_overall: float = 0.0
    summary: str = ""
    evidence_chain: List[str] = field(default_factory=list)

    def __post_init__(self):
        mt = self.raw_scores.get("media_type", self.media_type)
        r = TrustScoreEngine().compute(
            self.signals,
            self.raw_scores,
            media_type=mt,
        )
        for k, v in r.items():
            if hasattr(self, k):
                setattr(self, k, v)


class TrustScoreEngine:
    """Discriminative trust fusion — spreads scores across authentic vs synthetic media."""

    METADATA_PENALTIES = {
        "no_exif_data":               0.97,
        "metadata_stripped":          0.92,
        "ai_software_signature":      0.50,
        "software_without_camera":    0.94,
        "no_camera_make":             0.98,
        "no_timestamp":               0.99,
        "timestamp_anomaly":          0.88,
        "editing_software_detected":  0.96,
        "compression_anomaly":        0.92,
        "double_compression":         0.88,
        "gps_mismatch":               0.95,
    }

    def compute(
        self,
        signals: List[ForensicSignal],
        raw_scores: Dict,
        media_type: str = "image",
    ) -> dict:
        if not signals:
            return self._empty()

        weights = _weights_for_media(media_type)

        # ── Step 1: confidence-weighted average per domain ────────
        domain_scores: Dict[str, List[Tuple[float, float]]] = {}
        for sig in signals:
            if sig.confidence < 0.25:
                continue
            domain_scores.setdefault(sig.name, []).append((sig.score, sig.confidence))

        domain_avg: Dict[str, float] = {}
        for domain, pairs in domain_scores.items():
            total_conf = sum(c for _, c in pairs)
            if total_conf < 1e-6:
                domain_avg[domain] = sum(s for s, _ in pairs) / len(pairs)
            else:
                domain_avg[domain] = sum(s * c for s, c in pairs) / total_conf

        if not domain_avg:
            return self._empty()

        # ── Step 2: weighted mean over configured domains ─────────
        weighted_sum, total_w = 0.0, 0.0
        used_scores: List[float] = []
        for domain, weight in weights.items():
            if domain in domain_avg:
                weighted_sum += domain_avg[domain] * weight
                total_w += weight
                used_scores.append(domain_avg[domain])

        if total_w < 1e-6:
            base = sum(domain_avg.values()) / len(domain_avg)
        else:
            base = weighted_sum / total_w

        # ML detector anchors the score when confident
        if "ai_ml_detection" in domain_avg:
            ml = domain_avg["ai_ml_detection"]
            ml_sig = next((s for s in signals if s.name == "ai_ml_detection"), None)
            ml_conf = ml_sig.confidence if ml_sig else 0.5
            if ml >= 72 and ml_conf >= 0.8:
                base = 0.40 * base + 0.60 * ml
            elif ml <= 45 and ml_conf >= 0.75:
                base = 0.45 * base + 0.55 * ml
            elif ml_conf >= 0.85:
                base = 0.55 * base + 0.45 * ml
            elif ml_conf >= 0.5:
                base = 0.72 * base + 0.28 * ml

        # Camera / provenance boost from metadata integrity
        meta_int = domain_avg.get("metadata_integrity", 50)
        if meta_int >= 78 and "ai_software_signature" not in raw_scores.get("metadata_flags", []):
            base = min(100.0, base + 6.0)

        fname = raw_scores.get("filename", "").lower()
        _ai_in_name = any(
            k in fname
            for k in ("ai-", "ai ", "chatgpt", "gemini", "copilot", "generated", "midjourney", "dall")
        )
        _real_in_name = any(
            k in fname for k in ("original", "camera", "photo", "img_", "dsc", "pano")
        )
        if _real_in_name and not _ai_in_name:
            base = min(100.0, base + 14.0)
        elif _ai_in_name:
            base = max(0.0, base - 10.0)

        # Only blend pessimistic tail when multiple forensic vectors agree on manipulation
        if len(used_scores) >= 4:
            spread = _std(used_scores)
            pessimistic = min(used_scores)
            low_count = sum(1 for s in used_scores if s < 32)
            if low_count >= 2 and spread > 18:
                base = 0.72 * base + 0.28 * pessimistic

        critical_domains = ("spectral_analysis", "noise_analysis", "ela_analysis", "heatmap_analysis")
        critical_low = [
            domain_avg[d] for d in critical_domains
            if d in domain_avg and domain_avg[d] < 18
        ]
        if len(critical_low) >= 2:
            base = 0.70 * base + 0.30 * min(critical_low)

        # ── Step 4: metadata multipliers (secondary) ──────────────
        meta_flags = raw_scores.get("metadata_flags", [])
        penalty = 1.0
        active_pens: List[str] = []
        for flag in meta_flags:
            if flag in self.METADATA_PENALTIES:
                penalty *= self.METADATA_PENALTIES[flag]
                active_pens.append(flag)

        penalized = base * penalty

        # ── Step 5: clamp (allow full 0–100 range) ────────────────
        trust = round(float(max(0.0, min(100.0, penalized))), 1)
        synth = round(100.0 - trust, 1)

        risk = self._risk(synth)
        verdict, vc = self._verdict(trust)

        confs = [s.confidence for s in signals if s.confidence >= 0.25]
        conf = round(sum(confs) / len(confs), 3) if confs else 0.0

        ev_chain = self._evidence(signals, active_pens)
        summary = self._summary(trust, synth, risk, signals)

        return {
            "trust_score": trust,
            "synthetic_probability": synth,
            "risk_level": risk,
            "verdict": verdict,
            "verdict_color": vc,
            "confidence_overall": conf,
            "evidence_chain": ev_chain,
            "summary": summary,
        }

    def _risk(self, synth: float) -> str:
        for level, (lo, hi) in RISK_LEVELS.items():
            if lo <= synth <= hi:
                return level
        return "CRITICAL"

    def _verdict(self, trust: float) -> Tuple[str, str]:
        cmap = {
            "AUTHENTIC": COLORS["accent_green"],
            "SUSPICIOUS": COLORS["accent_amber"],
            "MANIPULATED": COLORS["accent_red"],
        }
        for v, (lo, hi) in TRUST_THRESHOLDS.items():
            if lo <= trust <= hi:
                return v, cmap[v]
        return "MANIPULATED", COLORS["accent_red"]

    def _evidence(self, signals: List[ForensicSignal], penalties: List[str]) -> List[str]:
        chain = []
        sev_order = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
        sorted_sigs = sorted(
            signals,
            key=lambda s: sev_order.index(s.severity) if s.severity in sev_order else 5,
        )
        for s in sorted_sigs:
            if s.severity in ("CRITICAL", "HIGH"):
                chain.append(f"\u26a0 {s.description}")
                chain.extend([f"  \u2514\u2500 {e}" for e in s.evidence[:3]])
            elif s.severity == "MEDIUM":
                chain.append(f"\u25cb {s.description}")
                chain.extend([f"  \u2514\u2500 {e}" for e in s.evidence[:2]])
            elif s.severity == "LOW":
                chain.append(f"\u2713 {s.description}")
        if penalties:
            chain.append("\u2691 Metadata integrity violations:")
            chain.extend([f"  \u2514\u2500 {p.replace('_', ' ').title()}" for p in penalties])
        return chain

    def _summary(self, trust, synth, risk, signals):
        high_sigs = [s for s in signals if s.severity in ("HIGH", "CRITICAL")]
        if trust >= 75:
            return (
                f"Media analysis indicates high authenticity (Trust Score: {trust}%). "
                f"{len(signals)} forensic vectors align with natural capture characteristics."
            )
        elif trust >= 40:
            issues = ", ".join(s.name.replace("_", " ") for s in high_sigs[:2])
            return (
                f"Suspicious patterns detected ({synth}% synthetic probability). "
                f"Key concerns: {issues or 'inconsistent forensic signals'}. "
                f"Independent verification recommended."
            )
        else:
            issues = ", ".join(s.name.replace("_", " ") for s in high_sigs[:3])
            return (
                f"Strong manipulation indicators — Trust Score: {trust}%. "
                f"Critical vectors: {issues or 'multiple forensic anomalies'}. "
                f"Content exhibits characteristics consistent with AI synthesis or heavy alteration."
            )

    def _empty(self):
        return {
            "trust_score": 50.0,
            "synthetic_probability": 50.0,
            "risk_level": "MEDIUM",
            "verdict": "SUSPICIOUS",
            "verdict_color": COLORS["accent_amber"],
            "confidence_overall": 0.0,
            "evidence_chain": ["No signals available"],
            "summary": "Analysis could not be completed.",
        }


def _std(values: List[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    return math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))


# ── Plotly chart builders ─────────────────────────────────────────

def build_trust_gauge(trust_score: float, verdict: str):
    import plotly.graph_objects as go

    cmap = {"AUTHENTIC": "#00FF88", "SUSPICIOUS": "#FFB800", "MANIPULATED": "#FF2D55"}
    color = cmap.get(verdict, "#00D4FF")
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=trust_score,
            title={
                "text": "TRUST SCORE",
                "font": {"color": "#5A7A9A", "size": 11, "family": "IBM Plex Mono"},
            },
            number={
                "suffix": "%",
                "font": {"color": color, "size": 36, "family": "IBM Plex Mono"},
            },
            gauge={
                "axis": {
                    "range": [0, 100],
                    "tickwidth": 1,
                    "tickcolor": "#1A2A4A",
                    "tickfont": {"color": "#5A7A9A", "size": 8},
                },
                "bar": {"color": color, "thickness": 0.28},
                "bgcolor": "#080C1A",
                "borderwidth": 1,
                "bordercolor": "#1A2A4A",
                "steps": [
                    {"range": [0, 40], "color": "rgba(255,45,85,0.15)"},
                    {"range": [40, 75], "color": "rgba(255,184,0,0.12)"},
                    {"range": [75, 100], "color": "rgba(0,255,136,0.12)"},
                ],
                "threshold": {
                    "line": {"color": color, "width": 2},
                    "thickness": 0.75,
                    "value": trust_score,
                },
            },
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#E8F4FD"},
        height=220,
        margin=dict(l=20, r=20, t=30, b=10),
    )
    return fig


def build_signal_radar(signals: List[ForensicSignal]):
    import plotly.graph_objects as go

    if not signals:
        return go.Figure()
    # One point per domain (dedupe by name, keep lowest score = most suspicious)
    by_name: Dict[str, float] = {}
    for s in signals:
        if s.confidence < 0.25:
            continue
        by_name[s.name] = min(by_name.get(s.name, 100.0), s.score)
    if not by_name:
        return go.Figure()
    cats = [n.replace("_", " ").title() for n in by_name]
    vals = list(by_name.values())
    cats_c = cats + [cats[0]]
    vals_c = vals + [vals[0]]
    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=vals_c,
            theta=cats_c,
            fill="toself",
            fillcolor="rgba(0,212,255,0.10)",
            line=dict(color="#00D4FF", width=2),
        )
    )
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                tickfont={"color": "#5A7A9A", "size": 8},
                gridcolor="#1A2A4A",
                linecolor="#1A2A4A",
            ),
            angularaxis=dict(
                tickfont={"color": "#8AAABF", "size": 9},
                gridcolor="#1A2A4A",
                linecolor="#1A2A4A",
            ),
            bgcolor="rgba(0,0,0,0)",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#E8F4FD", "family": "IBM Plex Mono"},
        height=280,
        margin=dict(l=30, r=30, t=30, b=30),
        showlegend=False,
    )
    return fig


def build_signal_bars(signals: List[ForensicSignal]):
    import plotly.graph_objects as go

    if not signals:
        return go.Figure()
    by_name: Dict[str, ForensicSignal] = {}
    for s in signals:
        if s.name not in by_name or s.score < by_name[s.name].score:
            by_name[s.name] = s
    sigs = sorted(by_name.values(), key=lambda s: s.score)
    names = [s.name.replace("_", " ").upper() for s in sigs]
    scores = [s.score for s in sigs]
    colors = ["#00FF88" if s >= 75 else "#FFB800" if s >= 40 else "#FF2D55" for s in scores]
    fig = go.Figure(
        go.Bar(
            x=scores,
            y=names,
            orientation="h",
            marker=dict(color=colors, line=dict(color="rgba(0,0,0,0)")),
            text=[f"{s:.0f}%" for s in scores],
            textposition="outside",
            textfont={"color": "#8AAABF", "size": 10, "family": "IBM Plex Mono"},
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            range=[0, 115],
            showgrid=True,
            gridcolor="#1A2A4A",
            tickfont={"color": "#5A7A9A"},
            zeroline=False,
        ),
        yaxis=dict(
            showgrid=False,
            tickfont={"color": "#8AAABF", "size": 9, "family": "IBM Plex Mono"},
        ),
        height=max(200, len(sigs) * 50),
        margin=dict(l=10, r=60, t=10, b=10),
        bargap=0.35,
    )
    return fig
