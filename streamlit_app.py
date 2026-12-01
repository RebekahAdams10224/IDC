"""
Food Duel - Streamlit Application Entrypoint.
"""

import streamlit as st
import json
import random
from config import API_KEY, GLOBAL_CSS, ALL_CUISINES, ALL_MEAL_TYPES
from services import (
    fetch_places_cached,
    compute_routes,
    estimate_drive_mins,
    consolidate_chains,
    get_active_origin,
    get_filtered_pool_for_duel,
    start_duel_from_pool
)
from components import render_header_nav, render_cuisine_grid

# 1. Page Configuration & Theme
st.set_page_config(
    page_title="Food Duel",
    page_icon="🍽️",
    layout="centered",
    initial_sidebar_state="collapsed"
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
    st.session_state["single_location_input"] = st.session_state.device_gps_address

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
        st.session_state["single_location_input"] = st.session_state.device_gps_address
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
    st.markdown("<div style='text-align: center; margin-bottom: 20px;'><h1>🍽️ Food Duel</h1><p style='color: #6b7280; margin-top: -8px;'>Cure food indecision in under 60 seconds.</p></div>", unsafe_allow_html=True)

    st.radio(
        "Location Mode",
        ["📍 Current Device Location", "✏️ Type Address"],
        index=0 if st.session_state.location_mode == "📍 Current Device Location" else 1,
        key="loc_selector_radio",
        on_change=on_location_mode_change,
        horizontal=True,
        label_visibility="collapsed"
    )

    st.text_input(
        "Address",
        key="single_location_input",
        on_change=on_address_text_change,
        label_visibility="collapsed"
    )

    st.write("")
    st.session_state.max_drive = st.select_slider(
        "🚗 Maximum Drive Tolerance",
        options=[5, 10, 15, 20, 25, 30],
        value=st.session_state.max_drive,
        format_func=lambda x: f"{x} mins"
    )

    st.session_state.open_now_only = st.toggle("🕒 Open Right Now Only", value=st.session_state.open_now_only)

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

    st.markdown("<div style='text-align: center; margin-top: 2px; margin-bottom: 16px;'><h2>🍽️ What's the Mood?</h2></div>", unsafe_allow_html=True)

    # 1. Clean Checkboxes for Service Type (Side by Side)
    col_chk1, col_chk2 = st.columns(2)
    with col_chk1:
        st.session_state.only_dine_in = st.checkbox(
            "🍽️ Sit-down only",
            value=st.session_state.only_dine_in
        )
    with col_chk2:
        st.session_state.only_fast_food = st.checkbox(
            "⚡ Quick bite only",
            value=st.session_state.only_fast_food
        )

    # 2. Price Multi-Selector
    st.session_state.budget = st.multiselect(
        "Price range:",
        ["$", "$$", "$$$", "$$$$"],
        default=st.session_state.budget,
        placeholder="Select price levels (e.g. $, $$)"
    )

    # 3. Preferred Meals Selector (Optional)
    st.session_state.selected_meals = st.multiselect(
        "Craving a specific dish? (optional)",
        ALL_MEAL_TYPES,
        default=st.session_state.selected_meals,
        placeholder="e.g. Burgers, Tacos, Sushi, Pasta..."
    )

    # 4. Grid Instructions: Positioned IMMEDIATELY above the grid
    st.markdown(
        "<div style='text-align: center; margin-top: 14px; margin-bottom: 8px;'><p style='color: #6b7280; font-size: 0.88rem;'>Tap <b>1x for Green</b> (Craving), <b>2x for Red</b> (Veto), <b>3x to Clear</b>.</p></div>",
        unsafe_allow_html=True
    )

    # Interactive 1-Tap Grid
    render_cuisine_grid()

    # Clean spacing separating grid from action buttons
    st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)

    # Row 1: Primary Duel Action
    if st.button("⚔️ Duel Selected!", type="primary", use_container_width=True):
        success = start_duel_from_pool()
        if not success:
            st.error("Not enough open restaurants matched your selections within your drive time! Try increasing drive time or budget.")
        else:
            st.rerun()

    # Row 2: Roll the Dice & Skip Grid
    c_dice, c_skip = st.columns(2)
    with c_dice:
        if st.button(
            "🎲 Roll the Dice",
            use_container_width=True,
            help="Randomly selects a restaurant meeting your identified preferences"
        ):
            matched = get_filtered_pool_for_duel()
            if not matched:
                st.error("No restaurants matched your filters! Try relaxing your selections.")
            else:
                st.session_state.duel_champion = random.choice(matched)
                st.session_state.screen = "winner"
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
    st.progress(progress_val, text=f"Restaurant Showdown {st.session_state.round_num} of {st.session_state.total_rounds}")

    st.markdown("<div style='text-align: center; font-size: 1.15rem; font-weight: 700; margin-bottom: 12px;'>Which spot sounds better?</div>", unsafe_allow_html=True)

    # Contender A
    with st.container():
        st.markdown(f"""
        <div class="food-card">
            <span class="badge badge-primary">{champ['cuisine']}</span>
            <span class="badge">{champ['meal_type']}</span>
            <span class="badge">{champ['price']}</span>
            <h3 style="margin-top: 6px; margin-bottom: 2px;">{champ['name']}</h3>
            <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 8px;">🚗 {champ['drive_time']} mins away • ⭐ {champ['rating']} ({champ['reviews']})</p>
            <p style="font-size: 0.9rem; color: #374151; margin-bottom: 0;">{champ['desc']}</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button(f"😋 Choose {champ['name']}", key="btn_champ", type="primary", use_container_width=True):
            if st.session_state.duel_queue:
                st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
                st.session_state.round_num += 1
                st.rerun()
            else:
                st.session_state.screen = "winner"
                st.rerun()

    st.markdown("<div style='text-align: center; font-weight: 800; color: #9ca3af; margin: 8px 0;'>— OR —</div>", unsafe_allow_html=True)

    # Contender B
    with st.container():
        st.markdown(f"""
        <div class="food-card">
            <span class="badge badge-primary">{challenger['cuisine']}</span>
            <span class="badge">{challenger['meal_type']}</span>
            <span class="badge">{challenger['price']}</span>
            <h3 style="margin-top: 6px; margin-bottom: 2px;">{challenger['name']}</h3>
            <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 8px;">🚗 {challenger['drive_time']} mins away • ⭐ {challenger['rating']} ({challenger['reviews']})</p>
            <p style="font-size: 0.9rem; color: #374151; margin-bottom: 0;">{challenger['desc']}</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button(f"😋 Choose {challenger['name']}", key="btn_challenger", type="primary", use_container_width=True):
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
        st.session_state.rejected_ids.add(champ['place_id'])
        st.session_state.rejected_ids.add(challenger['place_id'])
        if len(st.session_state.duel_queue) >= 2:
            st.session_state.duel_champion = st.session_state.duel_queue.pop(0)
            st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
            st.session_state.round_num += 1
            st.rerun()
        else:
            refreshed = start_duel_from_pool()
            if not refreshed:
                st.warning("You've passed on the available spots! Try expanding your drive time.")
                st.session_state.screen = "setup"
            st.rerun()

# ==========================================
# SCREEN 3: Winner
# ==========================================
elif st.session_state.screen == "winner":
    render_header_nav()
    w = st.session_state.duel_champion

    st.markdown("<div style='text-align: center;'><h2>🎉 You Have a Winner!</h2></div>", unsafe_allow_html=True)

    st.markdown(f"""
    <div class="food-card" style="border: 2px solid #2563eb; box-shadow: 0 10px 25px rgba(37,99,235,0.15); margin-top: 10px;">
        <span class="badge badge-primary">{w['cuisine']}</span>
        <span class="badge">{w['meal_type']}</span>
        <span class="badge">{w['price']}</span>
        <h2 style="margin-top: 8px; margin-bottom: 2px; color: #1e3a8a;">{w['name']}</h2>
        <p style="color: #4b5563; font-size: 0.95rem; font-weight: 600; margin-bottom: 8px;">🚗 {w['drive_time']} mins away • ⭐ {w['rating']} ({w['reviews']} reviews)</p>
        <p style="font-size: 0.92rem; color: #374151; margin-bottom: 12px;">{w['desc']}</p>
        <div style="font-size: 0.85rem; color: #6b7280; border-top: 1px solid #f1f5f9; padding-top: 10px;">
            <p style="margin-bottom: 3px;">📍 {w['address']}</p>
            {f"<p style='margin-bottom: 0px;'>📞 {w['phone']}</p>" if w['phone'] else ""}
        </div>
    </div>
    """, unsafe_allow_html=True)

    nav_url = f"https://www.google.com/maps/dir/?api=1&destination={w['lat']},{w['lng']}"
    st.markdown(f"""
    <a href="{nav_url}" target="_blank" style="text-decoration: none;">
        <button style="width: 100%; border-radius: 14px; height: 3.2rem; font-size: 1.05rem; font-weight: 600; background-color: #2563eb; color: white; border: none; cursor: pointer; box-shadow: 0 4px 12px rgba(37,99,235,0.25); margin-bottom: 10px;">
            🗺️ Start Navigation in Google Maps
        </button>
    </a>
    """, unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔄 Play Again", use_container_width=True):
            st.session_state.screen = "cuisine_grid"
            start_duel_from_pool()
            st.rerun()
    with c2:
        if st.button("👀 Browse All", use_container_width=True):
            st.session_state.screen = "list"
            st.rerun()

# ==========================================
# SCREEN 4: Browse All Restaurants Directory
# ==========================================
elif st.session_state.screen == "list":
    render_header_nav()
    st.markdown("<div style='text-align: center; margin-bottom: 10px;'><h2>📍 Local Restaurants</h2></div>", unsafe_allow_html=True)

    lat, lng = get_active_origin()
    all_raw = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3))

    # Fast distance calculation for every restaurant
    for p in all_raw:
        p["drive_time"] = estimate_drive_mins(lat, lng, p["lat"], p["lng"])

    # Dedicated Live Filters for the Directory
    col_s1, col_s2 = st.columns([1.5, 1])
    with col_s1:
        search_kw = st.text_input("🔍 Search Name/Dish", placeholder="e.g. tacos, pizza...", label_visibility="collapsed")
    with col_s2:
        sort_by = st.selectbox("Sort", ["🚗 Closest", "⭐ Rating", "🔥 Reviews"], label_visibility="collapsed")

    c_f1, c_f2 = st.columns(2)
    with c_f1:
        chosen_cuisine = st.selectbox("Cuisine", ["All Cuisines"] + ALL_CUISINES, label_visibility="collapsed")
    with c_f2:
        chosen_price = st.selectbox("Price", ["All Prices", "$", "$$", "$$$", "$$$$"], label_visibility="collapsed")

    # Apply Directory-Specific Filters
    filtered = all_raw
    if search_kw:
        kw = search_kw.lower()
        filtered = [p for p in filtered if kw in p['name'].lower() or kw in p['cuisine'].lower() or kw in p['meal_type'].lower()]
    if chosen_cuisine != "All Cuisines":
        filtered = [p for p in filtered if chosen_cuisine.lower() in p['cuisine'].lower()]
    if chosen_price != "All Prices":
        filtered = [p for p in filtered if p.get('price') == chosen_price]

    unique_list = consolidate_chains(filtered)

    if sort_by == "🚗 Closest":
        unique_list.sort(key=lambda x: x["drive_time"])
    elif sort_by == "⭐ Rating":
        unique_list.sort(key=lambda x: (-x["rating"], x["drive_time"]))
    else:
        unique_list.sort(key=lambda x: (-x["reviews"], -x["rating"]))

    st.markdown(f"<p style='color: #6b7280; font-size: 0.88rem; margin-top: 4px; margin-bottom: 12px;'>Showing <b>{len(unique_list)}</b> restaurants near your location</p>", unsafe_allow_html=True)

    for r in unique_list:
        nav_url = f"https://www.google.com/maps/dir/?api=1&destination={r['lat']},{r['lng']}"
        st.markdown(f"""
        <div class="food-card">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                <div>
                    <span class="badge badge-primary">{r['cuisine']}</span>
                    <span class="badge">{r['meal_type']}</span>
                    <span class="badge">{r['price']}</span>
                </div>
                <span style="font-weight: 700; color: #2563eb; font-size: 0.88rem;">🚗 {r['drive_time']} mins</span>
            </div>
            <h3 style="margin-top: 8px; margin-bottom: 2px;">{r['name']}</h3>
            <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 6px;">⭐ {r['rating']} ({r['reviews']} reviews)</p>
            <p style="font-size: 0.88rem; color: #374151; margin-bottom: 8px;">{r['desc']}</p>
            <div style="display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #f8fafc; padding-top: 8px;">
                <span style="font-size: 0.8rem; color: #9ca3af;">📍 {r['address']}</span>
                <a href="{nav_url}" target="_blank" style="text-decoration: none; font-size: 0.85rem; font-weight: 600; color: #2563eb;">Directions ➡️</a>
            </div>
        </div>
        """, unsafe_allow_html=True)
