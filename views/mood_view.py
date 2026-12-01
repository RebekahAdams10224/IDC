"""Screen 1B: Cuisine Matrix, Filters, & Roll the Dice."""

import random
from components.cuisine_grid import render_cuisine_grid
from components.nav import render_header_nav
from config import ALL_MEAL_TYPES
from services.duel_engine import (
    get_filtered_pool_for_duel,
    start_duel_from_pool,
)
import streamlit as st


def render_mood_screen():
  render_header_nav()
  st.markdown(
      "<div style='text-align: center; margin-top: 2px; margin-bottom:"
      " 16px;'><h2>🍽️ What's the Mood?</h2></div>",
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

  st.markdown(
      "<div style='text-align: center; margin-top: 14px; margin-bottom:"
      " 8px;'><p style='color: #6b7280; font-size: 0.88rem;'>Tap <b>1x for"
      " Green</b> (Craving), <b>2x for Red</b> (Veto), <b>3x to"
      " Clear</b>.</p></div>",
      unsafe_allow_html=True,
  )

  render_cuisine_grid()

  st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)

  # Row 1: Primary Duel Action
  if st.button("⚔️ Duel Selected!", type="primary", use_container_width=True):
    success = start_duel_from_pool()
    if not success:
      st.error(
          "Not enough open restaurants matched your selections within your"
          " drive time! Try increasing drive time or budget."
      )
    else:
      st.rerun()

  # Row 2: Roll the Dice & Skip to Directory
  c_dice, c_skip = st.columns(2)
  with c_dice:
    if st.button(
        "🎲 Roll the Dice",
        use_container_width=True,
        help=(
            "Randomly selects a restaurant meeting your identified preferences"
        ),
    ):
      matched = get_filtered_pool_for_duel()
      if not matched:
        st.error(
            "No restaurants matched your filters! Try relaxing your selections."
        )
      else:
        st.session_state.duel_champion = random.choice(matched)
        st.session_state.screen = "winner"
        st.rerun()

  with c_skip:
    if st.button("Skip Grid ➡️ Show List", use_container_width=True):
      st.session_state.screen = "list"
      st.rerun()
