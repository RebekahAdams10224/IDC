"""Food Card display components."""

import streamlit as st


def render_restaurant_card(r):
    meal_badges = "".join(
        [
            f'<span class="badge badge-meal">{m}</span>'
            for m in r.get("meal_types", [r.get("meal_type", "")])
            if m
        ]
    )

    card_html = (
        f'<div class="food-card">'
        f'<div style="margin-bottom: 8px;">'
        f'<span class="badge badge-primary">{r.get("cuisine", "")}</span>'
        f'{meal_badges}'
        f'<span class="badge">{r.get("price", "$$")}</span>'
        f'</div>'
        f'<h3 style="margin-top: 4px; margin-bottom: 4px; color: #0f172a; font-weight: 700; font-size: 1.25rem;">{r.get("name", "")}</h3>'
        f'<p style="color: #475569; font-size: 0.86rem; font-weight: 500; margin-bottom: 8px;">🚗 {r.get("drive_time", 10)} mins away • ⭐ {r.get("rating", 4.3)} ({r.get("reviews", 100)})</p>'
        f'<p style="font-size: 0.92rem; color: #334155; line-height: 1.4; margin-bottom: 0;">{r.get("desc", "")}</p>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def render_directory_card(r):
    nav_url = f"https://www.google.com/maps/dir/?api=1&destination={r.get('lat', 0)},{r.get('lng', 0)}"
    meal_badges = "".join(
        [
            f'<span class="badge badge-meal">{m}</span>'
            for m in r.get("meal_types", [r.get("meal_type", "")])
            if m
        ]
    )

    card_html = (
        f'<div class="food-card">'
        f'<div style="display: flex; justify-content: space-between; align-items: flex-start;">'
        f'<div style="flex-wrap: wrap;">'
        f'<span class="badge badge-primary">{r.get("cuisine", "")}</span>'
        f'{meal_badges}'
        f'<span class="badge">{r.get("price", "$$")}</span>'
        f'</div>'
        f'<span style="font-weight: 700; color: #2563eb; font-size: 0.88rem; white-space: nowrap; margin-left: 8px;">🚗 {r.get("drive_time", 10)} mins</span>'
        f'</div>'
        f'<h3 style="margin-top: 8px; margin-bottom: 4px; color: #0f172a; font-weight: 700; font-size: 1.25rem;">{r.get("name", "")}</h3>'
        f'<p style="color: #475569; font-size: 0.86rem; font-weight: 500; margin-bottom: 6px;">⭐ {r.get("rating", 4.3)} ({r.get("reviews", 100)} reviews)</p>'
        f'<p style="font-size: 0.90rem; color: #334155; line-height: 1.4; margin-bottom: 10px;">{r.get("desc", "")}</p>'
        f'<div style="display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #f1f5f9; padding-top: 8px; margin-top: 4px;">'
        f'<span style="font-size: 0.80rem; color: #64748b; max-width: 70%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">📍 {r.get("address", "")}</span>'
        f'<a href="{nav_url}" target="_blank" style="text-decoration: none; font-size: 0.85rem; font-weight: 600; color: #2563eb;">Directions ➡️</a>'
        f'</div>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)
