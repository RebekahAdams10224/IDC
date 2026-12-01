"""
Single Universal Header Navigation Component.
"""

import streamlit as st
from state import reset_to_home


def render_header_nav(key="nav_home_btn"):
  """Renders a clean borderless home icon that resets state cleanly on click #1."""
  col1, _ = st.columns([1, 6])
  with col1:
    if st.button("⌂", key=key, help="Return to Start"):
      reset_to_home()
      st.rerun()
