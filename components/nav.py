"""Single Universal Header Navigation Component."""

from state import reset_to_home
import streamlit as st


def render_header_nav(key="nav_home_btn"):
  """Renders a clearly visible, unclipped Home button in the top left."""
  # Generous spacer so it sits safely below the Streamlit top banner
  st.write("")

  col1, _ = st.columns([1, 4])
  with col1:
    if st.button("⌂ Home", key=key, help="Return to Start"):
      reset_to_home()
      st.rerun()
