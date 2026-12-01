"""Single Universal Header Navigation Component."""

from state import reset_to_home
import streamlit as st

# Exact silhouette path from img_7
HOME_SVG_DATA = (
    "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg'"
    " viewBox='0 0 100 100'><path fill='%239ca3af' d='M 50 14 L 8 49 L 20 49 L"
    " 20 86 L 39 86 L 39 63 C 39 57 43 53 49 53 L 51 53 C 57 53 61 57 61 63 L"
    " 61 86 L 80 86 L 80 49 L 92 49 Z M 69 18 L 79 18 L 79 38 L 69 29"
    " Z'/></svg>"
)


def render_header_nav(key="nav_home_btn"):
  """Renders the exact minimalist home silhouette (img_7) with no border or box."""
  col1, _ = st.columns([1, 6])
  with col1:
    if st.button("", icon=HOME_SVG_DATA, key=key, help="Return to Home"):
      reset_to_home()
      st.rerun()
