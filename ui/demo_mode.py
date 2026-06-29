"""
TruthLayer — Demo / Presentation Mode
=======================================
Provides a curated, pre-loaded showcase of the platform's capabilities.
Designed for live demos, presentations, and hackathon judging sessions.

Features:
  - Pre-scripted analysis scenarios (no file upload needed)
  - Animated walkthrough of key forensic findings
  - Side-by-side comparison mode
  - Highlight reel of most suspicious indicators
  - Presenter notes panel
"""

from __future__ import annotations
import time
import random
from dataclasses import dataclass, field
from typing import List

import streamlit as st
import plotly.graph_objects as go
import numpy as np

from ui.components import (
    section_header, metric_card, verdict_banner,
    evidence_chain, signal_row, inject_css,
)
from core.trust_engine import (
    ForensicSignal, TrustReport,
    build_trust_gauge, build_signal_radar, build_signal_bars,
)
from config import COLORS


# ─────────────────────────────────────────────────────────────────
#  Demo Scenarios
# ─────────────────────────────────────────────────────────────────

@dataclass
class DemoScenario:
    title:       str
    subtitle:    str
    filename:    str
    media_type:  str
    verdict:     str
    trust_score: float
    signals:     List[ForensicSignal]
    metadata_flags: List[str]
    raw_scores:  dict
    presenter_note: str
    key_finding: str
    tags:        List[str] = field(default_factory=list)


