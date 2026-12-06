"""
Session state initialization, default values, and navigation history.
Defaults location mode to '📍 Current Device Location'.
"""

import streamlit as st
from config import ALL_CUISINES


def init_session_state():
    """Initializes all session state variables cleanly with back-stack support."""
    if "screen" not in st.session_state:
        st.session_state.screen = "setup"

    # Screen history stack for intuitive back-button navigation
    if "history" not in st.session_state:
        st.session_state.history = []

    # Default directly to device GPS
    if "location_mode" not in st.session_state:
        st.session_state.location_mode = "📍 Current Device Location"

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


def navigate_to(next_screen):
    """Pushes the current screen to history and navigates forward."""
    if "history" not in st.session_state:
        st.session_state.history = []
    
    current = st.session_state.get("screen", "setup")
    if current != next_screen:
        st.session_state.history.append(current)
    st.session_state.screen = next_screen


def go_back():
    """Pops the previous screen from history and navigates back."""
    if "history" in st.session_state and st.session_state.history:
        prev_screen = st.session_state.history.pop()
        st.session_state.screen = prev_screen
    else:
        st.session_state.screen = "setup"


def reset_to_home():
    """Returns to the setup screen and clears screen history."""
    st.session_state.screen = "setup"
    st.session_state.history = []
    st.session_state.rejected_ids = set()
    st.session_state.duel_champion = None
    st.session_state.duel_challenger = None
    st.session_state.duel_queue = []
    st.session_state.round_num = 1
    st.session_state.is_dice_roll = False
