"""Copilot-style icon sidebar navigation."""
from __future__ import annotations

import streamlit as st

PAGES = [
    {"label": "Dashboard", "key": "dashboard", "icon": "⌂"},
    {"label": "Analyze Media", "key": "analyze", "icon": "⌕"},
    {"label": "Batch Analysis", "key": "batch", "icon": "▤"},
    {"label": "Demo Mode", "key": "demo", "icon": "◎"},
    {"label": "History", "key": "history", "icon": "↺"},
    {"label": "About", "key": "about", "icon": "◈"},
]

PAGE_LABELS = [p["label"] for p in PAGES]


def render_nav() -> str:
    if "nav_page" not in st.session_state:
        st.session_state.nav_page = PAGES[0]["label"]

    current = st.session_state.nav_page
    if current not in PAGE_LABELS:
        current = PAGES[0]["label"]
        st.session_state.nav_page = current

    st.markdown(
        '<div class="tl-nav-label">Navigation</div>',
        unsafe_allow_html=True,
    )

    for item in PAGES:
        label = item["label"]
        icon = item["icon"]
        is_active = current == label
        btn_type = "primary" if is_active else "secondary"
        if st.button(
            f"{icon}  {label}",
            key=f"tl_nav_{item['key']}",
            use_container_width=True,
            type=btn_type,
        ):
            st.session_state.nav_page = label
            rerun = getattr(st, "rerun", None) or getattr(st, "experimental_rerun", None)
            if rerun:
                rerun()

    return st.session_state.nav_page
