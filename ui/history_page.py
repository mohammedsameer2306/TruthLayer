"""
TruthLayer — History & Analytics Dashboard Page
All heavy imports are LAZY (inside functions) to prevent startup crashes.
"""
from __future__ import annotations
from typing import List, Dict
from datetime import datetime
import streamlit as st

from ui.components import section_header, metric_card, inject_css


def render_history_page():
    inject_css()
    section_header("Analysis History", "Persistent forensic intelligence log")

    try:
        from database.db import TruthLayerDB
        db      = TruthLayerDB()
        history = db.get_history(limit=200)
        stats   = db.get_stats()
    except Exception as e:
        st.error(f"Database error: {e}")
        history, stats = [], {}

    if not history:
        _render_empty_state()
        return

    _render_stats_row(stats)
    st.markdown("<br>", unsafe_allow_html=True)

    col_donut, col_trend = st.columns([1, 2])
    with col_donut:
        _render_verdict_donut(stats)
    with col_trend:
        _render_trust_trend(history)

    st.markdown("<br>", unsafe_allow_html=True)
    section_header("Analysis Log", "All forensic analyses")

    col_f1, col_f2, col_f3 = st.columns([2, 1, 1])
    with col_f1:
        search = st.text_input("Search filename", placeholder="Filter by filename...",
                               label_visibility="collapsed")
    with col_f2:
        verdict_filter = st.selectbox("Verdict",
            ["All", "MANIPULATED", "SUSPICIOUS", "AUTHENTIC"],
            label_visibility="collapsed")
    with col_f3:
        sort_by = st.selectbox("Sort by",
            ["Newest", "Oldest", "Lowest Trust", "Highest Trust"],
            label_visibility="collapsed")

    import pandas as pd
    df = pd.DataFrame(history)
    if search:
        df = df[df["filename"].str.contains(search, case=False, na=False)]
    if verdict_filter != "All":
        df = df[df["verdict"] == verdict_filter]
    sort_map = {
        "Newest":        ("created_at",  False),
        "Oldest":        ("created_at",  True),
        "Lowest Trust":  ("trust_score", True),
        "Highest Trust": ("trust_score", False),
    }
    col_s, asc = sort_map[sort_by]
    if col_s in df.columns:
        df = df.sort_values(col_s, ascending=asc).reset_index(drop=True)

    _render_history_table(df)

    st.markdown("<br>", unsafe_allow_html=True)
    col_exp, _ = st.columns([1, 4])
    with col_exp:
        csv = df[["id","filename","verdict","trust_score","risk_level","created_at"]].to_csv(index=False) if not df.empty else ""
        st.download_button(
            label="⬇ EXPORT CSV",
            data=csv,
            file_name=f"truthlayer_history_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    if not df.empty:
        st.markdown("<br>", unsafe_allow_html=True)
        _render_risk_breakdown(df)


def _render_empty_state():
    st.markdown("""
    <div style="text-align:center;padding:4rem 2rem;border:1px dashed #1A2A4A;border-radius:12px;">
      <div style="font-size:2rem;margin-bottom:1rem;">◈</div>
      <div style="font-family:'IBM Plex Mono',monospace;font-size:0.8rem;color:#5A7A9A;letter-spacing:0.1em;">
        No analysis history found.<br>
        <span style="color:#00D4FF;">Analyses you run are saved here automatically.</span>
      </div>
    </div>
    """, unsafe_allow_html=True)


def _render_stats_row(stats: dict):
    import pandas as pd
    total       = int(stats.get("total", 0) or 0)
    avg_trust   = float(stats.get("avg_trust", 0) or 0)
    manipulated = int(stats.get("manipulated", 0) or 0)
    authentic   = int(stats.get("authentic", 0) or 0)
    detect_rate = round(manipulated / total * 100, 1) if total > 0 else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("Total Analyses",  str(total),             "All-time",           "cyan")
    with c2: metric_card("Avg Trust Score", f"{avg_trust:.1f}%",    "Corpus average",     "amber")
    with c3: metric_card("Detection Rate",  f"{detect_rate}%",      "Manipulated found",  "red")
    with c4: metric_card("Authentic",       str(authentic),         f"of {total} total",  "green")


def _render_verdict_donut(stats: dict):
    import plotly.graph_objects as go
    st.markdown('<div style="font-family:\'IBM Plex Mono\',monospace;font-size:0.6rem;color:#5A7A9A;letter-spacing:0.15em;text-transform:uppercase;margin-bottom:0.4rem;">▸ VERDICT DISTRIBUTION</div>', unsafe_allow_html=True)
    values = [
        int(stats.get("authentic",  0) or 0),
        int(stats.get("suspicious", 0) or 0),
        int(stats.get("manipulated",0) or 0),
    ]
    fig = go.Figure(go.Pie(
        labels=["Authentic","Suspicious","Manipulated"],
        values=values,
        hole=0.65,
        marker=dict(colors=["#00FF88","#FFB800","#FF2D55"],
                    line=dict(color="#04060F", width=2)),
        textinfo="percent",
        textfont=dict(color="#E8F4FD", size=10, family="IBM Plex Mono"),
    ))
    fig.add_annotation(text=f"<b>{sum(values)}</b><br>TOTAL",
                       x=0.5, y=0.5, showarrow=False,
                       font=dict(size=13, color="#E8F4FD", family="IBM Plex Mono"))
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      showlegend=True,
                      legend=dict(font=dict(color="#8AAABF", size=9, family="IBM Plex Mono"),
                                  bgcolor="rgba(0,0,0,0)"),
                      height=240, margin=dict(l=10,r=10,t=10,b=10))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _render_trust_trend(history: List[dict]):
    import plotly.graph_objects as go
    import pandas as pd
    st.markdown('<div style="font-family:\'IBM Plex Mono\',monospace;font-size:0.6rem;color:#5A7A9A;letter-spacing:0.15em;text-transform:uppercase;margin-bottom:0.4rem;">▸ TRUST SCORE TREND</div>', unsafe_allow_html=True)
    df = pd.DataFrame(history[-50:])
    df["idx"] = range(len(df))
    color_map   = {"AUTHENTIC":"#00FF88","SUSPICIOUS":"#FFB800","MANIPULATED":"#FF2D55"}
    marker_clrs = [color_map.get(v,"#00D4FF") for v in df.get("verdict",[])]
    fig = go.Figure()
    fig.add_hrect(y0=75, y1=100, fillcolor="rgba(0,255,136,0.04)", line_width=0)
    fig.add_hrect(y0=40, y1=75,  fillcolor="rgba(255,184,0,0.04)",  line_width=0)
    fig.add_hrect(y0=0,  y1=40,  fillcolor="rgba(255,45,85,0.04)",  line_width=0)
    fig.add_trace(go.Scatter(
        x=df["idx"], y=df.get("trust_score", []),
        mode="lines+markers",
        line=dict(color="#00D4FF", width=1.5),
        marker=dict(size=6, color=marker_clrs, line=dict(color="#04060F", width=1.5)),
        hovertemplate="<b>%{text}</b><br>Trust: %{y:.0f}%<extra></extra>",
        text=df.get("filename",""),
    ))
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                      yaxis=dict(range=[0,105], gridcolor="#1A2A4A",
                                 tickfont=dict(color="#5A7A9A", size=8, family="IBM Plex Mono"),
                                 zeroline=False),
                      height=240, margin=dict(l=10,r=10,t=10,b=10))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _render_history_table(df):
    if df.empty:
        st.info("No records match the current filter.")
        return
    for _, row in df.iterrows():
        verdict = str(row.get("verdict","UNKNOWN"))
        trust   = float(row.get("trust_score", 0) or 0)
        risk    = str(row.get("risk_level","UNKNOWN"))
        fname   = str(row.get("filename","—"))
        aid     = str(row.get("id","—"))[:8].upper()
        ts      = str(row.get("created_at","—"))[:16]
        timing  = float(row.get("timing_ms", 0) or 0)
        v_color = {"AUTHENTIC":"#00FF88","SUSPICIOUS":"#FFB800","MANIPULATED":"#FF2D55"}.get(verdict,"#5A7A9A")
        r_color = {"LOW":"#00FF88","MEDIUM":"#FFB800","HIGH":"#FF2D55","CRITICAL":"#FF2D55"}.get(risk,"#5A7A9A")
        bar_w   = max(2, int(trust))
        st.markdown(f"""
        <div style="display:flex;align-items:center;justify-content:space-between;
                    padding:0.65rem 1rem;background:#0C1224;border:0.5px solid #1A2A4A;
                    border-left:3px solid {v_color};border-radius:6px;margin-bottom:5px;">
          <div style="flex:2;min-width:0">
            <div style="font-family:'IBM Plex Mono',monospace;font-size:0.58rem;color:#5A7A9A;">#{aid} &nbsp;·&nbsp; {ts}</div>
            <div style="font-family:'Rajdhani',sans-serif;font-size:0.92rem;color:#E8F4FD;
                        overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin-top:2px;">{fname}</div>
          </div>
          <div style="display:flex;align-items:center;gap:1.2rem;flex-shrink:0;margin-left:1rem;">
            <div style="text-align:center">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:0.58rem;color:#5A7A9A;">TRUST</div>
              <div style="font-family:'Orbitron',monospace;font-size:0.95rem;color:{v_color};font-weight:600;">{trust:.0f}%</div>
              <div style="height:2px;width:48px;background:#1A2A4A;border-radius:1px;margin-top:2px;">
                <div style="height:100%;width:{bar_w}%;background:{v_color};max-width:100%"></div>
              </div>
            </div>
            <div style="text-align:center">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:0.58rem;color:#5A7A9A;">VERDICT</div>
              <div style="font-family:'IBM Plex Mono',monospace;font-size:0.7rem;color:{v_color};">{verdict}</div>
            </div>
            <div style="text-align:center">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:0.58rem;color:#5A7A9A;">RISK</div>
              <div style="font-family:'IBM Plex Mono',monospace;font-size:0.7rem;color:{r_color};">{risk}</div>
            </div>
            <div style="text-align:center">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:0.58rem;color:#5A7A9A;">TIME</div>
              <div style="font-family:'IBM Plex Mono',monospace;font-size:0.7rem;color:#5A7A9A;">{timing:.0f}ms</div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)


def _render_risk_breakdown(df):
    import plotly.graph_objects as go
    section_header("Risk Level Distribution")
    risk_counts = df["risk_level"].value_counts().reindex(
        ["LOW","MEDIUM","HIGH","CRITICAL"], fill_value=0)
    fig = go.Figure(go.Bar(
        x=risk_counts.index.tolist(), y=risk_counts.values.tolist(),
        marker=dict(color=["#00FF88","#FFB800","#FF2D55","#BD00FF"],
                    line=dict(color="rgba(0,0,0,0)")),
        text=risk_counts.values.tolist(), textposition="outside",
        textfont=dict(color="#8AAABF", size=10, family="IBM Plex Mono"),
    ))
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(showgrid=False,tickfont=dict(color="#8AAABF",size=9,family="IBM Plex Mono")),
                      yaxis=dict(showgrid=True, gridcolor="#1A2A4A",
                                 tickfont=dict(color="#5A7A9A",size=8), zeroline=False),
                      height=200, margin=dict(l=10,r=10,t=10,b=10), bargap=0.4)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
