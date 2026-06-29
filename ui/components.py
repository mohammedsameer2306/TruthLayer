"""
TruthLayer — UI Components (Windows-safe)
"""
from __future__ import annotations
from pathlib import Path
from typing import List
import streamlit as st


def _theme_vars(theme: str) -> str:
    if theme == "light":
        return """
        :root, [data-testid="stAppViewContainer"] {
          --bg-deep: #f4f0ff;
          --bg-panel: #ebe4f8;
          --bg-card: #ffffff;
          --bg-card-hover: #f8f5ff;
          --text-primary: #0c0618;
          --text-secondary: #3d2a5c;
          --text-muted: #6b5a8a;
          --border: #c8b8e8;
          --border-bright: #9b7fd4;
          --glow-cyan: rgba(0, 240, 255, 0.12);
          --glow-magenta: rgba(255, 0, 170, 0.10);
        }
        """
    return ""


def inject_css():
    theme = st.session_state.get("theme", "dark")
    try:
        from config import ASSETS_DIR
        css_path = ASSETS_DIR / "styles.css"
    except Exception:
        css_path = Path("assets/styles.css")
    try:
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()
        theme_css = _theme_vars(theme)
        st.markdown(
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family='
            'Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,400,0,0&display=swap" />',
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<style>{css}{theme_css}</style>",
            unsafe_allow_html=True,
        )
    except Exception:
        # Inline fallback CSS if file read fails
        st.markdown("""<style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@300;400;500&family=Orbitron:wght@400;700;900&family=Rajdhani:wght@400;500;600;700&display=swap');
        html,body,[data-testid="stAppViewContainer"]{background:#06000f!important;color:#f0e8ff!important;}
        section[data-testid="stSidebar"]{background:#0c0618!important;border-right:1px solid #2a1048!important;}
        .tl-card{background:#120a22;border:1px solid #2a1048;border-radius:8px;padding:1.25rem;position:relative;overflow:hidden;}
        .tl-card::before{content:'';position:absolute;top:0;left:0;right:0;height:2px;background:linear-gradient(90deg,transparent,#FF00AA,#00F0FF,transparent);opacity:0.7;}
        .tl-metric{background:#120a22;border:1px solid #2a1048;border-radius:8px;padding:1rem 1.25rem;}
        [data-testid="stButton"]>button{background:transparent!important;border:1px solid #00F0FF!important;color:#00F0FF!important;font-family:'IBM Plex Mono',monospace!important;font-size:0.72rem!important;letter-spacing:0.12em!important;text-transform:uppercase!important;border-radius:4px!important;}
        [data-testid="stButton"]>button:hover{background:rgba(255,0,170,0.08)!important;}
        </style>""", unsafe_allow_html=True)


