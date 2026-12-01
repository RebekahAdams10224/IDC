"""Food Duel - Streamlit Application Entrypoint."""

import json
from components import render_cuisine_grid, render_header_nav
from config import ALL_CUISINES, ALL_MEAL_TYPES, API_KEY, GLOBAL_CSS
from services import (
    compute_routes,
    consolidate_chains,
    estimate_drive_mins,
    fetch_places_cached,
    get_active_origin,
    start_duel_from_pool,
)
import streamlit as st

# 1. Page Configuration & Theme
st.set_page_config(
    page_title="Food Duel",
    page_icon="🍽️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

if not API_KEY:
  st.error("Please add GOOGLE_MAPS_API_KEY in your Streamlit Secrets.")
  st.stop()

# 2. Session State Initialization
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
if "budget" not in st.session_state:
  st.session_state.budget = ["$", "$$", "$$$", "$$$$"]
if "selected_meals" not in st.session_state:
  st.session_state.selected_meals = []
if "pool" not in st.session_state:
  st.session_state.pool = []
if "rejected_ids" not in st.session_state:
  st.session_state.rejected_ids = set()

if "cuisine_states" not in st.session_state:
  st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

# Read incoming selection from Grid JS bridge
query_params = st.query_params
if "grid_data" in query_params:
  try:
    raw_states = json.loads(query_params["grid_data"])
    st.session_state.cuisine_states.update(raw_states)
  except Exception:
    pass
  st.query_params.clear()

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


def on_location_mode_change():
  chosen = st.session_state.loc_selector_radio
  st.session_state.location_mode = chosen
  if chosen == "📍 Current Device Location":
    st.session_state["single_location_input"] = (
        st.session_state.device_gps_address
    )
  else:
    st.session_state["single_location_input"] = st.session_state.typed_address


def on_address_text_change():
  val = st.session_state["single_location_input"]
  if st.session_state.location_mode == "✏️ Type Address":
    st.session_state.typed_address = val


# ==========================================
# SCREEN 1: Setup & Starting Gate
# ==========================================
if st.session_state.screen == "setup":
  st.markdown(
      "<div style='text-align: center; margin-bottom: 20px;'><h1>🍽️ Food"
      " Duel</h1><p style='color: #6b7280; margin-top: -8px;'>Cure food"
      " indecision in under 60 seconds.</p></div>",
      unsafe_allow_html=True,
  )

  st.radio(
      "Location Mode",
      ["📍 Current Device Location", "✏️ Type Address"],
      index=0
      if st.session_state.location_mode == "📍 Current Device Location"
      else 1,
      key="loc_selector_radio",
      on_change=on_location_mode_change,
      horizontal=True,
      label_visibility="collapsed",
  )

  st.text_input(
      "Address",
      key="single_location_input",
      on_change=on_address_text_change,
      label_visibility="collapsed",
  )

  st.write("")
  st.session_state.max_drive = st.select_slider(
      "🚗 Maximum Drive Tolerance",
      options=[5, 10, 15, 20, 25, 30],
      value=st.session_state.max_drive,
      format_func=lambda x: f"{x} mins",
  )

  st.session_state.open_now_only = st.toggle(
      "🕒 Open Right Now Only", value=st.session_state.open_now_only
  )

  st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)

  if st.button("⚔️ Start Food Duel!", type="primary", use_container_width=True):
    st.session_state.screen = "cuisine_grid"
    st.rerun()

  if st.button("👀 Browse All Local Restaurants", use_container_width=True):
    st.session_state.screen = "list"
    st.rerun()

# ==========================================
# SCREEN 1B: Cuisine & Meal Preferences Grid
# ==========================================
elif st.session_state.screen == "cuisine_grid":
  render_header_nav()

  st.markdown(
      "<div style='text-align: center; margin-top: 2px; margin-bottom:"
      " 16px;'><h2>🍽️ What's the Mood?</h2></div>",
      unsafe_allow_html=True,
  )

  col_chk1, col_chk2 = st.columns(2)
  with col_chk1:
    st.session_state.only_dine_in = st.checkbox(
        "🍽️ Sit-down only",
        value=st.session_state.only_dine_in,
    )
  with col_chk2:
    st.session_state.only_fast_food = st.checkbox(
        "⚡ Quick bite only",
        value=st.session_state.only_fast_food,
    )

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

  st.markdown(
      "<div style='text-align: center; margin-top: 14px; margin-bottom:"
      " 8px;'><p style='color: #6b7280; font-size: 0.88rem;'>Tap <b>1x for"
      " Green</b> (Craving), <b>2x for Red</b> (Veto), <b>3x to"
      " Clear</b>.</p></div>",
      unsafe_allow_html=True,
  )

  render_cuisine_grid()

  st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)

  c_start, c_skip = st.columns([1.5, 1])
  with c_start:
    if st.button("⚔️ Duel Selected!", type="primary", use_container_width=True):
      success = start_duel_from_pool()
      if not success:
        st.error(
            "Not enough open restaurants matched your selections within your"
            " drive time! Try increasing drive time or budget."
        )
      else:
        st.rerun()

  with c_skip:
    if st.button("Skip Grid ➡️ Show List", use_container_width=True):
      st.session_state.screen = "list"
      st.rerun()