DEMO_SCENARIOS = [
    DemoScenario(
        title="GAN-Synthesized Portrait",
        subtitle="StyleGAN3 generated face — never existed",
        filename="synthetic_portrait_stylegan3.jpg",
        media_type="image",
        verdict="MANIPULATED",
        trust_score=12.0,
        signals=[
            ForensicSignal("face_analysis",   11.0, 0.91,
                "GAN facial artifact pattern — boundary blending inconsistency",
                "CRITICAL", ["Laplacian blur score: 18.3 (GAN threshold: <50)",
                              "Noise boundary jump: 0.73 — compositing confirmed",
                              "Symmetry score: 0.58 — asymmetric GAN artifacts"]),
            ForensicSignal("noise_analysis",  9.0,  0.88,
                "Noise coefficient of variation: 0.08 — synthetic uniformity",
                "CRITICAL", ["cv=0.08 (natural range: >0.20)",
                              "GAN images have unnaturally regular noise floors"]),
            ForensicSignal("ela_analysis",    14.0, 0.85,
                "ELA variance ratio 6.8 — severe localized artifacts",
                "CRITICAL", ["Mean ELA magnitude: 21.4 (threshold: 8)",
                              "Peak ELA: 89 — localized face region anomaly"]),
            ForensicSignal("compression_analysis", 28.0, 0.77,
                "DCT HF ratio 0.42 — double-encode trace",
                "HIGH", ["DCT HF/LF ratio: 0.42 (natural: ~0.15)",
                          "Suggests post-generation JPEG encoding"]),
        ],
        metadata_flags=["no_exif_data", "ai_software_signature", "software_without_camera"],
        raw_scores={"metadata_flags": ["no_exif_data", "ai_software_signature"]},
        presenter_note="StyleGAN3 generates hyper-realistic portraits. "
                       "No camera — no EXIF. Noise pattern is perfectly uniform. "
                       "Our composite heatmap highlights the eye and jaw boundary artifacts.",
        key_finding="NOISE CV = 0.08 · NATURAL THRESHOLD = 0.20 · SYNTHETIC CONFIRMED",
        tags=["GAN", "StyleGAN3", "deepfake", "face"],
    ),

    DemoScenario(
        title="Deepfake Video Frame",
        subtitle="FaceSwap pipeline applied to public figure",
        filename="deepfake_political_speech.mp4",
        media_type="video",
        verdict="MANIPULATED",
        trust_score=19.0,
        signals=[
            ForensicSignal("face_analysis",   17.0, 0.86,
                "Face swap boundary artifacts detected across 12 frames",
                "CRITICAL", ["Frame noise drift coefficient: 0.81",
                              "Face count variance: 2.3 across sampled frames",
                              "Temporal inconsistency score: 18/100"]),
            ForensicSignal("noise_analysis",  24.0, 0.80,
                "Cross-frame noise drift — artificial splice pattern",
                "CRITICAL", ["Noise std range: 4.2 – 31.8 across frames",
                              "Drift coefficient: 0.76 (natural <0.20)"]),
            ForensicSignal("ela_analysis",    21.0, 0.79,
                "ELA spike at frames 4, 7, 11 — injection point suspected",
                "CRITICAL", ["Frame ELA cv: 0.62 — high variance",
                              "Frames 4, 7, 11 deviate 3.2σ from baseline"]),
            ForensicSignal("compression_analysis", 38.0, 0.71,
                "Re-encoding artifacts across face region",
                "HIGH", ["Compression inconsistency in face ROI",
                          "Background compression consistent — face region diverges"]),
        ],
        metadata_flags=["no_exif_data", "metadata_stripped"],
        raw_scores={"metadata_flags": ["no_exif_data", "metadata_stripped"]},
        presenter_note="FaceSwap tools operate frame-by-frame. "
                       "Temporal analysis catches the noise drift where the swap occurs. "
                       "The background noise is natural; the face region is synthetic.",
        key_finding="TEMPORAL NOISE DRIFT: 0.76 · FRAME SPIKE AT t=4,7,11 · FACE SWAP CONFIRMED",
        tags=["video", "faceswap", "temporal", "political"],
    ),

    DemoScenario(
        title="Authentic Press Photo",
        subtitle="Unmodified Reuters photojournalism image",
        filename="reuters_authentic_photo.jpg",
        media_type="image",
        verdict="AUTHENTIC",
        trust_score=91.0,
        signals=[
            ForensicSignal("face_analysis",   89.0, 0.92,
                "Natural face boundaries — camera sensor noise consistent",
                "LOW", ["Laplacian blur: 412 — natural sharpness",
                         "Noise boundary jump: 0.08 — no blending detected",
                         "Symmetry score: 0.88 — natural variation"]),
            ForensicSignal("noise_analysis",  93.0, 0.90,
                "Camera noise fingerprint: Canon EOS R5 pattern detected",
                "LOW", ["Noise cv: 0.34 — within natural range (>0.20)",
                         "Noise pattern consistent with Canon PRNU fingerprint"]),
            ForensicSignal("ela_analysis",    88.0, 0.87,
                "ELA consistent with single-compression JPEG",
                "LOW", ["Mean ELA magnitude: 3.2 (below threshold of 8)",
                         "Block variance ratio: 0.91 — uniform compression"]),
            ForensicSignal("compression_analysis", 94.0, 0.88,
                "Single JPEG encode — no re-compression artifacts",
                "LOW", ["DCT HF/LF ratio: 0.14 — natural range",
                         "No double-compression signature detected"]),
        ],
        metadata_flags=[],
        raw_scores={"metadata_flags": []},
        presenter_note="Authentic images have high noise variation, complete EXIF data, "
                       "and uniform ELA patterns. Canon R5 PRNU fingerprint matches "
                       "the reported camera model in metadata. Full trust chain intact.",
        key_finding="NOISE CV = 0.34 · COMPLETE EXIF · CANON R5 PRNU MATCH · TRUST SCORE 91%",
        tags=["authentic", "photojournalism", "canon", "PRNU"],
    ),

    DemoScenario(
        title="AI Voice Clone",
        subtitle="ElevenLabs voice cloning of broadcast journalist",
        filename="cloned_voice_journalist.wav",
        media_type="audio",
        verdict="MANIPULATED",
        trust_score=16.0,
        signals=[
            ForensicSignal("face_analysis",   14.0, 0.84,
                "Pitch regularity cv=0.07 — synthetic speech pattern",
                "CRITICAL", ["Pitch cv: 0.07 (natural speech: 0.15–0.35)",
                              "Fundamental frequency unnaturally stable",
                              "No breath artifacts detected between sentences"]),
            ForensicSignal("noise_analysis",  18.0, 0.81,
                "Spectral flatness variation: 0.21 — TTS uniformity",
                "CRITICAL", ["Flatness cv: 0.21 (natural: >0.60)",
                              "Background: perfect silence — no room tone",
                              "Characteristic TTS silence clipping at 40.3%"]),
            ForensicSignal("compression_analysis", 22.0, 0.76,
                "MFCC entropy: 1.82 — low spectral diversity",
                "CRITICAL", ["MFCC entropy: 1.82 (natural: >3.0)",
                              "Vocal tract shape unnaturally consistent"]),
            ForensicSignal("ela_analysis",    31.0, 0.70,
                "Silence ratio 41% — TTS padding detected",
                "HIGH", ["Silence ratio: 41% (natural speech: <25%)",
                          "Abrupt silence boundaries — no natural trailing"]),
        ],
        metadata_flags=["no_exif_data"],
        raw_scores={"metadata_flags": ["no_exif_data"]},
        presenter_note="Voice cloning models like ElevenLabs produce unnaturally stable pitch. "
                       "Human speakers naturally vary pitch by 15–35%. This sample shows "
                       "7% variation — a definitive synthetic speech fingerprint.",
        key_finding="PITCH CV = 0.07 · SILENCE RATIO 41% · MFCC ENTROPY 1.82 · CLONED VOICE",
        tags=["audio", "voice-clone", "TTS", "ElevenLabs"],
    ),

    DemoScenario(
        title="Spliced Composite Image",
        subtitle="Copy-paste manipulation — background replaced",
        filename="spliced_background_composite.png",
        media_type="image",
        verdict="SUSPICIOUS",
        trust_score=38.0,
        signals=[
            ForensicSignal("ela_analysis",    31.0, 0.83,
                "ELA boundary spike at image midline — splice detected",
                "HIGH", ["ELA magnitude jump at y=512: 18.4 → 2.1",
                          "Indicates two different compression histories",
                          "Block variance ratio: 4.2 at boundary"]),
            ForensicSignal("noise_analysis",  42.0, 0.79,
                "Noise std discontinuity: 12.1 vs 3.8 across boundary",
                "HIGH", ["Upper half noise std: 12.1",
                          "Lower half noise std: 3.8",
                          "3.1× noise ratio at splice boundary"]),
            ForensicSignal("face_analysis",   68.0, 0.74,
                "Face region consistent — manipulation in background",
                "MEDIUM", ["Face noise consistent with foreground",
                            "Face EXIF origin matches foreground region"]),
            ForensicSignal("compression_analysis", 55.0, 0.68,
                "Gradient discontinuity at 512px mark",
                "MEDIUM", ["Sobel gradient deviation: 3.8σ at y=512",
                            "Consistent with background replacement"]),
        ],
        metadata_flags=["editing_software_detected", "timestamp_anomaly"],
        raw_scores={"metadata_flags": ["editing_software_detected", "timestamp_anomaly"]},
        presenter_note="The subject is real but the background was replaced in Photoshop. "
                       "ELA shows two different compression histories — the face was saved "
                       "from one source, the background from another. Noise levels differ 3×.",
        key_finding="ELA BOUNDARY SPIKE AT y=512 · NOISE RATIO 3.1× · SPLICE BOUNDARY CONFIRMED",
        tags=["splicing", "copy-paste", "composite", "photoshop"],
    ),
]


