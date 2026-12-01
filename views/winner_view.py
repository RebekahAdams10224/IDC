"""Screen 3: Victory Podium & Google Maps Navigation."""

from components.nav import render_header_nav
from services.duel_engine import start_duel_from_pool
import streamlit as st


def render_winner_screen():
  render_header_nav()
  w = st.session_state.duel_champion

  st.markdown(
      "<div style='text-align: center;'><h2>🎉 You Have a Winner!</h2></div>",
      unsafe_allow_html=True,
  )

  st.markdown(
      f"""
    <div class="food-card" style="border: 2px solid #2563eb; box-shadow: 0 10px 25px rgba(37,99,235,0.15); margin-top: 10px;">
        <span class="badge badge-primary">{w['cuisine']}</span>
        <span class="badge">{w['meal_type']}</span>
        <span class="badge">{w['price']}</span>
        <h2 style="margin-top: 8px; margin-bottom: 2px; color: #1e3a8a;">{w['name']}</h2>
        <p style="color: #4b5563; font-size: 0.95rem; font-weight: 600; margin-bottom: 8px;">🚗 {w['drive_time']} mins away • ⭐ {w['rating']} ({w['reviews']} reviews)</p>
        <p style="font-size: 0.92rem; color: #374151; margin-bottom: 12px;">{w['desc']}</p>
        <div style="font-size: 0.85rem; color: #6b7280; border-top: 1px solid #f1f5f9; padding-top: 10px;">
            <p style="margin-bottom: 3px;">📍 {w['address']}</p>
            {f"<p style='margin-bottom: 0px;'>📞 {w['phone']}</p>" if w['phone'] else ""}
        </div>
    </div>
    """,
      unsafe_allow_html=True,
  )

  nav_url = f"https://www.google.com/maps/dir/?api=1&destination={w['lat']},{w['lng']}"
  st.markdown(
      f"""
    <a href="{nav_url}" target="_blank" style="text-decoration: none;">
        <button style="width: 100%; border-radius: 14px; height: 3.2rem; font-size: 1.05rem; font-weight: 600; background-color: #2563eb; color: white; border: none; cursor: pointer; box-shadow: 0 4px 12px rgba(37,99,235,0.25); margin-bottom: 10px;">
            🗺️ Start Navigation in Google Maps
        </button>
    </a>
    """,
      unsafe_allow_html=True,
  )

  c1, c2 = st.columns(2)
  with c1:
    if st.button("🔄 Play Again", use_container_width=True):
      st.session_state.screen = "cuisine_grid"
      start_duel_from_pool()
      st.rerun()
  with c2:
    if st.button("👀 Browse All", use_container_width=True):
      st.session_state.screen = "list"
      st.rerun()
