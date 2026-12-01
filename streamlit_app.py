"""
Food Duel - Streamlit Application Entrypoint.
"""

import streamlit as st
import json
import random
from config import API_KEY, GLOBAL_CSS, ALL_CUISINES, ALL_MEAL_TYPES
from state import init_session_state
from services import (
    fetch_places_cached,
    compute_routes,
    estimate_drive_mins,
    consolidate_chains,
    get_active_origin,
    get_filtered_pool_for_duel,
    start_duel_from_pool
)
from components import (
    render_header_nav,
    render_cuisine_grid,
    render_restaurant_card,
    render_directory_card
)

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
init_session_state()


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
  st.markdown(
      "<div style='text-align: center; margin-bottom: 20px;'><h1>🍽️ Food"
      " Duel</h1><p style='color: #6b7280; margin-top: -8px;'>Cure food"
      " indecision in under 60 seconds.</p></div>",
      unsafe_allow_html=True,
  )

  # Location Mode Selector outside form so changing radio updates address instantly
  loc_mode = st.radio(
      "Location Mode",
      ["📍 Current Device Location", "✏️ Type Address"],
      index=(
          0
          if st.session_state.location_mode == "📍 Current Device Location"
          else 1
      ),
      key="loc_selector_radio",
      horizontal=True,
      label_visibility="collapsed",
  )

  if loc_mode != st.session_state.location_mode:
    st.session_state.location_mode = loc_mode
    if loc_mode == "📍 Current Device Location":
      st.session_state.single_location_input = (
          st.session_state.device_gps_address
      )
    else:
      st.session_state.single_location_input = st.session_state.typed_address
    st.rerun()

  # Form wrapper GUARANTEES 1-click execution: no blur delay, no double-click
  with st.form("setup_form", border=False):
    addr_val = st.text_input(
        "Address",
        value=st.session_state.single_location_input,
        label_visibility="collapsed",
    )

    st.write("")
    max_drive_val = st.select_slider(
        "🚗 Maximum Drive Tolerance",
        options=[5, 10, 15, 20, 25, 30],
        value=st.session_state.max_drive,
        format_func=lambda x: f"{x} mins",
    )

    open_now_val = st.toggle(
        "🕒 Open Right Now Only", value=st.session_state.open_now_only
    )

    st.markdown(
        "<div style='margin-top: 14px;'></div>", unsafe_allow_html=True
    )

    # st.form_submit_button fires IMMEDIATELY on the very first click
    start_duel_clicked = st.form_submit_button(
        "⚔️ Start Food Duel!", type="primary", use_container_width=True
    )

    if start_duel_clicked:
      st.session_state.single_location_input = addr_val
      if loc_mode == "✏️ Type Address":
        st.session_state.typed_address = addr_val
      st.session_state.max_drive = max_drive_val
      st.session_state.open_now_only = open_now_val
      st.session_state.screen = "cuisine_grid"
      st.rerun()

  if st.button("👀 Browse All Local Restaurants", use_container_width=True):
    st.session_state.screen = "list"
    st.rerun()

# ==========================================
# SCREEN 1B: Cuisine & Meal Preferences Grid
# ==========================================
elif st.session_state.screen == "cuisine_grid":
    render_header_nav(key="nav_home_grid")

    st.markdown("<div style='text-align: center; margin-top: 2px; margin-bottom: 16px;'><h2>🍽️ What's the Mood?</h2></div>", unsafe_allow_html=True)

    # 1. Service Type Checkboxes (Side by Side)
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

    # 2. Price Multi-Selector (Default: $ and $$)
    st.session_state.budget = st.multiselect(
        "Price range:",
        ["$", "$$", "$$$", "$$$$"],
        default=st.session_state.budget if st.session_state.budget else ["$", "$$"],
        placeholder="Select price levels (e.g. $, $$)"
    )

    # 3. Preferred Meals Selector (Optional)
    st.session_state.selected_meals = st.multiselect(
        "Craving a specific dish? (optional)",
        ALL_MEAL_TYPES,
        default=st.session_state.selected_meals,
        placeholder="e.g. Burgers, Tacos, Sushi, Pasta..."
    )

    # 4. Grid Instructions
    st.markdown(
        "<div style='text-align: center; margin-top: 14px; margin-bottom: 8px;'><p style='color: #6b7280; font-size: 0.88rem;'>Tap <b>1x for Green</b> (Craving), <b>2x for Red</b> (Veto), <b>3x to Clear</b>.</p></div>",
        unsafe_allow_html=True
    )

    # 5. Interactive 1-Tap Grid
    render_cuisine_grid()

    st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)

    # Primary Duel Action
    if st.button("⚔️ Duel Selected!", type="primary", use_container_width=True):
        st.session_state.is_dice_roll = False
        success = start_duel_from_pool()
        if not success:
            st.error("No restaurants found within your drive time. Try increasing your drive tolerance slider!")
        else:
            st.rerun()

    # Secondary Options: Roll the Dice & View Full List (Equal Sized)
    c_dice, c_list = st.columns(2)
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
                st.session_state.is_dice_roll = True
                st.session_state.duel_champion = random.choice(matched)
                st.session_state.screen = "winner"
                st.rerun()

    with c_list:
        if st.button(
            "👀 View Full List",
            use_container_width=True,
            help="View all restaurants matching these filters without dueling"
        ):
            st.session_state.screen = "filtered_list"
            st.rerun()

