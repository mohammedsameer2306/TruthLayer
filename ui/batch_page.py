"""
TruthLayer — Batch Analysis Page
"""
from __future__ import annotations
import html
import uuid
import time
from pathlib import Path

import streamlit as st

from config import SUPPORTED_IMAGES, SUPPORTED_VIDEOS, SUPPORTED_AUDIO, UPLOADS_DIR, MAX_UPLOAD_MB
from ui.components import section_header, metric_card, inject_css


def render_batch_page():
    inject_css()
    section_header("Batch Analysis", "Analyze multiple media files in one operation")

    ALL_TYPES = (
        [e.strip(".") for e in SUPPORTED_IMAGES]
        + [e.strip(".") for e in SUPPORTED_VIDEOS]
        + [e.strip(".") for e in SUPPORTED_AUDIO]
    )

    st.markdown(
        '<div class="tl-upload-label">SELECT MULTIPLE FILES</div>',
        unsafe_allow_html=True,
    )
    uploaded_files = st.file_uploader(
        "Upload batch files",
        type=ALL_TYPES,
        accept_multiple_files=True,
        label_visibility="collapsed",
        key="batch_media_upload",
    )

    if not uploaded_files:
        _render_batch_landing()
        return

    st.markdown(
        f'<div class="tl-queue-header">'
        f'{len(uploaded_files)} file(s) queued</div>',
        unsafe_allow_html=True,
    )
    _render_file_queue(uploaded_files)

    st.markdown("<br>", unsafe_allow_html=True)
    col_run, col_clear, _ = st.columns([1, 1, 4])
    with col_run:
        run_clicked = st.button("RUN BATCH ANALYSIS", type="primary", use_container_width=True)
    with col_clear:
        if st.button("CLEAR QUEUE", use_container_width=True):
            st.rerun()

    if run_clicked:
        _run_batch(uploaded_files)


def _render_batch_landing():
    st.markdown(
        """
    <div class="tl-upload-zone" style="text-align:center;padding:3rem 2rem;margin-top:1rem;">
      <div style="font-family:'Orbitron',monospace;font-size:0.95rem;color:#E8F4FD;margin-bottom:0.5rem;">
        Batch Forensic Mode
      </div>
      <div style="font-family:'IBM Plex Mono',monospace;font-size:0.68rem;color:#5A7A9A;max-width:420px;margin:0 auto;line-height:1.8;">
        Upload multiple images, videos, or audio files. Each file is scored with the same ML + forensic pipeline as single analysis.
      </div>
    </div>
    """,
        unsafe_allow_html=True,
    )


