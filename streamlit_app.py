"""
Food Duel - Streamlit Application Entrypoint.
Delegates views directly to modular view components.
"""

import streamlit as st
from config import API_KEY, GLOBAL_CSS
from state import init_session_state
from views import (
    render_setup_screen,
    render_mood_screen,
    render_duel_screen,
    render_winner_screen,
    render_directory_screen,
    render_calibration_screen,
)

# 1. Page Configuration & Theme
st.set_page_config(
    page_title="Food Duel",
    page_icon="🍽️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

if not API_KEY:
    st.error("Please add GOOGLE_MAPS_API_KEY in your Streamlit Secrets.")
    st.stop()

# 2. Session State Initialization
init_session_state()

# 3. Screen Router
screen = st.session_state.get("screen", "setup")

if screen == "setup":
    render_setup_screen()
elif screen == "cuisine_grid":
    render_mood_screen()
elif screen == "duel":
    render_duel_screen()
elif screen == "winner":
    render_winner_screen()
elif screen in ("list", "filtered_list"):
    render_directory_screen()
elif screen == "calibration":
    render_calibration_screen()
else:
    st.session_state.screen = "setup"
    st.rerun()
