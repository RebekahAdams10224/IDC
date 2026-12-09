"""Screen 1B: Cuisine Matrix, Filters, & Roll the Dice."""

import json
import random
import streamlit as st
import streamlit.components.v1 as components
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

    # Sync checkbox states from query params if toggled
    if "dine_in" in st.query_params:
        st.session_state.only_dine_in = st.query_params.get("dine_in") == "1"
        del st.query_params["dine_in"]
    if "fast_food" in st.query_params:
        st.session_state.only_fast_food = st.query_params.get("fast_food") == "1"
        del st.query_params["fast_food"]

    st.markdown(
        "<div style='text-align: center; margin-top: 2px; margin-bottom: 12px;'>"
        "<h2>🍽️ What's the Mood?</h2></div>",
        unsafe_allow_html=True,
    )

    # -------------------------------------------------------------
    # Side-by-side Checkbox Bar (Single HTML block, impossible to stack)
    # -------------------------------------------------------------
    dine_checked = "checked" if st.session_state.only_dine_in else ""
    fast_checked = "checked" if st.session_state.only_fast_food else ""

    checkboxes_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8"/>
        <style>
            * {{
                box-sizing: border-box;
                margin: 0;
                padding: 0;
                user-select: none;
                -webkit-user-select: none;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            }}
            body {{
                background: transparent;
                overflow: hidden;
            }}
            .chk-row {{
                display: flex;
                flex-direction: row;
                align-items: center;
                gap: 18px;
                height: 32px;
            }}
            .chk-label {{
                display: inline-flex;
                align-items: center;
                gap: 8px;
                color: #f1f5f9;
                font-size: 0.90rem;
                font-weight: 500;
                cursor: pointer;
            }}
            input[type="checkbox"] {{
                appearance: none;
                -webkit-appearance: none;
                width: 18px;
                height: 18px;
                border: 2px solid #64748b;
                border-radius: 4px;
                background-color: transparent;
                cursor: pointer;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                transition: all 0.15s ease;
                margin: 0;
            }}
            input[type="checkbox"]:checked {{
                background-color: #2563eb;
                border-color: #2563eb;
            }}
            input[type="checkbox"]:checked::after {{
                content: "✓";
                color: #ffffff;
                font-size: 13px;
                font-weight: 800;
                line-height: 1;
            }}
        </style>
    </head>
    <body>
        <div class="chk-row">
            <label class="chk-label">
                <input type="checkbox" id="chk_dine" {dine_checked} onchange="toggleFilter('dine_in', this.checked)"/>
                <span>🍽️ Sit-down</span>
            </label>
            <label class="chk-label">
                <input type="checkbox" id="chk_fast" {fast_checked} onchange="toggleFilter('fast_food', this.checked)"/>
                <span>⚡ Quick bite</span>
            </label>
        </div>

        <script>
            function toggleFilter(key, isChecked) {{
                const url = new URL(window.parent.location.href);
                url.searchParams.set(key, isChecked ? "1" : "0");
                window.parent.location.assign(url.toString());
            }}
        </script>
    </body>
    </html>
    """
    components.html(checkboxes_html, height=36)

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
