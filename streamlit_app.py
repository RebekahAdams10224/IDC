"""Food Duel - Master Application Router."""

from config import API_KEY, GLOBAL_CSS
from state import init_session_state
import streamlit as st
from views import (
    render_directory_screen,
    render_duel_screen,
    render_mood_screen,
    render_setup_screen,
    render_winner_screen,
)

# 1. Page Config & CSS Theme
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

# 2. Initialize App State
init_session_state()

# 3. Screen Router
if st.session_state.screen == "setup":
  render_setup_screen()
elif st.session_state.screen == "cuisine_grid":
  render_mood_screen()
elif st.session_state.screen == "duel":
  render_duel_screen()
elif st.session_state.screen == "winner":
  render_winner_screen()
elif st.session_state.screen == "list":
  render_directory_screen()
