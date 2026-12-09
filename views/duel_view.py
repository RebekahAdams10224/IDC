"""
Screen 2: Head-to-Head Elimination Showdowns.
Side-by-side comparative cards with differentiator badges and quick reviews.
"""

import streamlit as st
from components.nav import render_header_nav
from services.duel_engine import start_duel_from_pool
from state import reset_to_home


def render_duel_screen():
    render_header_nav()
    champ = st.session_state.duel_champion
    challenger = st.session_state.duel_challenger

    if not champ or not challenger:
        st.warning("Tournament session expired. Let's start a fresh one!")
        if st.button("Restart", use_container_width=True):
            reset_to_home()
            st.rerun()
        return

    progress_val = st.session_state.round_num / st.session_state.total_rounds
    st.progress(
        progress_val,
        text=f"Match {st.session_state.round_num} of {st.session_state.total_rounds}",
    )

    st.markdown(
        "<div style='text-align: center; font-size: 1.15rem; font-weight: 800; margin-bottom: 12px; color: #0f172a;'>"
        "Which spot sounds better right now?</div>",
        unsafe_allow_html=True,
    )

    # Compute comparative differentiators
    drive_diff = champ["drive_time"] - challenger["drive_time"]
    rating_diff = round(champ["rating"] - challenger["rating"], 1)

    # Badges for Contender A
    badge_a = ""
    if drive_diff < 0:
        badge_a = f"<span style='background: #dcfce7; color: #15803d; font-size: 0.78rem; font-weight: 700; padding: 2px 7px; border-radius: 6px;'>🚗 {abs(drive_diff)}m closer</span>"
    elif rating_diff > 0:
        badge_a = f"<span style='background: #eff6ff; color: #2563eb; font-size: 0.78rem; font-weight: 700; padding: 2px 7px; border-radius: 6px;'>⭐ Higher rated</span>"

    # Badges for Contender B
    badge_b = ""
    if drive_diff > 0:
        badge_b = f"<span style='background: #dcfce7; color: #15803d; font-size: 0.78rem; font-weight: 700; padding: 2px 7px; border-radius: 6px;'>🚗 {drive_diff}m closer</span>"
    elif rating_diff < 0:
        badge_b = f"<span style='background: #eff6ff; color: #2563eb; font-size: 0.78rem; font-weight: 700; padding: 2px 7px; border-radius: 6px;'>⭐ Higher rated</span>"

    # Side-by-Side Contender Columns
    col_a, col_b = st.columns(2)

    with col_a:
        meal_badges_a = "".join([f'<span class="badge badge-meal">{m}</span>' for m in champ.get("meal_types", [])[:2]])
        st.markdown(
            f'<div class="food-card" style="border: 2px solid #2563eb; min-height: 220px; display: flex; flex-direction: column; justify-content: space-between;">'
            f'<div>'
            f'<div style="margin-bottom: 4px;">{badge_a}</div>'
            f'<span class="badge badge-primary">{champ.get("cuisine", "")}</span>'
            f'<span class="badge">{champ.get("price", "$$")}</span>'
            f'<h3 style="margin-top: 6px; margin-bottom: 4px; font-size: 1.15rem; color: #0f172a; line-height: 1.2;">{champ["name"]}</h3>'
            f'<p style="color: #64748b; font-size: 0.80rem; font-weight: 600; margin-bottom: 6px;">🚗 {champ["drive_time"]}m • ⭐ {champ["rating"]}</p>'
            f'<p style="font-size: 0.82rem; color: #334155; line-height: 1.35; margin-bottom: 6px;">{champ["desc"][:90]}...</p>'
            f'</div>'
            f'<div>{meal_badges_a}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
        if st.button(f"😋 Choose {champ['name'].split()[0]}", key="btn_champ", type="primary", use_container_width=True):
            st.session_state.runner_up = challenger
            if st.session_state.duel_queue:
                st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
                st.session_state.round_num += 1
                st.rerun()
            else:
                st.session_state.screen = "winner"
                st.rerun()

    with col_b:
        meal_badges_b = "".join([f'<span class="badge badge-meal">{m}</span>' for m in challenger.get("meal_types", [])[:2]])
        st.markdown(
            f'<div class="food-card" style="border: 2px solid #64748b; min-height: 220px; display: flex; flex-direction: column; justify-content: space-between;">'
            f'<div>'
            f'<div style="margin-bottom: 4px;">{badge_b}</div>'
            f'<span class="badge badge-primary">{challenger.get("cuisine", "")}</span>'
            f'<span class="badge">{challenger.get("price", "$$")}</span>'
            f'<h3 style="margin-top: 6px; margin-bottom: 4px; font-size: 1.15rem; color: #0f172a; line-height: 1.2;">{challenger["name"]}</h3>'
            f'<p style="color: #64748b; font-size: 0.80rem; font-weight: 600; margin-bottom: 6px;">🚗 {challenger["drive_time"]}m • ⭐ {challenger["rating"]}</p>'
            f'<p style="font-size: 0.82rem; color: #334155; line-height: 1.35; margin-bottom: 6px;">{challenger["desc"][:90]}...</p>'
            f'</div>'
            f'<div>{meal_badges_b}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
        if st.button(f"😋 Choose {challenger['name'].split()[0]}", key="btn_challenger", type="primary", use_container_width=True):
            st.session_state.runner_up = champ
            st.session_state.duel_champion = challenger
            if st.session_state.duel_queue:
                st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
                st.session_state.round_num += 1
                st.rerun()
            else:
                st.session_state.screen = "winner"
                st.rerun()

    st.write("")
    if st.button("🚫 Pass on Both", use_container_width=True):
        st.session_state.rejected_ids.add(champ["place_id"])
        st.session_state.rejected_ids.add(challenger["place_id"])
        if len(st.session_state.duel_queue) >= 2:
            st.session_state.duel_champion = st.session_state.duel_queue.pop(0)
            st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
            st.session_state.round_num += 1
            st.rerun()
        else:
            if not start_duel_from_pool():
                st.warning("You've passed on the available spots! Try increasing your drive time.")
                st.session_state.screen = "setup"
            st.rerun()
