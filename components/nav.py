"""Single Universal Header Navigation Component."""

from state import reset_to_home
import streamlit as st


def render_header_nav(key="nav_home_btn"):
  """Renders the exact filled grey house silhouette (img_7) with ZERO box and ZERO borders."""
  # Check if home was clicked via query param or button
  if st.query_params.get("action") == "home":
    st.query_params.clear()
    reset_to_home()
    st.rerun()

  # Clean SVG house directly rendered - exact shape from img_7
  svg_house = """
    <a href="?action=home" target="_self" style="text-decoration: none; outline: none; display: inline-block;">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="34" height="34" style="cursor: pointer; fill: #9ca3af; transition: fill 0.15s ease, transform 0.1s ease;">
            <title>Return to Start</title>
            <path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z"/>
        </svg>
    </a>
    """
  st.markdown(svg_house, unsafe_allow_html=True)
  st.markdown(
      "<div style='margin-bottom: 8px;'></div>", unsafe_allow_html=True
  )
