"""Screen 1B: Cuisine Matrix, Filters, & Roll the Dice."""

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
        "<div style='text-align: center; margin-top: 2px; margin-bottom: 16px;'>"
        "<h2>🍽️ What's the Mood?</h2></div>",
        unsafe_allow_html=True,
    )

    # Service Checkboxes
    c1, c2 = st.columns(2)
    with c1:
        st.session_state.only_dine_in = st.checkbox(
            "🍽️ Sit-down only", value=st.session_state.only_dine_in
        )
    with c2:
        st.session_state.only_fast_food = st.checkbox(
            "⚡ Quick bite only", value=st.session_state.only_fast_food
        )

    # Price Multi-Select
    st.session_state.budget = st.multiselect(
        "Price range:",
        ["$", "$$", "$$$", "$$$$"],
        default=st.session_state.budget,
        placeholder="Select price levels (e.g. $, $$)",
    )

    # Meal Category
    st.session_state.selected_meals = st.multiselect(
        "Craving a specific dish? (optional)",
        ALL_MEAL_TYPES,
        default=st.session_state.selected_meals,
        placeholder="e.g. Burgers, Tacos, Sushi, Pasta...",
    )

    # Direct, visual tri-state legend
    st.markdown(
        """
        <div style="margin-top: 18px; margin-bottom: 10px; padding: 10px 14px; background: #f8fafc; border-radius: 12px; border: 1px solid #e2e8f0; text-align: center;">
            <p style="font-size: 0.88rem; font-weight: 700; color: #1e293b; margin-bottom: 6px;">Tap any cuisine to set your preference:</p>
            <div style="display: flex; justify-content: center; gap: 14px; font-size: 0.82rem; font-weight: 600; flex-wrap: wrap;">
                <span style="color: #15803d; background: #dcfce7; padding: 3px 8px; border-radius: 6px;">1 tap = ✓ Craving</span>
                <span style="color: #b91c1c; background: #fee2e2; padding: 3px 8px; border-radius: 6px;">2 taps = ✕ Veto</span>
                <span style="color: #64748b; background: #f1f5f9; padding: 3px 8px; border-radius: 6px;">3 taps = Neutral</span>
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

    st.markdown("<div style='margin-top: 14px;'></div>", unsafe_allow_html=True)

    # Row 1: Primary Duel Action
    if st.button("⚔️ Duel Selected!", type="primary", use_container_width=True):
        st.session_state.is_dice_roll = False
        success = start_duel_from_pool()
        if not success:
            st.error(
                "Not enough open restaurants matched your selections within your drive time! Try increasing drive time or budget."
            )
        else:
            navigate_to("duel")
            st.rerun()

    # Row 2: Roll the Dice & Skip to List
    c_dice, c_list = st.columns(2)
    with c_dice:
        if st.button(
            "🎲 Roll the Dice",
            key="btn_roll_dice",
            use_container_width=True,
            help="Randomly selects a restaurant meeting your identified preferences",
        ):
            matched = get_filtered_pool_for_duel()
            if not matched:
                st.error("No restaurants matched your filters! Try relaxing your selections.")
            else:
                st.session_state.is_dice_roll = True
                st.session_state.filtered_dice_pool = matched
                st.session_state.duel_champion = random.choice(matched)
                navigate_to("winner")
                st.rerun()

    with c_list:
        if st.button(
            "Skip to List ➡️",
            key="btn_skip_to_list",
            use_container_width=True,
            help="View all restaurants matching these filters without dueling",
        ):
            navigate_to("filtered_list")
            st.rerun()