# ==========================================
# SCREEN 2: Restaurant Showdowns
# ==========================================
elif st.session_state.screen == "duel":
    render_header_nav(key="nav_home_duel")

    champ = st.session_state.duel_champion
    challenger = st.session_state.duel_challenger

    progress_val = st.session_state.round_num / st.session_state.total_rounds
    st.progress(progress_val, text=f"Restaurant Showdown {st.session_state.round_num} of {st.session_state.total_rounds}")

    st.markdown("<div style='text-align: center; font-size: 1.15rem; font-weight: 700; margin-bottom: 12px;'>Which spot sounds better?</div>", unsafe_allow_html=True)

    # Contender A
    with st.container():
        render_restaurant_card(champ)
        if st.button(f"😋 Choose {champ['name']}", key="btn_champ", type="primary", use_container_width=True):
            if st.session_state.duel_queue:
                st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
                st.session_state.round_num += 1
                st.rerun()
            else:
                st.session_state.is_dice_roll = False
                st.session_state.screen = "winner"
                st.rerun()

    st.markdown("<div style='text-align: center; font-weight: 800; color: #9ca3af; margin: 8px 0;'>— OR —</div>", unsafe_allow_html=True)

    # Contender B
    with st.container():
        render_restaurant_card(challenger)
        if st.button(f"😋 Choose {challenger['name']}", key="btn_challenger", type="primary", use_container_width=True):
            st.session_state.duel_champion = challenger
            if st.session_state.duel_queue:
                st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
                st.session_state.round_num += 1
                st.rerun()
            else:
                st.session_state.is_dice_roll = False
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
# SCREEN 3: Winner Podium
# ==========================================
elif st.session_state.screen == "winner":
    render_header_nav(key="nav_home_winner")
    w = st.session_state.duel_champion

    if st.session_state.get("is_dice_roll", False):
        st.markdown(
            "<div style='text-align: center;'><h2>🎲 The Dice Have Spoken!</h2><p style='color: #6b7280; font-size: 0.9rem; margin-top: -6px;'>Here is your randomly selected spot</p></div>",
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            "<div style='text-align: center;'><h2>🎉 You Have a Winner!</h2><p style='color: #6b7280; font-size: 0.9rem; margin-top: -6px;'>Tournament Champion</p></div>",
            unsafe_allow_html=True
        )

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
        <button style="width: 100%; border-radius: 14px; height: 3.2rem; font-size: 1.05rem; font-weight: 600; background-color: #2563eb; color: white; border: none; cursor: pointer; box-shadow: 0 4px 12px rgba(37,99,235,0.25); margin-bottom: 12px;">
            🗺️ Start Navigation in Google Maps
        </button>
    </a>
    """, unsafe_allow_html=True)

    if st.session_state.get("is_dice_roll", False):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div class="btn-reroll-wrap">', unsafe_allow_html=True)
            if st.button("🎲 Re-Roll Dice", key="dice_reroll_action", use_container_width=True):
                matched = get_filtered_pool_for_duel()
                if matched:
                    other_options = [p for p in matched if p["place_id"] != w["place_id"]]
                    st.session_state.duel_champion = random.choice(other_options if other_options else matched)
                    st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        with c2:
            st.markdown('<div class="btn-duel-wrap">', unsafe_allow_html=True)
            if st.button("⚔️ Duel Instead", key="dice_duel_action", use_container_width=True):
                st.session_state.is_dice_roll = False
                success = start_duel_from_pool()
                if success:
                    st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        if st.button("👀 Browse All Local Spots", use_container_width=True):
            st.session_state.screen = "list"
            st.rerun()

    else:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("⚔️ Play Again", use_container_width=True):
                st.session_state.screen = "cuisine_grid"
                start_duel_from_pool()
                st.rerun()
        with c2:
            if st.button("👀 Browse All", use_container_width=True):
                st.session_state.screen = "list"
                st.rerun()

# ==========================================
# SCREEN 4: Browse All Restaurants Directory (Unfiltered)
# ==========================================
elif st.session_state.screen == "list":
    render_header_nav(key="nav_home_list")

    st.markdown(
        f"<div style='text-align: center; margin-bottom: 16px;'><h2 style='margin-top: 0px;'>📍 Local Restaurants</h2><p style='color: #6b7280; font-size: 0.88rem; margin-top: -6px;'>Explore all spots near {st.session_state.single_location_input}</p></div>",
        unsafe_allow_html=True
    )

    lat, lng = get_active_origin()
    all_raw = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3))

    for p in all_raw:
        p["drive_time"] = estimate_drive_mins(lat, lng, p["lat"], p["lng"])

    # 1. Search Box
    search_kw = st.text_input(
        "🔍 Search by Name, Dish, or Keyword",
        placeholder="e.g. tacos, burgers, pizza, sushi..."
    )

    # 2. Cuisine and Sort Dropdowns
    col_cuis, col_sort = st.columns(2)
    with col_cuis:
        chosen_cuisine = st.selectbox("🍽️ Cuisine Style", ["All Cuisines"] + ALL_CUISINES)

    with col_sort:
        sort_by = st.selectbox(
            "⚡ Sort Results By",
            ["🚗 Closest Drive Time", "⭐ Highest Customer Rating", "🔥 Most Reviews"]
        )

    # 3. Two-Way Min/Max Price Range Slider
    price_tiers = ["$", "$$", "$$$", "$$$$"]
    min_price, max_price = st.select_slider(
        "💲 Price Range",
        options=price_tiers,
        value=("$", "$$"),
        help="Drag handles to set your minimum and maximum budget"
    )

    min_idx = price_tiers.index(min_price)
    max_idx = price_tiers.index(max_price)
    allowed_prices = price_tiers[min_idx : max_idx + 1]

    # 4. Drive Distance Slider
    dir_max_drive = st.select_slider(
        "🚗 Maximum Drive Distance",
        options=[5, 10, 15, 20, 25, 30, 35],
        value=st.session_state.max_drive,
        format_func=lambda x: f"{x} mins"
    )

    # 5. Service Option Checkboxes (Open Now, Sit-Down, Quick Bite)
    col_t1, col_t2, col_t3 = st.columns(3)
    with col_t1:
        only_open = st.checkbox("🕒 Open Now", value=False)
    with col_t2:
        only_dine = st.checkbox("🍴 Sit-Down Only", value=False)
    with col_t3:
        only_fast = st.checkbox("⚡ Quick Bite", value=False)

    # 6. Apply All Active Filters
    filtered = [p for p in all_raw if p["drive_time"] <= dir_max_drive]

    if only_open:
        filtered = [p for p in filtered if p.get("open_now", True)]

    if only_dine and not only_fast:
        filtered = [p for p in filtered if p.get("dine_in", True)]
    elif only_fast and not only_dine:
        filtered = [
            p for p in filtered
            if not p.get("dine_in", True)
            or p.get("price") == "$"
            or any(w in p["name"].lower() for w in ["fast", "express", "drive-thru", "taco bell", "mcdonald", "wendy", "burger king", "kfc", "subway"])
        ]

    if search_kw:
        kw = search_kw.lower().strip()
        filtered = [
            p for p in filtered
            if kw in p["name"].lower()
            or kw in p["cuisine"].lower()
            or kw in p["meal_type"].lower()
            or kw in p["desc"].lower()
        ]

    if chosen_cuisine != "All Cuisines":
        filtered = [p for p in filtered if chosen_cuisine.lower() in p["cuisine"].lower()]

    filtered = [p for p in filtered if p.get("price") in allowed_prices]

    unique_list = consolidate_chains(filtered)

    # 7. Apply Sorting
    if "Closest" in sort_by:
        unique_list.sort(key=lambda x: (x["drive_time"], -x["rating"]))
    elif "Highest" in sort_by:
        unique_list.sort(key=lambda x: (-x["rating"], x["drive_time"]))
    else:
        unique_list.sort(key=lambda x: (-x["reviews"], -x["rating"]))

    # 8. Summary Count
    st.markdown(
        f"<p style='color: #6b7280; font-size: 0.88rem; margin-top: 14px; margin-bottom: 12px;'>Showing <b>{len(unique_list)}</b> restaurants between {min_price} and {max_price} within {dir_max_drive} mins</p>",
        unsafe_allow_html=True
    )

    if not unique_list:
        st.info("No restaurants matched these specific filters. Try expanding your price range or drive distance.")

    for r in unique_list:
        render_directory_card(r)

# ==========================================
# SCREEN 4B: Filtered List (From Mood Screen)
# ==========================================
elif st.session_state.screen == "filtered_list":
    render_header_nav(key="nav_home_filtered_list")

    st.markdown(
        "<div style='text-align: center; margin-top: 2px; margin-bottom: 12px;'><h2>🎯 Matching Restaurants</h2><p style='color: #6b7280; font-size: 0.88rem; margin-top: -6px;'>Filtered by your mood & cravings</p></div>",
        unsafe_allow_html=True
    )

    matched_restaurants = get_filtered_pool_for_duel()

    if not matched_restaurants:
        st.warning("No restaurants matched all of your selected criteria. Try adjusting your budget, drive time, or cuisine choices.")
        if st.button("Adjust Mood Settings", use_container_width=True):
            st.session_state.screen = "cuisine_grid"
            st.rerun()
    else:
        st.markdown(
            f"<p style='color: #6b7280; font-size: 0.88rem; margin-bottom: 12px;'>Found <b>{len(matched_restaurants)}</b> spots matching your preferences</p>",
            unsafe_allow_html=True
        )

        for r in matched_restaurants:
            render_directory_card(r)
