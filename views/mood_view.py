"""Screen 1B: Cuisine Matrix, Filters, Live Match Count & Roll the Dice."""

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

    # Sync URL parameter grid_data if set (before computing pool)
    if "grid_data" in st.query_params:
        try:
            raw_param = st.query_params.get("grid_data", "{}")
            parsed = json.loads(raw_param)
            for k, v in parsed.items():
                if k in ALL_CUISINES:
                    st.session_state.cuisine_states[k] = int(v)
        except Exception:
            pass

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

    # Clean, borderless instructions and legend
    st.markdown(
        """
        <div style="margin-top: 14px; margin-bottom: 12px; text-align: center;">
            <p style="font-size: 0.9rem; font-weight: 600; color: #4b5563; margin-bottom: 6px;">
                Tap any cuisine to set your preference:
            </p>
            <div style="display: flex; justify-content: center; gap: 10px; font-size: 0.84rem; font-weight: 600; flex-wrap: wrap;">
                <span style="color: #15803d; background: #dcfce7; padding: 2px 9px; border-radius: 6px;">1 tap = ✓ Craving</span>
                <span style="color: #b91c1c; background: #fee2e2; padding: 2px 9px; border-radius: 6px;">2 taps = ✕ Veto</span>
                <span style="color: #475569; background: #e2e8f0; padding: 2px 9px; border-radius: 6px;">3 taps = Neutral / Reset</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_cuisine_grid()

    # Re-sync if changed
    if "grid_data" in st.query_params:
        try:
            raw_param = st.query_params.get("grid_data", "{}")
            parsed = json.loads(raw_param)
            for k, v in parsed.items():
                if k in ALL_CUISINES:
                    st.session_state.cuisine_states[k] = int(v)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Dynamic Live Match Counter
    # ------------------------------------------------------------------
    current_pool = get_filtered_pool_for_duel()
    match_count = len(current_pool)

    if match_count >= 2:
        counter_badge_html = (
            f"<div style='text-align: center; margin-top: 14px; margin-bottom: 8px;'>"
            f"<span style='background-color: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; "
            f"padding: 6px 14px; border-radius: 9999px; font-size: 0.90rem; font-weight: 700; display: inline-flex; align-items: center; gap: 6px;'>"
            f"✨ <b>{match_count}</b> restaurants match your vibe"
            f"</span>"
            f"</div>"
        )
    elif match_count == 1:
        counter_badge_html = (
            f"<div style='text-align: center; margin-top: 14px; margin-bottom: 8px;'>"
            f"<span style='background-color: #fefce8; color: #a16207; border: 1px solid #fef08a; "
            f"padding: 6px 14px; border-radius: 9999px; font-size: 0.88rem; font-weight: 600; display: inline-flex; align-items: center; gap: 6px;'>"
            f"⚠️ Only 1 restaurant found — add another or loosen filters to duel"
            f"</span>"
            f"</div>"
        )
    else:
        counter_badge_html = (
            f"<div style='text-align: center; margin-top: 14px; margin-bottom: 8px;'>"
            f"<span style='background-color: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; "
            f"padding: 6px 14px; border-radius: 9999px; font-size: 0.88rem; font-weight: 600; display: inline-flex; align-items: center; gap: 6px;'>"
            f"🚫 No restaurants match all filters — try broadening your budget or cuisines"
            f"</span>"
            f"</div>"
        )

    st.markdown(counter_badge_html, unsafe_allow_html=True)

    # ------------------------------------------------------------------
    # Action Buttons
    # ------------------------------------------------------------------
    duel_button_label = (
        f"⚔️ Duel {min(6, match_count)} Spots!" if match_count >= 2 else "⚔️ Duel (Needs 2+ Spots)"
    )

    if st.button(
        duel_button_label,
        type="primary",
        use_container_width=True,
        disabled=match_count < 2,
    ):
        st.session_state.is_dice_roll = False
        success = start_duel_from_pool()
        if not success:
            st.error(
                "Not enough open restaurants matched your selections! Try increasing drive time or budget."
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
            disabled=match_count == 0,
            help="Randomly selects one restaurant from the matching spots",
        ):
            st.session_state.is_dice_roll = True
            st.session_state.filtered_dice_pool = current_pool
            st.session_state.duel_champion = random.choice(current_pool)
            navigate_to("winner")
            st.rerun()

    with c_list:
        if st.button(
            f"View All ({match_count}) ➡️",
            key="btn_skip_to_list",
            use_container_width=True,
            disabled=match_count == 0,
            help="View all restaurants matching these filters in directory format",
        ):
            navigate_to("filtered_list")
            st.rerun()
