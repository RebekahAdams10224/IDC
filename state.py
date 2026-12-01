"""
Session state initialization, default values, and navigation resets.
"""

import streamlit as st
from config import ALL_CUISINES


def init_session_state():
    """Initializes all session state variables cleanly without hardcoded city defaults."""
    if "screen" not in st.session_state:
        st.session_state.screen = "setup"

    # Default to 'Type Address' so users anywhere can enter their city/zip
    if "location_mode" not in st.session_state:
        st.session_state.location_mode = "✏️ Type Address"

    # Location values start empty and are populated dynamically by user input or GPS
    if "single_location_input" not in st.session_state:
        st.session_state.single_location_input = ""

    if "device_gps_address" not in st.session_state:
        st.session_state.device_gps_address = ""

    if "typed_address" not in st.session_state:
        st.session_state.typed_address = ""

    # Tournament preferences
    if "max_drive" not in st.session_state:
        st.session_state.max_drive = 15

    if "open_now_only" not in st.session_state:
        st.session_state.open_now_only = False

    if "budget" not in st.session_state:
        st.session_state.budget = ["$", "$$"]

    if "selected_meals" not in st.session_state:
        st.session_state.selected_meals = []

    if "only_dine_in" not in st.session_state:
        st.session_state.only_dine_in = False

    if "only_fast_food" not in st.session_state:
        st.session_state.only_fast_food = False

    # Cuisine tri-state mapping (0 = neutral, 1 = craving, -1 = veto)
    if "cuisine_states" not in st.session_state:
        st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

    # Bracket and Showdown state
    if "rejected_ids" not in st.session_state:
        st.session_state.rejected_ids = set()

    if "duel_champion" not in st.session_state:
        st.session_state.duel_champion = None

    if "duel_challenger" not in st.session_state:
        st.session_state.duel_challenger = None

    if "duel_queue" not in st.session_state:
        st.session_state.duel_queue = []

    if "round_num" not in st.session_state:
        st.session_state.round_num = 1

    if "total_rounds" not in st.session_state:
        st.session_state.total_rounds = 5

    if "is_dice_roll" not in st.session_state:
        st.session_state.is_dice_roll = False

    if "filtered_dice_pool" not in st.session_state:
        st.session_state.filtered_dice_pool = []


def reset_to_home():
    """Returns to the setup screen while preserving user location and settings."""
    st.session_state.screen = "setup"
    st.session_state.rejected_ids = set()
    st.session_state.duel_champion = None
    st.session_state.duel_challenger = None
    st.session_state.duel_queue = []
    st.session_state.round_num = 1
    st.session_state.is_dice_roll = False
