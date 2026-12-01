"""Single Universal Header Navigation Component."""

from state import reset_to_home
import streamlit as st


def render_header_nav(key="nav_home_btn"):
  """Renders the exact filled grey house silhouette (img_7) with NO box and NO text."""
  col1, _ = st.columns([1, 6])
  with col1:
    # Invisible button wrapper that triggers state reset
    if st.button(
        "​", key=key, help="Return to Start"
    ):  # uses zero-width space so Streamlit doesn't collapse
      reset_to_home()
      st.rerun()
