"""Single Universal Header Navigation Component."""

from state import reset_to_home
import streamlit as st


def render_header_nav(key="nav_home_btn"):
  """Renders the exact filled silhouette home icon (img_7) with ZERO box."""
  col1, _ = st.columns([1, 6])
  with col1:
    # Uses native filled house icon with zero text
    if st.button("", icon=":material/home:", key=key, help="Return to Start"):
      reset_to_home()
      st.rerun()
