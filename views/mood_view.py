"""
Screen 1B: Cuisine Matrix, Preset Mood Pills, Live Match Counter, & Duel Launch.
"""

import json
import random
import streamlit as st
from components.cuisine_grid import render_cuisine_grid
from components.nav import render_header_nav
from config import ALL_MEAL_TYPES, ALL_CUISINES
from services.duel_engine import (
    get_filtered_pool_for_duel,
    start_duel_from_pool,
)
from state import navigate_to


def render_mood_screen():
    render_header_nav(key="nav_mood")
    st.markdown(
        "<div style='text-align: center; margin-top: 2px; margin-bottom: 12px;'>"
        "<h2 style='margin: 0;'>🍽️ What's the Mood?</h2>"
        "<p style='color: #64748b; font-size: 0.88rem; margin-top: 2px;'>Tap cuisines or pick a quick mood preset</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # 1. 1-Tap Preset Mood Chips
    st.markdown("<p style='font-size: 0.80rem; font-weight: 700; color: #475569; margin-bottom: 4px;'>⚡ Quick Mood Presets:</p>", unsafe_allow_html=True)
    c_m1, c_m2, c_m3, c_m4 = st.columns(4)

    with c_m1:
        if st.button("🌮 Tacos", use_container_width=True, help="Crave Mexican & Latin American"):
            for c in ALL_CUISINES:
                st.session_state.cuisine_states[c] = 1 if c in ["Mexican", "Latin American"] else 0
            st.rerun()
    with c_m2:
        if st.button("🥢 Asian", use_container_width=True, help="Crave Japanese, Chinese, Thai, Vietnamese, Korean, Asian"):
            for c in ALL_CUISINES:
                st.session_state.cuisine_states[c] = 1 if c in ["Asian", "Japanese", "Chinese", "Thai", "Vietnamese", "Korean"] else 0
            st.rerun()
    with c_m3:
        if st.button("🍕 Casual", use_container_width=True, help="Crave Pizza, Burgers, Wings, Sandwiches"):
            for c in ALL_CUISINES:
                st.session_state.cuisine_states[c] = 1 if c in ["Pizza", "American", "Sandwiches", "Barbecue"] else 0
            st.rerun()
    with c_m4:
        if st.button("🥗 Light", use_container_width=True, help="Crave Healthy, Bowls, Mediterranean"):
            for c in ALL_CUISINES:
                st.session_state.cuisine_states[c] = 1 if c in ["Health-Conscious", "Mediterranean"] else 0
            st.rerun()

    # 2. Service Checkboxes & Budget
    c1, c2 = st.columns(2)
    with c1:
        st.session_state.only_dine_in = st.checkbox("🍽️ Sit-down only", value=st.session_state.only_dine_in)
    with c2:
        st.session_state.only_fast_food = st.checkbox("⚡ Quick bite only", value=st.session_state.only_fast_food)

    st.session_state.budget = st.multiselect(
        "Price range:",
        ["$", "$$", "$$$", "$$$$"],
        default=st.session_state.budget,
        placeholder="Select price levels (e.g. $, $$)",
    )

    st.session_state.selected_meals = st.multiselect(
        "Craving a specific dish? (optional)",
        ALL_MEAL_TYPES,
        default=st.session_state.selected_meals,
        placeholder="e.g. Burgers, Tacos, Sushi, Pasta...",
    )

    # 3. Legend & Tri-State Grid
    st.markdown(
        """
        <div style="margin-top: 10px; margin-bottom: 8px; text-align: center;">
            <div style="display: flex; justify-content: center; gap: 8px; font-size: 0.80rem; font-weight: 600; flex-wrap: wrap;">
                <span style="color: #15803d; background: #dcfce7; padding: 2px 8px; border-radius: 6px;">1 tap = ✓ Craving</span>
                <span style="color: #b91c1c; background: #fee2e2; padding: 2px 8px; border-radius: 6px;">2 taps = ✕ Veto</span>
                <span style="color: #475569; background: #e2e8f0; padding: 2px 8px; border-radius: 6px;">3 taps = Neutral</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_cuisine_grid()

    # Sync URL parameter grid_data if set
    if "grid_data" in st.query_params:
        try:
            raw_param = st.query_params.get("grid_data", "{}")
            parsed = json.loads(raw_param)
            for k, v in parsed.items():
                if k in ALL_CUISINES:
                    st.session_state.cuisine_states[k] = int(v)
        except Exception:
            pass

    # 4. Live Match Counter
    matched_spots = get_filtered_pool_for_duel()
    match_count = len(matched_spots)

    if match_count >= 2:
        badge_html = f"<div style='text-align: center; margin: 12px 0;'><span style='background: #dcfce7; color: #15803d; font-weight: 700; font-size: 0.88rem; padding: 5px 14px; border-radius: 12px;'>🟢 {match_count} restaurants match your criteria</span></div>"
    elif match_count == 1:
        badge_html = f"<div style='text-align: center; margin: 12px 0;'><span style='background: #fef9c3; color: #a16207; font-weight: 700; font-size: 0.88rem; padding: 5px 14px; border-radius: 12px;'>🟡 Only 1 spot matches! (Need at least 2 to duel)</span></div>"
    else:
        badge_html = f"<div style='text-align: center; margin: 12px 0;'><span style='background: #fee2e2; color: #b91c1c; font-weight: 700; font-size: 0.88rem; padding: 5px 14px; border-radius: 12px;'>🔴 0 restaurants match (Try relaxing a veto or expanding drive tolerance)</span></div>"
    
    st.markdown(badge_html, unsafe_allow_html=True)

    # 5. Duel & Roll Actions
    if st.button("⚔️ Start Food Duel!", type="primary", use_container_width=True, disabled=match_count < 2):
        st.session_state.is_dice_roll = False
        if start_duel_from_pool():
            navigate_to("duel")
            st.rerun()

    c_dice, c_list = st.columns(2)
    with c_dice:
        if st.button("🎲 Roll the Dice", use_container_width=True, disabled=match_count < 1):
            st.session_state.is_dice_roll = True
            st.session_state.filtered_dice_pool = matched_spots
            st.session_state.duel_champion = random.choice(matched_spots)
            navigate_to("winner")
            st.rerun()

    with c_list:
        if st.button("Skip to List ➡️", use_container_width=True, disabled=match_count < 1):
            navigate_to("filtered_list")
            st.rerun()