def navbar():
    theme = st.session_state.get("theme", "dark")
    is_dark = theme == "dark"
    text_primary = "#E8F4FD" if is_dark else "#0c0618"
    text_muted = "#8a6ab8" if is_dark else "#6b5a8a"
    border = "#2a1048" if is_dark else "#c8b8e8"

    col_brand, col_toggle = st.columns([5, 1])
    with col_brand:
        st.markdown(f"""
        <div class="tl-navbar tl-fade-in" style="display:flex;align-items:center;gap:0.6rem;
                    padding:0.5rem 0;margin-bottom:0;border-bottom:none;">
          <div class="tl-logo-icon" style="width:38px;height:38px;background:linear-gradient(135deg,#00F0FF,#FF00AA);
                      border-radius:6px;display:flex;align-items:center;justify-content:center;
                      color:#fff;font-size:1rem;box-shadow:0 0 20px rgba(255,0,170,0.45),0 0 12px rgba(0,240,255,0.35);">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <polygon points="12,2 20,8 20,16 12,22 4,16 4,8"/>
            </svg>
          </div>
          <div>
            <div style="font-family:'Orbitron',monospace;font-size:1.35rem;font-weight:700;
                        letter-spacing:0.1em;color:{text_primary};text-shadow:0 0 24px rgba(0,240,255,0.25);">
              TruthLayer
            </div>
            <div style="font-family:'IBM Plex Mono',monospace;font-size:0.58rem;color:{text_muted};
                        letter-spacing:0.14em;text-transform:uppercase;">
              AI FORENSICS &nbsp;&#183;&nbsp; AUTHENTICITY &nbsp;&#183;&nbsp; INTELLIGENCE
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)
    with col_toggle:
        st.markdown('<div class="tl-theme-toggle-wrap">', unsafe_allow_html=True)
        icon = "☀" if is_dark else "☽"
        label = "Light mode" if is_dark else "Dark mode"
        if st.button(icon, key="tl_theme_toggle", help=label, use_container_width=True):
            st.session_state.theme = "light" if is_dark else "dark"
            rerun = getattr(st, "rerun", None) or getattr(st, "experimental_rerun", None)
            if rerun:
                rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        f'<div style="border-bottom:1px solid {border};margin-bottom:1.25rem;"></div>',
        unsafe_allow_html=True,
    )


def hero_section():
    st.markdown("""
    <div class="tl-hero tl-grid-bg tl-fade-in" style="text-align:center;padding:3rem 2rem 2.5rem;position:relative;">
      <div style="font-family:'IBM Plex Mono',monospace;font-size:0.72rem;color:#8a6ab8;
                  letter-spacing:0.28em;text-transform:uppercase;margin-bottom:1rem;">
        <span style="color:#00F0FF;">AI</span> &nbsp;&#183;&nbsp;
        <span style="color:#FF00AA;">FORENSICS</span> &nbsp;&#183;&nbsp;
        <span style="color:#FFE600;">AUTHENTICITY</span> &nbsp;&#183;&nbsp;
        <span style="color:#39FF14;">INTELLIGENCE</span>
      </div>
      <h1 class="tl-hero-title tl-shimmer-text" style="font-family:'Orbitron',monospace;font-size:3rem;font-weight:900;
                 letter-spacing:0.12em;background:linear-gradient(135deg,#FFFFFF 20%,#00F0FF 50%,#FF00AA 85%);
                 -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                 background-clip:text;margin-bottom:0.5rem;">TruthLayer</h1>
      <p style="font-family:'Rajdhani',sans-serif;font-size:1.05rem;color:#A8C4D8;
                max-width:560px;margin:0 auto 2rem auto;line-height:1.6;">
        Advanced digital forensics platform for detecting manipulated media.<br>
        Powered by multi-vector AI analysis, explainable heatmaps, and trust scoring.
      </p>
    </div>
    """, unsafe_allow_html=True)


def section_header(title: str, subtitle: str = ""):
    sub_html = f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:0.65rem;color:#5A7A9A;letter-spacing:0.12em;margin-top:0.2rem;">{subtitle}</div>' if subtitle else ""
    st.markdown(f"""
    <div style="margin:1.5rem 0 0.8rem 0;">
      <div style="font-family:'IBM Plex Mono',monospace;font-size:0.58rem;color:#00D4FF;
                  letter-spacing:0.22em;text-transform:uppercase;margin-bottom:0.2rem;">&#9656; MODULE</div>
      <div style="font-family:'Orbitron',monospace;font-size:1.1rem;font-weight:600;
                  color:#E8F4FD;letter-spacing:0.06em;">{title.upper()}</div>
      {sub_html}
    </div>
    """, unsafe_allow_html=True)


def metric_card(label: str, value: str, sub: str = "", color: str = "cyan"):
    color_map = {
        "cyan":   ("#00D4FF", "rgba(0,212,255,0.08)"),
        "green":  ("#00FF88", "rgba(0,255,136,0.08)"),
        "red":    ("#FF2D55", "rgba(255,45,85,0.10)"),
        "amber":  ("#FFB800", "rgba(255,184,0,0.08)"),
        "purple": ("#BD00FF", "rgba(189,0,255,0.08)"),
    }
    c, bg = color_map.get(color, color_map["cyan"])
    sub_html = f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:0.62rem;color:#5A7A9A;">{sub}</div>' if sub else ""
    border_colors = {"cyan":"#00D4FF","green":"#00FF88","red":"#FF2D55","amber":"#FFB800","purple":"#BD00FF"}
    bc = border_colors.get(color, "#00D4FF")
    st.markdown(f"""
    <div style="background:{bg};border:1px solid #1A2A4A;border-top:2px solid {bc};
                border-radius:8px;padding:1rem 1.25rem;">
      <div style="font-family:'IBM Plex Mono',monospace;font-size:0.6rem;color:#5A7A9A;
                  letter-spacing:0.18em;text-transform:uppercase;margin-bottom:0.25rem;">{label}</div>
      <div style="font-family:'Orbitron',monospace;font-size:2.2rem;font-weight:700;
                  line-height:1;color:{c};margin-bottom:0.25rem;">{value}</div>
      {sub_html}
    </div>
    """, unsafe_allow_html=True)


def verdict_banner(verdict: str, trust_score: float, synthetic_prob: float):
    cls_map = {
        "AUTHENTIC":   ("authentic",   "#00FF88", "&#10003;"),
        "SUSPICIOUS":  ("suspicious",  "#FFB800", "&#9888;"),
        "MANIPULATED": ("manipulated", "#FF2D55", "&#10007;"),
    }
    cls, color, icon = cls_map.get(verdict, ("suspicious", "#FFB800", "?"))
    bg_map = {"authentic":"rgba(0,255,136,0.08)","suspicious":"rgba(255,184,0,0.08)","manipulated":"rgba(255,45,85,0.10)"}
    border_map = {"authentic":"rgba(0,255,136,0.3)","suspicious":"rgba(255,184,0,0.3)","manipulated":"rgba(255,45,85,0.35)"}
    bg = bg_map.get(cls,"rgba(255,184,0,0.08)")
    bd = border_map.get(cls,"rgba(255,184,0,0.3)")
    extra = " tl-critical-alert" if verdict == "MANIPULATED" else " tl-verdict-pulse"
    st.markdown(f"""
    <div class="tl-verdict {cls}{extra}" style="display:flex;align-items:center;justify-content:space-between;
                padding:1rem 1.5rem;border-radius:8px;margin:1rem 0;
                background:{bg};border:1px solid {bd};">
      <div>
        <div style="font-family:'IBM Plex Mono',monospace;font-size:0.62rem;
                    letter-spacing:0.2em;text-transform:uppercase;margin-bottom:0.2rem;
                    color:{color};opacity:0.7;">Analysis Verdict</div>
        <div style="font-family:'Orbitron',monospace;font-size:1.6rem;font-weight:700;
                    letter-spacing:0.1em;color:{color};">{icon} {verdict}</div>
      </div>
      <div style="text-align:right;">
        <div style="font-family:'IBM Plex Mono',monospace;font-size:0.62rem;
                    color:#5A7A9A;letter-spacing:0.12em;">SYNTHETIC PROBABILITY</div>
        <div style="font-family:'Orbitron',monospace;font-size:2rem;font-weight:700;
                    color:{color};">{synthetic_prob:.0f}%</div>
      </div>
    </div>
    """, unsafe_allow_html=True)


def evidence_chain(items: List[str]):
    if not items:
        return
    items_html = ""
    for item in items:
        if item.startswith("\u26a0") or item.startswith("\u2691"):
            cls = "color:#FF2D55;"
        elif item.startswith("\u25cb"):
            cls = "color:#FFB800;"
        elif item.startswith("  \u2514"):
            cls = "color:#5A7A9A;"
        else:
            cls = "color:#00FF88;"
        items_html += f'<div style="padding:0.3rem 0;border-bottom:1px solid rgba(26,42,74,0.5);font-size:0.72rem;{cls}">{item}</div>'
    st.markdown(f"""
    <div style="background:#080C1A;border:1px solid #1A2A4A;border-radius:6px;
                padding:1rem;font-family:'IBM Plex Mono',monospace;">
      <div style="font-size:0.58rem;color:#00D4FF;letter-spacing:0.2em;
                  text-transform:uppercase;margin-bottom:0.6rem;">EVIDENCE CHAIN</div>
      {items_html}
    </div>
    """, unsafe_allow_html=True)


def metadata_flag_card(flag: str, description: str, severity: str):
    sev_color = {"CRITICAL":"#FF2D55","HIGH":"#FFB800","MEDIUM":"#00D4FF","LOW":"#00FF88"}.get(severity,"#5A7A9A")
    badge_bg  = {"CRITICAL":"rgba(255,45,85,0.15)","HIGH":"rgba(255,184,0,0.12)",
                 "MEDIUM":"rgba(0,212,255,0.10)","LOW":"rgba(0,255,136,0.10)"}.get(severity,"rgba(90,122,154,0.15)")
    st.markdown(f"""
    <div style="display:flex;align-items:flex-start;gap:0.75rem;padding:0.6rem 0.8rem;
                background:#0C1224;border:1px solid #1A2A4A;border-radius:6px;
                margin-bottom:0.4rem;border-left:3px solid {sev_color};">
      <div style="flex:1;">
        <div style="font-family:'IBM Plex Mono',monospace;font-size:0.65rem;
                    color:{sev_color};letter-spacing:0.08em;">{flag.upper()}</div>
        <div style="font-family:'Rajdhani',sans-serif;font-size:0.85rem;
                    color:#A8C4D8;margin-top:0.15rem;">{description}</div>
      </div>
      <span style="background:{badge_bg};color:{sev_color};border:1px solid {sev_color}40;
                   font-family:'IBM Plex Mono',monospace;font-size:0.6rem;padding:2px 6px;
                   border-radius:3px;text-transform:uppercase;letter-spacing:0.08em;
                   white-space:nowrap;">{severity}</span>
    </div>
    """, unsafe_allow_html=True)


def signal_row(name: str, score: float, severity: str, description: str):
    sev_color = {"CRITICAL":"#FF2D55","HIGH":"#FFB800","MEDIUM":"#00D4FF","LOW":"#00FF88","INFO":"#5A7A9A"}.get(severity,"#5A7A9A")
    bar_color = "#00FF88" if score >= 68 else "#FFB800" if score >= 38 else "#FF2D55"
    badge_bg  = {"CRITICAL":"rgba(255,45,85,0.15)","HIGH":"rgba(255,184,0,0.12)",
                 "MEDIUM":"rgba(0,212,255,0.10)","LOW":"rgba(0,255,136,0.10)","INFO":"rgba(90,122,154,0.15)"}.get(severity,"rgba(90,122,154,0.15)")
    bar_width = max(2, score)
    st.markdown(f"""
    <div class="tl-signal-row tl-fade-in" style="padding:0.6rem 0.8rem;background:#0C1224;border:1px solid #1A2A4A;
                border-radius:6px;margin-bottom:0.4rem;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">
        <div>
          <span style="font-family:'IBM Plex Mono',monospace;font-size:0.68rem;
                       color:#E8F4FD;letter-spacing:0.05em;">{name.replace("_"," ").upper()}</span>
          <span style="font-family:'Rajdhani',sans-serif;font-size:0.78rem;
                       color:#5A7A9A;margin-left:0.5rem;">{description}</span>
        </div>
        <div style="display:flex;align-items:center;gap:0.5rem;">
          <span style="font-family:'Orbitron',monospace;font-size:1rem;
                       color:{bar_color};font-weight:700;">{score:.0f}%</span>
          <span style="background:{badge_bg};color:{sev_color};border:1px solid {sev_color}40;
                       font-family:'IBM Plex Mono',monospace;font-size:0.6rem;padding:2px 6px;
                       border-radius:3px;text-transform:uppercase;">{severity}</span>
        </div>
      </div>
      <div style="height:3px;background:#1A2A4A;border-radius:2px;overflow:hidden;">
        <div style="height:100%;width:{bar_width}%;background:{bar_color};
                    box-shadow:0 0 6px {bar_color}40;"></div>
      </div>
    </div>
    """, unsafe_allow_html=True)


def badge(text: str, level: str = "info") -> str:
    color_map = {"critical":"#FF2D55","high":"#FFB800","medium":"#00D4FF","low":"#00FF88","info":"#5A7A9A"}
    c = color_map.get(level.lower(), "#5A7A9A")
    return f'<span style="background:rgba(0,0,0,0.3);color:{c};border:1px solid {c}40;font-family:\'IBM Plex Mono\',monospace;font-size:0.6rem;padding:2px 6px;border-radius:3px;text-transform:uppercase;">{text}</span>'


def footer():
    st.markdown("""
    <div style="margin-top:3rem;padding-top:1rem;border-top:1px solid #1A2A4A;
                text-align:center;font-family:'IBM Plex Mono',monospace;font-size:0.58rem;
                color:#5A7A9A;letter-spacing:0.12em;">
      AI FORENSICS &nbsp;&#183;&nbsp; AUTHENTICITY &nbsp;&#183;&nbsp; INTELLIGENCE<br>
      <span style="color:#00F0FF;">AI-assisted analysis. For reference only.</span>
    </div>
    """, unsafe_allow_html=True)
