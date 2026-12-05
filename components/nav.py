"""Universal Header Navigation Component with Back and Home controls."""

import streamlit as st
from state import go_back, reset_to_home


def render_header_nav(key=None, key_prefix="nav"):
    """
    Renders borderless Back (⬅️) and Home (🏠) navigation controls.
    Accepts either `key` or `key_prefix` to guarantee backwards compatibility.
    """
    prefix = key or key_prefix

    col_back, col_home, _ = st.columns([1, 1, 8])

    has_history = bool(st.session_state.get("history", []))

    with col_back:
        if has_history:
            if st.button("", icon=":material/arrow_back:", key=f"{prefix}_back_btn", help="Go Back"):
                go_back()
                st.rerun()

    with col_home:
        if st.button("", icon=":material/home:", key=f"{prefix}_home_btn", help="Return to Start"):
            reset_to_home()
            st.rerun()