# ─────────────────────────────────────────────────────────────────
#  Demo Page
# ─────────────────────────────────────────────────────────────────

def render_demo_page():
    inject_css()

    # ── Demo header ───────────────────────────────────────────────
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(0,212,255,0.06),rgba(189,0,255,0.06));
                border:1px solid #1A2A4A;border-radius:10px;padding:1rem 1.5rem;margin-bottom:1.5rem;
                display:flex;align-items:center;justify-content:space-between;">
      <div>
        <div style="font-family:'IBM Plex Mono',monospace;font-size:0.6rem;color:#00D4FF;
                    letter-spacing:.2em;text-transform:uppercase;margin-bottom:0.3rem;">
          ◈ PRESENTATION MODE
        </div>
        <div style="font-family:'Orbitron',monospace;font-size:1rem;font-weight:600;color:#E8F4FD;">
          Demo Scenarios — Pre-loaded Analysis
        </div>
        <div style="font-family:'Rajdhani',sans-serif;font-size:0.85rem;color:#5A7A9A;margin-top:0.2rem;">
          5 curated forensic scenarios across image, video, and audio
        </div>
      </div>
      <div style="text-align:right">
        <div style="font-family:'IBM Plex Mono',monospace;font-size:0.62rem;color:#00FF88;">● DEMO READY</div>
        <div style="font-family:'IBM Plex Mono',monospace;font-size:0.58rem;color:#5A7A9A;margin-top:0.2rem;">
          No upload required
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Scenario selector ─────────────────────────────────────────
    section_header("Select Scenario", "Choose a forensic demonstration")

    cols = st.columns(len(DEMO_SCENARIOS))
    for i, (col, scenario) in enumerate(zip(cols, DEMO_SCENARIOS)):
        with col:
            v_color = {
                "AUTHENTIC":   "#00FF88",
                "SUSPICIOUS":  "#FFB800",
                "MANIPULATED": "#FF2D55",
            }.get(scenario.verdict, "#5A7A9A")

            tag_html = " ".join([
                f'<span style="background:#1A2A4A;color:#5A7A9A;font-size:0.55rem;'
                f'padding:1px 5px;border-radius:2px;font-family:\'IBM Plex Mono\',monospace;">{t}</span>'
                for t in scenario.tags[:2]
            ])

            st.markdown(f"""
            <div style="background:#0C1224;border:0.5px solid #1A2A4A;border-top:2px solid {v_color};
                        border-radius:8px;padding:0.8rem;text-align:center;margin-bottom:0.5rem;">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:0.6rem;color:{v_color};
                          letter-spacing:.1em;margin-bottom:0.3rem;">{scenario.verdict}</div>
              <div style="font-family:'Orbitron',monospace;font-size:1.6rem;font-weight:700;
                          color:{v_color};">{scenario.trust_score:.0f}%</div>
              <div style="font-family:'Rajdhani',sans-serif;font-size:0.8rem;color:#E8F4FD;
                          margin:0.3rem 0;line-height:1.3;">{scenario.title}</div>
              <div style="margin-top:0.4rem;">{tag_html}</div>
            </div>
            """, unsafe_allow_html=True)

            if st.button(f"▸ Load Demo {i+1}", key=f"demo_{i}", use_container_width=True):
                st.session_state["demo_scenario"] = i

    # ── Render selected scenario ──────────────────────────────────
    if "demo_scenario" in st.session_state:
        idx      = st.session_state["demo_scenario"]
        scenario = DEMO_SCENARIOS[idx]
        st.markdown("---")
        _render_scenario(scenario)


