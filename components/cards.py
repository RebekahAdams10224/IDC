"""Food Card display components."""

import streamlit as st


def render_restaurant_card(r):
  meal_badges = "".join(
      [f'<span class="badge badge-meal">{m}</span>' for m in r.get("meal_types", [r.get("meal_type", "")])]
  )
  st.markdown(
      f"""
    <div class="food-card">
        <div style="margin-bottom: 6px;">
            <span class="badge badge-primary">{r['cuisine']}</span>
            {meal_badges}
            <span class="badge">{r['price']}</span>
        </div>
        <h3 style="margin-top: 4px; margin-bottom: 2px;">{r['name']}</h3>
        <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 8px;">🚗 {r['drive_time']} mins away • ⭐ {r['rating']} ({r['reviews']})</p>
        <p style="font-size: 0.9rem; color: #374151; margin-bottom: 0;">{r['desc']}</p>
    </div>
    """,
      unsafe_allow_html=True,
  )


def render_directory_card(r):
  nav_url = f"https://www.google.com/maps/dir/?api=1&destination={r['lat']},{r['lng']}"
  meal_badges = "".join(
      [f'<span class="badge badge-meal">{m}</span>' for m in r.get("meal_types", [r.get("meal_type", "")])]
  )
  st.markdown(
      f"""
    <div class="food-card">
        <div style="display: flex; justify-content: space-between; align-items: flex-start;">
            <div style="flex-wrap: wrap;">
                <span class="badge badge-primary">{r['cuisine']}</span>
                {meal_badges}
                <span class="badge">{r['price']}</span>
            </div>
            <span style="font-weight: 700; color: #2563eb; font-size: 0.88rem; white-space: nowrap; margin-left: 8px;">🚗 {r['drive_time']} mins</span>
        </div>
        <h3 style="margin-top: 8px; margin-bottom: 2px;">{r['name']}</h3>
        <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 6px;">⭐ {r['rating']} ({r['reviews']} reviews)</p>
        <p style="font-size: 0.88rem; color: #374151; margin-bottom: 8px;">{r['desc']}</p>
        <div style="display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #f8fafc; padding-top: 8px;">
            <span style="font-size: 0.8rem; color: #9ca3af;">📍 {r['address']}</span>
            <a href="{nav_url}" target="_blank" style="text-decoration: none; font-size: 0.85rem; font-weight: 600; color: #2563eb;">Directions ➡️</a>
        </div>
    </div>
    """,
      unsafe_allow_html=True,
  )
