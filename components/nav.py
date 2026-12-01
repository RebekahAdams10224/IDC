"""Single Universal Header Navigation Component."""

from state import reset_to_home
import streamlit as st


def render_header_nav(key="nav_home_btn"):
  """Renders exactly ONE clean home silhouette icon with comfortable top spacing."""
  col1, _ = st.columns([1, 6])
  with col1:
    # Empty string label + single material icon = exactly ONE home icon
    if st.button("", icon=":material/home:", key=key, help="Return to Start"):
      reset_to_home()
      st.rerun()