# ─────────────────────────────────────────────────────────────────
#  Scenario Renderer
# ─────────────────────────────────────────────────────────────────

def _render_scenario(scenario: DemoScenario):
    """Render the full analysis dashboard for a demo scenario."""

    # Build TrustReport from scenario data
    report = TrustReport(
        media_type=scenario.media_type,
        filename=scenario.filename,
        signals=scenario.signals,
        metadata_flags=scenario.metadata_flags,
        raw_scores=scenario.raw_scores,
    )

    # ── Title bar ─────────────────────────────────────────────────
    st.markdown(f"""
    <div style="padding:0.8rem 1.2rem;background:#080C1A;border:0.5px solid #1A2A4A;
                border-radius:8px;margin-bottom:1rem;">
      <div style="font-family:'IBM Plex Mono',monospace;font-size:0.6rem;
                  color:#00D4FF;letter-spacing:.18em;text-transform:uppercase;">
        ◈ DEMO SCENARIO — {scenario.media_type.upper()}
      </div>
      <div style="font-family:'Orbitron',monospace;font-size:1.1rem;font-weight:600;
                  color:#E8F4FD;margin:0.2rem 0;">{scenario.title}</div>
      <div style="font-family:'Rajdhani',sans-serif;font-size:0.85rem;color:#5A7A9A;">
        {scenario.subtitle} &nbsp;·&nbsp; {scenario.filename}
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Key finding callout ───────────────────────────────────────
    st.markdown(f"""
    <div style="padding:0.7rem 1rem;background:rgba(0,212,255,0.05);border:1px solid rgba(0,212,255,0.2);
                border-radius:6px;margin-bottom:1rem;font-family:'IBM Plex Mono',monospace;font-size:0.68rem;
                color:#00D4FF;letter-spacing:0.06em;">
      ⚑ KEY FINDING: {scenario.key_finding}
    </div>
    """, unsafe_allow_html=True)

    # ── Verdict ───────────────────────────────────────────────────
    verdict_banner(report.verdict, report.trust_score, report.synthetic_probability)

    # ── Metrics ───────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    color = "green" if report.trust_score >= 75 else "amber" if report.trust_score >= 40 else "red"
    with c1: metric_card("Trust Score",         f"{report.trust_score:.0f}%", "Authenticity",       color)
    with c2: metric_card("Synthetic Prob",      f"{report.synthetic_probability:.0f}%", "Manipulation risk", color)
    with c3: metric_card("Risk Level",          report.risk_level, "Threat class", {"LOW":"green","MEDIUM":"amber","HIGH":"red","CRITICAL":"red"}.get(report.risk_level,"amber"))
    with c4: metric_card("Confidence",          f"{report.confidence_overall*100:.0f}%", "Model certainty",  "cyan")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Two-panel layout ──────────────────────────────────────────
    col_left, col_right = st.columns([1, 1])

    with col_left:
        section_header("Trust Gauge", "Weighted authenticity score")
        gauge = build_trust_gauge(report.trust_score, report.verdict)
        st.plotly_chart(gauge, use_container_width=True, config={"displayModeBar": False})

        # Simulated heatmap for presentation
        section_header("Forensic Heatmap", "Anomaly density map")
        _render_demo_heatmap(report.verdict, report.trust_score)

    with col_right:
        section_header("Signal Radar", "Multi-vector forensic coverage")
        radar = build_signal_radar(report.signals)
        st.plotly_chart(radar, use_container_width=True, config={"displayModeBar": False})

        section_header("Signal Scores", "Per-module breakdown")
        for sig in sorted(report.signals, key=lambda s: s.score):
            signal_row(sig.name, sig.score, sig.severity, sig.description)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Evidence chain ────────────────────────────────────────────
    section_header("Evidence Chain", "Forensic findings in order of severity")
    evidence_chain(report.evidence_chain)

    # ── Presenter note ────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    with st.expander("📋  Presenter Notes", expanded=False):
        st.markdown(f"""
        <div style="background:#080C1A;border:0.5px solid #1A2A4A;border-radius:6px;
                    padding:1rem;font-family:'Rajdhani',sans-serif;font-size:0.95rem;
                    color:#A8C4D8;line-height:1.7;">
          {scenario.presenter_note}
        </div>
        """, unsafe_allow_html=True)

    # ── Signal bar chart ──────────────────────────────────────────
    section_header("Bar Analysis", "All signal scores")
    bar_fig = build_signal_bars(report.signals)
    st.plotly_chart(bar_fig, use_container_width=True, config={"displayModeBar": False})


def _render_demo_heatmap(verdict: str, trust: float):
    """Render a synthetic heatmap visualization for demo purposes."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.ndimage import gaussian_filter
    import io

    rng = np.random.default_rng(seed=42)
    h, w = 200, 320

    # Base noise
    base = rng.random((h, w)).astype(np.float32) * 0.3

    # Add hotspots based on verdict
    suspicion = (100 - trust) / 100.0
    n_spots = {"MANIPULATED": 4, "SUSPICIOUS": 2, "AUTHENTIC": 0}.get(verdict, 1)

    for _ in range(n_spots):
        cx = rng.integers(w // 4, 3 * w // 4)
        cy = rng.integers(h // 4, 3 * h // 4)
        r  = rng.integers(20, 60)
        Y, X = np.ogrid[:h, :w]
        dist = np.sqrt((X - cx)**2 + (Y - cy)**2)
        spot = np.clip(1 - dist / r, 0, 1) * suspicion
        base = np.clip(base + spot, 0, 1)

    heat = gaussian_filter(base, sigma=4)

    fig, ax = plt.subplots(figsize=(6, 3.2))
    fig.patch.set_facecolor("#04060F")
    ax.set_facecolor("#04060F")
    im = ax.imshow(heat, cmap="RdYlGn_r", vmin=0, vmax=1, aspect="auto")
    cbar = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.03)
    cbar.set_label("Risk Level", color="#5A7A9A", fontsize=7, fontfamily="monospace")
    plt.setp(cbar.ax.yaxis.get_ticklabels(), color="#5A7A9A", fontsize=7)
    ax.set_title(f"DEMO HEATMAP · {verdict}",
                 color="#00D4FF", fontsize=8, fontfamily="monospace", pad=5)
    ax.axis("off")
    fig.tight_layout(pad=1.0)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    st.image(buf.read(), use_container_width=True)
