"""Header navigation icon."""

from state import reset_to_home
import streamlit as st


def render_header_nav():
  col1, _ = st.columns([1, 6])
  with col1:
    if st.button("⌂ Home", key="header_home_btn", help="Return to Home"):
      reset_to_home()
      st.rerun()
