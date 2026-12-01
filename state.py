"""
Session state initialization and cross-turn bridge.
"""

import streamlit as st
import json
from config import ALL_CUISINES


def init_session_state():
  if "screen" not in st.session_state:
    st.session_state.screen = "setup"
  if "device_gps_coords" not in st.session_state:
    st.session_state.device_gps_coords = (39.6284, -84.1594)
  if "device_gps_address" not in st.session_state:
    st.session_state.device_gps_address = "Centerville, OH"
  if "typed_address" not in st.session_state:
    st.session_state.typed_address = "Centerville, OH"
  if "location_mode" not in st.session_state:
    st.session_state.location_mode = "📍 Current Device Location"
  if "single_location_input" not in st.session_state:
    st.session_state["single_location_input"] = (
        st.session_state.device_gps_address
    )

  if "max_drive" not in st.session_state:
    st.session_state.max_drive = 20
  if "open_now_only" not in st.session_state:
    st.session_state.open_now_only = False
  if "only_dine_in" not in st.session_state:
    st.session_state.only_dine_in = False
  if "only_fast_food" not in st.session_state:
    st.session_state.only_fast_food = False

  # DEFAULT PRICE RANGE: $ and $$
  if "budget" not in st.session_state:
    st.session_state.budget = ["$", "$$"]

  if "selected_meals" not in st.session_state:
    st.session_state.selected_meals = []
  if "pool" not in st.session_state:
    st.session_state.pool = []
  if "rejected_ids" not in st.session_state:
    st.session_state.rejected_ids = set()
  if "cuisine_states" not in st.session_state:
    st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

  # Duel variables
  if "duel_champion" not in st.session_state:
    st.session_state.duel_champion = None
  if "duel_challenger" not in st.session_state:
    st.session_state.duel_challenger = None
  if "duel_queue" not in st.session_state:
    st.session_state.duel_queue = []
  if "round_num" not in st.session_state:
    st.session_state.round_num = 1
  if "total_rounds" not in st.session_state:
    st.session_state.total_rounds = 4

  # Read parameters sent from the interactive JS grid
  query_params = st.query_params
  if "grid_data" in query_params:
    try:
      raw = json.loads(query_params["grid_data"])
      st.session_state.cuisine_states.update(raw)
    except Exception:
      pass
    st.query_params.clear()


def reset_to_home():
  st.session_state.screen = "setup"
  st.session_state.duel_champion = None
  st.session_state.duel_challenger = None
  st.session_state.duel_queue = []
  st.session_state.rejected_ids.clear()