# ==========================================
# SCREEN 2: Restaurant Showdowns
# ==========================================
elif st.session_state.screen == "duel":
  render_header_nav()

  champ = st.session_state.duel_champion
  challenger = st.session_state.duel_challenger

  progress_val = st.session_state.round_num / st.session_state.total_rounds
  st.progress(
      progress_val,
      text=(
          f"Restaurant Showdown {st.session_state.round_num} of"
          f" {st.session_state.total_rounds}"
      ),
  )

  st.markdown(
      "<div style='text-align: center; font-size: 1.15rem; font-weight: 700;"
      " margin-bottom: 12px;'>Which spot sounds better?</div>",
      unsafe_allow_html=True,
  )

  # Contender A
  with st.container():
    st.markdown(
        f"""
        <div class="food-card">
            <span class="badge badge-primary">{champ['cuisine']}</span>
            <span class="badge">{champ['meal_type']}</span>
            <span class="badge">{champ['price']}</span>
            <h3 style="margin-top: 6px; margin-bottom: 2px;">{champ['name']}</h3>
            <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 8px;">🚗 {champ['drive_time']} mins away • ⭐ {champ['rating']} ({champ['reviews']})</p>
            <p style="font-size: 0.9rem; color: #374151; margin-bottom: 0;">{champ['desc']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(
        f"😋 Choose {champ['name']}",
        key="btn_champ",
        type="primary",
        use_container_width=True,
    ):
      if st.session_state.duel_queue:
        st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
        st.session_state.round_num += 1
        st.rerun()
      else:
        st.session_state.screen = "winner"
        st.rerun()

  st.markdown(
      "<div style='text-align: center; margin: 4px 0; font-weight: bold; color:"
      " #9ca3af;'>VS</div>",
      unsafe_allow_html=True,
  )

  # Contender B
  with st.container():
    st.markdown(
        f"""
        <div class="food-card">
            <span class="badge badge-primary">{challenger['cuisine']}</span>
            <span class="badge">{challenger['meal_type']}</span>
            <span class="badge">{challenger['price']}</span>
            <h3 style="margin-top: 6px; margin-bottom: 2px;">{challenger['name']}</h3>
            <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 8px;">🚗 {challenger['drive_time']} mins away • ⭐ {challenger['rating']} ({challenger['reviews']})</p>
            <p style="font-size: 0.9rem; color: #374151; margin-bottom: 0;">{challenger['desc']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(
        f"😋 Choose {challenger['name']}",
        key="btn_challenger",
        type="primary",
        use_container_width=True,
    ):
      st.session_state.duel_champion = challenger
      if st.session_state.duel_queue:
        st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
        st.session_state.round_num += 1
        st.rerun()
      else:
        st.session_state.screen = "winner"
        st.rerun()

  # Pass / Neither Button
  st.markdown("<div style='margin-top: 14px;'></div>", unsafe_allow_html=True)
  if st.button("🤷 Pass on Both", use_container_width=True):
    st.session_state.rejected_ids.add(champ["place_id"])
    st.session_state.rejected_ids.add(challenger["place_id"])
    if len(st.session_state.duel_queue) >= 2:
      st.session_state.duel_champion = st.session_state.duel_queue.pop(0)
      st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
      st.session_state.round_num += 1
      st.rerun()
    elif len(st.session_state.duel_queue) == 1:
      st.session_state.duel_champion = st.session_state.duel_queue.pop(0)
      st.session_state.screen = "winner"
      st.rerun()
    else:
      st.session_state.screen = "list"
      st.rerun()

# ==========================================
# SCREEN 3: Champion Winner
# ==========================================
elif st.session_state.screen == "winner":
  render_header_nav()
  winner = st.session_state.duel_champion

  st.balloons()
  st.markdown(
      "<div style='text-align: center; margin-bottom: 16px;'><h1>🎉 We Have a"
      " Winner!</h1><p style='color: #6b7280; font-size: 1rem;'>Your official"
      " food champion for tonight.</p></div>",
      unsafe_allow_html=True,
  )

  st.markdown(
      f"""
    <div class="food-card" style="border: 2px solid #2563eb;">
        <span class="badge badge-primary">{winner['cuisine']}</span>
        <span class="badge">{winner['meal_type']}</span>
        <span class="badge">{winner['price']}</span>
        <h2 style="margin-top: 6px; margin-bottom: 4px;">{winner['name']}</h2>
        <p style="color: #6b7280; font-size: 0.9rem; margin-bottom: 12px;">🚗 {winner['drive_time']} mins away • ⭐ {winner['rating']} ({winner['reviews']} reviews)</p>
        <p style="font-size: 0.95rem; color: #374151; margin-bottom: 8px;">{winner['desc']}</p>
        <p style="font-size: 0.85rem; color: #6b7280; margin-bottom: 0;">📍 {winner['address']}</p>
    </div>
    """,
      unsafe_allow_html=True,
  )

  maps_url = f"https://www.google.com/maps/dir/?api=1&destination={winner['lat']},{winner['lng']}"
  st.link_button(
      "📍 Open in Google Maps (Navigate)", maps_url, use_container_width=True
  )

  c1, c2 = st.columns(2)
  with c1:
    if st.button("⚔️ Rematch Duel", use_container_width=True):
      start_duel_from_pool()
      st.rerun()
  with c2:
    if st.button("👀 Browse Other Spots", use_container_width=True):
      st.session_state.screen = "list"
      st.rerun()

# ==========================================
# SCREEN 4: Unconstrained Full Restaurant Directory
# ==========================================
elif st.session_state.screen == "list":
  render_header_nav()

  st.markdown(
      "<div style='text-align: center; margin-bottom: 16px;'><h2>🍽️ All"
      " Nearby Restaurants</h2></div>",
      unsafe_allow_html=True,
  )

  lat, lng = get_active_origin()
  all_local_places = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3))

  for p in all_local_places:
    p["drive_time"] = estimate_drive_mins(lat, lng, p["lat"], p["lng"])

  unique_all = consolidate_chains(all_local_places)

  # Interactive In-List Filter Bar
  col_s1, col_s2 = st.columns([1.5, 1])
  with col_s1:
    search_query = st.text_input(
        "Search restaurants or dishes",
        placeholder="🔍 Search name or food...",
        label_visibility="collapsed",
    )
  with col_s2:
    selected_cuisine_filter = st.selectbox(
        "Cuisine", ["All Cuisines"] + ALL_CUISINES, label_visibility="collapsed"
    )

  col_f1, col_f2 = st.columns(2)
  with col_f1:
    list_price_filter = st.multiselect(
        "Price",
        ["$", "$$", "$$$", "$$$$"],
        default=["$", "$$", "$$$", "$$$$"],
        label_visibility="collapsed",
    )
  with col_f2:
    list_sort = st.selectbox(
        "Sort By",
        ["Shortest Drive", "Highest Rating", "Most Reviews"],
        label_visibility="collapsed",
    )

  list_max_drive = st.slider(
      "Distance Cap", 5, 35, 25, format="%d mins", label_visibility="collapsed"
  )

  # Apply Filters
  display_list = [p for p in unique_all if p["drive_time"] <= list_max_drive]

  if list_price_filter:
    display_list = [p for p in display_list if p["price"] in list_price_filter]

  if selected_cuisine_filter != "All Cuisines":
    display_list = [
        p
        for p in display_list
        if selected_cuisine_filter.lower() in p["cuisine"].lower()
    ]

  if search_query:
    q = search_query.lower()
    display_list = [
        p
        for p in display_list
        if q in p["name"].lower()
        or q in p["meal_type"].lower()
        or q in p["desc"].lower()
    ]

  # Apply Sorting
  if list_sort == "Shortest Drive":
    display_list.sort(key=lambda x: (x["drive_time"], -x["rating"]))
  elif list_sort == "Highest Rating":
    display_list.sort(key=lambda x: (-x["rating"], x["drive_time"]))
  elif list_sort == "Most Reviews":
    display_list.sort(key=lambda x: (-x["reviews"], x["drive_time"]))

  st.caption(f"Showing {len(display_list)} restaurants matching your filters")

  for p in display_list:
    st.markdown(
        f"""
        <div class="food-card">
            <span class="badge badge-primary">{p['cuisine']}</span>
            <span class="badge">{p['meal_type']}</span>
            <span class="badge">{p['price']}</span>
            <h3 style="margin-top: 6px; margin-bottom: 2px;">{p['name']}</h3>
            <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 6px;">🚗 {p['drive_time']} mins away • ⭐ {p['rating']} ({p['reviews']})</p>
            <p style="font-size: 0.88rem; color: #374151; margin-bottom: 8px;">{p['desc']}</p>
            <a href="https://www.google.com/maps/dir/?api=1&destination={p['lat']},{p['lng']}" target="_blank" style="font-size: 0.85rem; color: #2563eb; text-decoration: none; font-weight: 600;">Directions & Maps ↗</a>
        </div>
        """,
        unsafe_allow_html=True,
    )
