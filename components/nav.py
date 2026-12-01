"""Single Universal Header Navigation Component."""

from state import reset_to_home
import streamlit as st


def render_header_nav(key="nav_home_btn"):
  """Renders the exact minimalist home silhouette (img_7) using Streamlit's native Material symbol."""
  col1, _ = st.columns([1, 6])
  with col1:
    # Use official Material Symbol shortcode for the filled house silhouette (img_7)
    if st.button(
        "⌂", icon=":material/home:", key=key, help="Return to Start"
    ):
      reset_to_home()
      st.rerun()
