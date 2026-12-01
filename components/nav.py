"""
Header navigation component.
"""

import streamlit as st
from state import reset_to_home


def render_header_nav(key="header_home_btn"):
  """Renders the minimalist home button in the top left with a screen-specific key."""
  col1, _ = st.columns([1, 6])
  with col1:
    if st.button("⌂ Home", key=key, help="Return to Home"):
      reset_to_home()
      st.rerun()
