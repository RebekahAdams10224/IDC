"""Screen 3: Victory Podium & Google Maps Navigation."""

import streamlit as st
from components.nav import render_header_nav
from services.duel_engine import start_duel_from_pool
from state import navigate_to, reset_to_home


def render_winner_screen():
    render_header_nav(key="nav_winner")
    w = st.session_state.get("duel_champion")

    if not w:
        st.warning("No tournament winner found. Let's start over!")
        if st.button("Back to Start", use_container_width=True):
            reset_to_home()
            st.rerun()
        return

    is_dice = st.session_state.get("is_dice_roll", False)
    title_text = "🎲 The Dice Has Spoken!" if is_dice else "🎉 You Have a Winner!"
    subtitle_text = "Here is your randomly selected spot" if is_dice else "Tournament Champion"

    st.markdown(
        f"<div style='text-align: center; margin-bottom: 12px;'>"
        f"<h2>{title_text}</h2>"
        f"<p style='color: #64748b; font-size: 0.9rem; margin-top: -6px;'>{subtitle_text}</p>"
        f"</div>",
        unsafe_allow_html=True,
    )

    phone_section = f"<p style='margin: 4px 0 0 0;'>📞 {w['phone']}</p>" if w.get("phone") else ""
    meal_type_display = w.get("meal_type") or ", ".join(w.get("meal_types", [])[:2])

    winner_card_html = (
        f'<div class="food-card" style="border: 2px solid #2563eb; box-shadow: 0 10px 25px rgba(37,99,235,0.12); margin-top: 10px; margin-bottom: 14px;">'
        f'<div>'
        f'<span class="badge badge-primary">{w.get("cuisine", "")}</span>'
        f'<span class="badge badge-meal">{meal_type_display}</span>'
        f'<span class="badge">{w.get("price", "$$")}</span>'
        f'</div>'
        f'<h2 style="margin-top: 10px; margin-bottom: 4px; color: #0f172a; font-weight: 800; font-size: 1.45rem;">{w.get("name", "")}</h2>'
        f'<p style="color: #475569; font-size: 0.90rem; font-weight: 600; margin-bottom: 8px;">🚗 {w.get("drive_time", 10)} mins away • ⭐ {w.get("rating", 4.3)} ({w.get("reviews", 100)} reviews)</p>'
        f'<p style="font-size: 0.92rem; color: #334155; line-height: 1.45; margin-bottom: 12px;">{w.get("desc", "")}</p>'
        f'<div style="font-size: 0.84rem; color: #64748b; border-top: 1px solid #f1f5f9; padding-top: 10px;">'
        f'<p style="margin: 0;">📍 {w.get("address", "")}</p>'
        f'{phone_section}'
        f'</div>'
        f'</div>'
    )
    st.markdown(winner_card_html, unsafe_allow_html=True)

    nav_url = f"https://www.google.com/maps/dir/?api=1&destination={w.get('lat', 0)},{w.get('lng', 0)}"
    nav_button_html = (
        f'<a href="{nav_url}" target="_blank" style="text-decoration: none;">'
        f'<button style="width: 100%; border-radius: 14px; height: 3.2rem; font-size: 1.05rem; font-weight: 600; background-color: #2563eb; color: white; border: none; cursor: pointer; box-shadow: 0 4px 12px rgba(37,99,235,0.25); margin-bottom: 12px;">'
        f'🗺️ Start Navigation in Google Maps'
        f'</button>'
        f'</a>'
    )
    st.markdown(nav_button_html, unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔄 Play Again", use_container_width=True):
            navigate_to("cuisine_grid")
            start_duel_from_pool()
            st.rerun()
    with c2:
        if st.button("👀 Browse All", use_container_width=True):
            navigate_to("list")
            st.rerun()