def _render_file_queue(files):
    for i, f in enumerate(files[:20]):
        ext = Path(f.name).suffix.lower()
        kind = "IMAGE" if ext in SUPPORTED_IMAGES else "VIDEO" if ext in SUPPORTED_VIDEOS else "AUDIO" if ext in SUPPORTED_AUDIO else "FILE"
        size = round(f.size / 1024, 1)
        safe_name = html.escape(f.name)
        st.markdown(
            f"""
            <div class="tl-queue-row">
              <div>
                <div class="tl-queue-name">{safe_name}</div>
                <div class="tl-queue-meta">{size} KB · {ext.upper()} · {kind}</div>
              </div>
              <div class="tl-queue-badge">#{i + 1:02d} QUEUED</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _run_batch(files):
    files = files[:20]
    results = []

    try:
        from database.db import TruthLayerDB
        db = TruthLayerDB()
    except Exception:
        db = None

    st.markdown("---")
    section_header("Batch Processing", f"Analyzing {len(files)} file(s)...")
    progress_bar = st.progress(0)
    status_area = st.container()

    batch_start = time.time()
    with status_area:
        for i, uploaded in enumerate(files):
            fname = uploaded.name
            slot = st.empty()
            if uploaded.size / (1024 * 1024) > MAX_UPLOAD_MB:
                slot.warning(f"{fname}: skipped (over {MAX_UPLOAD_MB} MB)")
                continue

            slot.info(f"{fname}: analyzing...")
            try:
                from core.analyzer import ForensicsOrchestrator

                fpath = UPLOADS_DIR / f"{uuid.uuid4().hex[:8]}_{fname}"
                fpath.write_bytes(uploaded.getbuffer())
                orch = ForensicsOrchestrator(str(fpath))
                result = orch.analyze()
                result["filename"] = fname
                report = result["report"]
                aid = uuid.uuid4().hex[:8].upper()
                if db:
                    try:
                        db.save_analysis(aid, result)
                    except Exception:
                        pass
                results.append(
                    {
                        "id": aid,
                        "filename": fname,
                        "verdict": report.verdict,
                        "trust": report.trust_score,
                        "synth": report.synthetic_probability,
                        "risk": report.risk_level,
                        "conf": report.confidence_overall,
                        "timing": result.get("timing_ms", 0),
                    }
                )
                if report.verdict == "AUTHENTIC":
                    slot.success(f"{fname}: {report.verdict} · {report.trust_score:.0f}% trust")
                elif report.verdict == "SUSPICIOUS":
                    slot.warning(f"{fname}: {report.verdict} · {report.trust_score:.0f}% trust")
                else:
                    slot.error(f"{fname}: {report.verdict} · {report.trust_score:.0f}% trust")
            except Exception as e:
                results.append(
                    {
                        "id": "ERR",
                        "filename": fname,
                        "verdict": "ERROR",
                        "trust": 0,
                        "synth": 0,
                        "risk": "UNKNOWN",
                        "conf": 0,
                        "timing": 0,
                    }
                )
                slot.error(f"{fname}: error — {str(e)[:80]}")
            progress_bar.progress((i + 1) / len(files))

    batch_ms = round((time.time() - batch_start) * 1000, 1)
    progress_bar.empty()
    st.markdown("---")
    _render_batch_summary(results, batch_ms)


def _render_batch_summary(results, batch_ms):
    import plotly.graph_objects as go
    import pandas as pd

    section_header("Batch Results", f"{len(results)} file(s) in {batch_ms / 1000:.1f}s")
    valid = [r for r in results if r["verdict"] != "ERROR"]
    n_manip = sum(1 for r in valid if r["verdict"] == "MANIPULATED")
    n_susp = sum(1 for r in valid if r["verdict"] == "SUSPICIOUS")
    n_auth = sum(1 for r in valid if r["verdict"] == "AUTHENTIC")
    avg_t = sum(r["trust"] for r in valid) / len(valid) if valid else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Processed", str(len(results)), f"{len(results) - len(valid)} errors", "cyan")
    with c2:
        metric_card("Manipulated", str(n_manip), f"of {len(valid)} analyzed", "red")
    with c3:
        metric_card("Suspicious", str(n_susp), "borderline", "amber")
    with c4:
        metric_card("Avg Trust", f"{avg_t:.0f}%", "batch average", "green" if avg_t >= 60 else "red")

    st.markdown("<br>", unsafe_allow_html=True)
    col_chart, col_table = st.columns([1, 2])

    with col_chart:
        if valid:
            fig = go.Figure(
                go.Pie(
                    labels=["Authentic", "Suspicious", "Manipulated"],
                    values=[max(n_auth, 0), max(n_susp, 0), max(n_manip, 0)],
                    hole=0.6,
                    marker=dict(
                        colors=["#00FF88", "#FFB800", "#FF2D55"],
                        line=dict(color="#04060F", width=2),
                    ),
                    textinfo="percent+value",
                    textfont=dict(color="#E8F4FD", size=9, family="IBM Plex Mono"),
                )
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
                height=200,
                margin=dict(l=5, r=5, t=5, b=5),
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with col_table:
        for r in sorted(valid, key=lambda x: x["trust"], reverse=True):
            v_color = {
                "AUTHENTIC": "#00FF88",
                "SUSPICIOUS": "#FFB800",
                "MANIPULATED": "#FF2D55",
            }.get(r["verdict"], "#5A7A9A")
            safe_name = html.escape(r["filename"])
            bar_w = max(2, int(r["trust"]))
            st.markdown(
                f"""
                <div class="tl-batch-row" style="border-left-color:{v_color};">
                  <div style="flex:1;min-width:0">
                    <div class="tl-queue-name">{safe_name}</div>
                    <div class="tl-batch-bar"><div style="width:{bar_w}%;background:{v_color}"></div></div>
                  </div>
                  <div style="text-align:right;flex-shrink:0;">
                    <div style="font-family:'Orbitron',monospace;font-size:0.85rem;color:{v_color};font-weight:600;">{r['trust']:.0f}%</div>
                    <div style="font-family:'IBM Plex Mono',monospace;font-size:0.58rem;color:#5A7A9A;">{r['verdict']}</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if results:
        st.markdown("<br>", unsafe_allow_html=True)
        df = pd.DataFrame(results)
        st.download_button(
            "EXPORT BATCH CSV",
            data=df.to_csv(index=False),
            file_name=f"truthlayer_batch_{int(time.time())}.csv",
            mime="text/csv",
            use_container_width=False,
        )
