"""
TruthLayer — Main Application
All heavy imports are LAZY (inside functions only).
Run: streamlit run app.py
"""
import sys
from pathlib import Path
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

st.set_page_config(
    page_title="TruthLayer — AI Forensics",
    page_icon="*",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Only safe lightweight imports at top level
from config import SUPPORTED_IMAGES, SUPPORTED_VIDEOS, SUPPORTED_AUDIO, UPLOADS_DIR, MAX_UPLOAD_MB
from ui.components import (inject_css, navbar, hero_section, section_header,
    metric_card, verdict_banner, evidence_chain, metadata_flag_card, signal_row, footer)


def _init():
    defaults = {
        "analysis_result": None,
        "analyzed": False,
        "analysis_id": None,
        "history": [],
        "theme": "dark",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
_init()


def render_sidebar():
    with st.sidebar:
        st.markdown("""
        <div class="tl-sidebar-brand">
          <div class="tl-sidebar-logo">TL</div>
          <div>
            <div class="tl-sidebar-title">TruthLayer</div>
            <div class="tl-sidebar-tag">Forensics</div>
          </div>
        </div>
        <div class="tl-sidebar-divider"></div>
        """, unsafe_allow_html=True)

        from ui.navigation import render_nav
        page = render_nav()

        st.markdown('<div class="tl-sidebar-divider tl-sidebar-divider--spaced"></div>', unsafe_allow_html=True)
        n = len(st.session_state.history)
        st.markdown(
            f'<div class="tl-sidebar-stat">'
            f'<span class="tl-sidebar-stat-icon">◉</span>'
            f'<span class="tl-sidebar-stat-label">Session scans</span>'
            f'<span class="tl-sidebar-stat-value">{n}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    return page


def render_dashboard():
    hero_section()
    st.markdown("---")
    section_header("Platform Capabilities", "Multi-vector forensic intelligence")
    c1,c2,c3,c4 = st.columns(4)
    with c1: metric_card("Detection Vectors","8","Distinct forensic domains","cyan")
    with c2: metric_card("Media Types","3","Image · Video · Audio","purple")
    with c3: metric_card("Explainability","XAI","Evidence chain + heatmaps","green")
    with c4: metric_card("Trust Scoring","100pt","Weighted multi-signal","amber")
    st.markdown("<br>", unsafe_allow_html=True)
    section_header("Analysis Modules","What TruthLayer detects")
    features = [
        ("ELA","Error Level Analysis","Re-compression differential reveals pixel-level manipulation zones."),
        ("FACE","Face Inconsistency","Blending artifacts, symmetry anomalies, GAN facial boundaries."),
        ("NOISE","Noise Forensics","Camera sensor noise — synthetic images have unnaturally uniform noise."),
        ("DCT","DCT Analysis","JPEG frequency anomalies expose double-compression and re-encoding."),
        ("META","Metadata Intelligence","EXIF integrity, AI software signatures, timestamp anomalies."),
        ("TRUST","Trust Scoring","Weighted fusion of all signals into a single 0-100 authenticity score."),
    ]
    for i in range(0, len(features), 3):
        cols = st.columns(3)
        for j, col in enumerate(cols):
            if i+j < len(features):
                tag, title, desc = features[i+j]
                with col:
                    st.markdown(f'<div class="tl-card"><div style="font-family:\'IBM Plex Mono\',monospace;font-size:0.65rem;color:#00D4FF;letter-spacing:0.15em;margin-bottom:0.5rem;">{tag}</div><div style="font-family:\'Rajdhani\',sans-serif;font-size:1rem;font-weight:600;color:#E8F4FD;margin-bottom:0.4rem;">{title}</div><div style="font-family:\'Rajdhani\',sans-serif;font-size:.85rem;color:#5A7A9A;line-height:1.5;">{desc}</div></div>', unsafe_allow_html=True)


def render_analysis():
    import uuid
    try:
        from PIL import Image as PILImage
        pil_available = True
    except ImportError:
        pil_available = False

    section_header("Forensic Analysis","Upload media for AI-powered authenticity verification")
    all_types = [e.strip(".") for e in SUPPORTED_IMAGES+SUPPORTED_VIDEOS+SUPPORTED_AUDIO]
    st.markdown('<div class="tl-upload-label">SELECT MEDIA FILE</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader(
        "Upload image, video, or audio",
        type=all_types,
        label_visibility="collapsed",
        key="analyze_media_upload",
    )

    if uploaded:
        size_mb = uploaded.size / (1024 * 1024)
        if size_mb > MAX_UPLOAD_MB:
            st.error(f"File exceeds {MAX_UPLOAD_MB} MB limit ({size_mb:.1f} MB). Choose a smaller file.")
            return
        ext   = Path(uploaded.name).suffix.lower()
        fpath = UPLOADS_DIR / f"{uuid.uuid4().hex[:8]}_{uploaded.name}"
        fpath.write_bytes(uploaded.getbuffer())
        size_kb = round(fpath.stat().st_size/1024, 1)

        col_prev, col_meta = st.columns([1,1])
        with col_prev:
            st.markdown('<div style="font-family:\'IBM Plex Mono\',monospace;font-size:.6rem;color:#5A7A9A;letter-spacing:.15em;text-transform:uppercase;margin-bottom:.4rem;">&#9656; PREVIEW</div>', unsafe_allow_html=True)
            if ext in SUPPORTED_IMAGES and pil_available:
                st.image(PILImage.open(fpath), use_container_width=True)
            else:
                icon = "VIDEO" if ext in SUPPORTED_VIDEOS else "AUDIO" if ext in SUPPORTED_AUDIO else "FILE"
                st.markdown(f'<div style="background:#0C1224;border:1px solid #1A2A4A;border-radius:8px;padding:2rem;text-align:center;"><div style="font-family:\'Orbitron\',monospace;font-size:1.2rem;color:#00D4FF;">{icon}</div><div style="font-family:\'IBM Plex Mono\',monospace;font-size:.72rem;color:#5A7A9A;margin-top:.5rem;">{uploaded.name}</div></div>', unsafe_allow_html=True)
        with col_meta:
            st.markdown(f'<div style="background:#0C1224;border:1px solid #1A2A4A;border-radius:8px;padding:1rem;font-family:\'IBM Plex Mono\',monospace;font-size:.68rem;"><table style="width:100%;border-collapse:collapse;"><tr><td style="color:#5A7A9A;padding:.3rem 0;">Filename</td><td style="color:#E8F4FD;">{uploaded.name}</td></tr><tr><td style="color:#5A7A9A;padding:.3rem 0;">Size</td><td style="color:#E8F4FD;">{size_kb} KB</td></tr><tr><td style="color:#5A7A9A;padding:.3rem 0;">Type</td><td style="color:#00D4FF;">{ext.upper()}</td></tr><tr><td style="color:#5A7A9A;padding:.3rem 0;">Status</td><td style="color:#00FF88;">&#9679; Ready</td></tr></table></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        col_btn,_ = st.columns([1,3])
        with col_btn:
            if st.button("RUN FORENSIC ANALYSIS", type="primary", use_container_width=True):
                _run_analysis(str(fpath), uploaded.name)

    if st.session_state.analyzed and st.session_state.analysis_result:
        st.markdown("---")
        _render_results(st.session_state.analysis_result)


def _run_analysis(fpath, filename):
    import uuid
    progress_bar = st.progress(0)
    status_txt   = st.empty()

    def update(step, pct):
        progress_bar.progress(pct)
        status_txt.markdown(f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:.68rem;color:#00D4FF;letter-spacing:.1em;text-align:center;padding:.3rem;">{step.upper()}</div>', unsafe_allow_html=True)

    update("Initializing forensic pipeline...", 5)
    try:
        from core.analyzer import ForensicsOrchestrator
        orch   = ForensicsOrchestrator(fpath)
        result = orch.analyze(progress_callback=update)
        result["filename"] = filename
        aid = uuid.uuid4().hex[:8].upper()
        st.session_state.analysis_result = result
        st.session_state.analyzed        = True
        st.session_state.analysis_id     = aid
        try:
            from database.db import TruthLayerDB
            TruthLayerDB().save_analysis(aid, result)
        except Exception:
            pass
        report = result["report"]
        st.session_state.history.append({
            "id":aid,"filename":filename,
            "verdict":report.verdict,"trust":report.trust_score,
            "timing":result.get("timing_ms",0),
        })
        progress_bar.empty()
        status_txt.empty()
    except Exception as e:
        progress_bar.empty()
        status_txt.empty()
        st.error(f"Analysis error: {e}")
        with st.expander("Show full error"):
            st.exception(e)


def _render_results(result):
    report   = result["report"]
    metadata = result.get("metadata", {})
    heatmaps = result.get("heatmaps", {})
    an_id    = st.session_state.analysis_id

    st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:center;padding:.6rem 1rem;background:#080C1A;border:1px solid #1A2A4A;border-radius:6px;margin-bottom:1rem;font-family:\'IBM Plex Mono\',monospace;font-size:.62rem;color:#5A7A9A;">ID: <span style="color:#00D4FF;">#{an_id}</span> &nbsp;|&nbsp; <span style="color:#E8F4FD;">{result.get("filename","")}</span> &nbsp;|&nbsp; <span style="color:#00FF88;">{result.get("timing_ms",0):.0f}ms</span></div>', unsafe_allow_html=True)

    verdict_banner(report.verdict, report.trust_score, report.synthetic_probability)

    c = "green" if report.trust_score >= 68 else "amber" if report.trust_score >= 38 else "red"
    rc= {"LOW":"green","MEDIUM":"amber","HIGH":"red","CRITICAL":"red"}.get(report.risk_level,"amber")
    m1,m2,m3,m4 = st.columns(4)
    with m1: metric_card("Trust Score",    f"{report.trust_score:.0f}%",           "Authenticity",    c)
    with m2: metric_card("Synthetic Prob", f"{report.synthetic_probability:.0f}%", "Manipulation",    c)
    with m3: metric_card("Risk Level",     report.risk_level,                      "Threat class",    rc)
    with m4: metric_card("Confidence",     f"{report.confidence_overall*100:.0f}%","Model certainty","cyan")

    st.markdown("<br>", unsafe_allow_html=True)
    tab1,tab2,tab3,tab4 = st.tabs(["Heatmaps","Signals","Metadata","Report"])

    with tab1:
        section_header("Forensic Heatmaps","Visual anomaly detection")
        if heatmaps:
            for key, label in [("composite","COMPOSITE OVERLAY"),("ela","ELA ANALYSIS"),("noise","NOISE MAP")]:
                if key in heatmaps:
                    st.markdown(f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:.6rem;color:#5A7A9A;letter-spacing:.12em;text-transform:uppercase;margin:.6rem 0 .3rem;">{label}</div>', unsafe_allow_html=True)
                    st.image(heatmaps[key], use_container_width=True)
        else:
            st.info("Heatmap visualization available for image files only.")

    with tab2:
        section_header("Signal Analysis","Multi-vector forensic breakdown")
        try:
            from core.trust_engine import build_trust_gauge, build_signal_radar
            col_r,col_g = st.columns(2)
            with col_r:
                st.plotly_chart(build_signal_radar(report.signals),
                                use_container_width=True, config={"displayModeBar":False})
            with col_g:
                st.plotly_chart(build_trust_gauge(report.trust_score, report.verdict),
                                use_container_width=True, config={"displayModeBar":False})
        except Exception as e:
            st.warning(f"Chart rendering: {e}")
        st.markdown("---")
        for sig in sorted(report.signals, key=lambda s: s.score):
            signal_row(sig.name, sig.score, sig.severity, sig.description)
        st.markdown("<br>", unsafe_allow_html=True)
        evidence_chain(report.evidence_chain)

    with tab3:
        section_header("Metadata Intelligence","EXIF forensic analysis")
        for f in result.get("meta_flags",[]):
            metadata_flag_card(f["flag"], f["description"], f["severity"])
        meta_rows = result.get("metadata_rows",[])
        if meta_rows:
            try:
                import pandas as pd
                st.dataframe(pd.DataFrame(meta_rows)[["Field","Value","Status"]],
                             use_container_width=True, hide_index=True)
            except Exception:
                for row in meta_rows:
                    st.text(f"{row.get('Field','')}: {row.get('Value','')}")

    with tab4:
        section_header("Report","Complete analysis output")
        txt = _build_report_text(result, an_id)
        st.code(txt, language=None)
        c_txt, c_pdf = st.columns(2)
        with c_txt:
            st.download_button("EXPORT TXT", data=txt,
                file_name=f"truthlayer_{an_id}.txt", mime="text/plain", use_container_width=True)
        with c_pdf:
            try:
                from core.report_generator import generate_pdf_download, REPORTLAB_AVAILABLE
                hmap = heatmaps.get("composite") if heatmaps else None
                pdf_bytes, pdf_name = generate_pdf_download(report, metadata, hmap)
                mime = "application/pdf" if REPORTLAB_AVAILABLE else "text/plain"
                st.download_button(
                    "EXPORT PDF" if REPORTLAB_AVAILABLE else "EXPORT REPORT",
                    data=pdf_bytes,
                    file_name=f"truthlayer_{an_id}.pdf" if REPORTLAB_AVAILABLE else pdf_name,
                    mime=mime,
                    use_container_width=True,
                )
            except Exception as ex:
                st.caption(f"PDF export unavailable: {ex}")


def _build_report_text(result, an_id):
    r = result["report"]
    m = result.get("metadata",{})
    lines = [
        "=" * 58,
        f"  TRUTHLAYER FORENSIC REPORT  #{an_id}",
        "=" * 58, "",
        f"FILE:         {result.get('filename','--')}",
        f"MEDIA TYPE:   {r.media_type.upper()}",
        f"TIMING:       {result.get('timing_ms',0):.0f}ms", "",
        "-" * 58,
        f"VERDICT:              {r.verdict}",
        f"TRUST SCORE:          {r.trust_score:.1f} / 100",
        f"SYNTHETIC PROBABILITY:{r.synthetic_probability:.1f}%",
        f"RISK LEVEL:           {r.risk_level}",
        f"CONFIDENCE:           {r.confidence_overall*100:.1f}%",
        f"METADATA INTEGRITY:   {m.get('integrity_score','--')}%",
        "-" * 58, "",
        "SUMMARY:", r.summary, "",
        "FORENSIC SIGNALS:",
    ]
    for s in r.signals:
        lines.append(f"  [{s.severity:8s}] {s.name:25s} {s.score:5.1f}%")
        for ev in s.evidence[:2]:
            lines.append(f"              -- {ev}")
    lines += ["","EVIDENCE CHAIN:"] + r.evidence_chain
    if m.get("flags"):
        lines += ["","METADATA FLAGS:"] + [f"  * {f.replace('_',' ').upper()}" for f in m["flags"]]
    lines += ["","="*58,"  TRUTHLAYER v2.0.0  |  AI Forensics Platform",""]
    return "\n".join(lines)


def render_about():
    section_header("About TruthLayer","Platform architecture and forensic methodology")
    st.markdown('<div style="font-family:\'Rajdhani\',sans-serif;font-size:1rem;color:#A8C4D8;line-height:1.8;max-width:700px;"><p>TruthLayer is an AI-powered digital forensics platform that detects manipulated media through multi-vector forensic analysis — explaining why media is suspicious, not just whether it is.</p></div>', unsafe_allow_html=True)
    for title, desc in [
        ("Error Level Analysis","Re-saves at lower quality and measures compression differentials."),
        ("Noise Pattern Analysis","Camera sensors produce characteristic noise. GAN images have uniform noise."),
        ("DCT Frequency Analysis","Double-compression and AI generation leave distinctive JPEG anomalies."),
        ("Face Inconsistency","Analyzes blur, blending boundaries, and symmetry in face regions."),
        ("Copy-Move Detection","Block matching reveals duplicated regions from copy-paste forgery."),
        ("Metadata Forensics","EXIF integrity: missing data, AI software signatures, timestamp checks."),
    ]:
        st.markdown(f'<div style="padding:.75rem 1rem;background:#0C1224;border:1px solid #1A2A4A;border-left:3px solid #00D4FF;border-radius:6px;margin-bottom:.4rem;"><div style="font-family:\'IBM Plex Mono\',monospace;font-size:.72rem;color:#00D4FF;margin-bottom:.25rem;">{title}</div><div style="font-family:\'Rajdhani\',sans-serif;font-size:.88rem;color:#5A7A9A;">{desc}</div></div>', unsafe_allow_html=True)


def main():
    inject_css()
    navbar()
    page = render_sidebar()

    if   page == "Dashboard":     render_dashboard()
    elif page == "Analyze Media": render_analysis()
    elif page == "Batch Analysis":
        try:
            from ui.batch_page import render_batch_page
            render_batch_page()
        except Exception as e:
            st.error(f"Batch page error: {e}")
    elif page == "Demo Mode":
        try:
            from ui.demo_mode import render_demo_page
            render_demo_page()
        except Exception as e:
            st.error(f"Demo page error: {e}")
    elif page == "History":
        try:
            from ui.history_page import render_history_page
            render_history_page()
        except Exception as e:
            st.error(f"History page error: {e}")
    elif page == "About":
        render_about()

    footer()

if __name__ == "__main__":
    main()
