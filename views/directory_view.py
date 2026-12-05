"""Screen 4: Browse All Restaurants Directory with Live Filtering."""

import streamlit as st
from components.cards import render_directory_card
from components.nav import render_header_nav
from config import ALL_CUISINES, ALL_MEAL_TYPES, API_KEY
from services.places import fetch_places_cached
from services.routing import (
    consolidate_chains,
    estimate_drive_mins,
    get_active_origin,
)


def render_directory_screen():
    render_header_nav(key="nav_directory")
    
    loc_display = st.session_state.get("single_location_input", "your location")
    st.markdown(
        f"<div style='text-align: center; margin-bottom: 12px;'>"
        f"<h2 style='margin-top: 0px;'>📍 Local Restaurants</h2>"
        f"<p style='color: #6b7280; font-size: 0.88rem; margin-top: -6px;'>Explore spots near {loc_display}</p>"
        f"</div>",
        unsafe_allow_html=True,
    )

    lat, lng = get_active_origin()
    addr_name = st.session_state.get("single_location_input", "")
    all_raw = fetch_places_cached(
        API_KEY, round(lat, 3), round(lng, 3), location_name=addr_name
    )

    for p in all_raw:
        p["drive_time"] = estimate_drive_mins(lat, lng, p["lat"], p["lng"])

    # Search Bar
    search_kw = st.text_input(
        "🔍 Search by Name, Dish, or Keyword",
        placeholder="e.g. tacos, pasta, empanadas, sushi, gyro...",
    )

    # Filters Row 1: Cuisine & Sort
    col_cuis, col_sort = st.columns(2)
    with col_cuis:
        chosen_cuisine = st.selectbox(
            "🍽️ Cuisine Style", ["All Cuisines"] + ALL_CUISINES
        )
    with col_sort:
        sort_by = st.selectbox(
            "⚡ Sort Results By",
            ["🚗 Closest Drive Time", "⭐ Highest Rating", "🔥 Most Reviews"],
        )

    # Filters Row 2: Price Slider & Drive Time
    price_tiers = ["$", "$$", "$$$", "$$$$"]
    min_price, max_price = st.select_slider(
        "💲 Price Range (Min to Max)",
        options=price_tiers,
        value=("$", "$$"),
        help="Drag handles to set your minimum and maximum budget",
    )
    min_idx = price_tiers.index(min_price)
    max_idx = price_tiers.index(max_price)
    allowed_prices = price_tiers[min_idx : max_idx + 1]

    dir_max_drive = st.select_slider(
        "🚗 Maximum Drive Tolerance",
        options=[5, 10, 15, 20, 25, 30, 35],
        value=st.session_state.get("max_drive", 15),
        format_func=lambda x: f"{x} mins",
    )

    # Filters Row 3: Service Format Toggles
    col_t1, col_t2, col_t3 = st.columns(3)
    with col_t1:
        only_open = st.checkbox("🕒 Open Now", value=False)
    with col_t2:
        only_dine = st.checkbox("🍴 Sit-Down Only", value=False)
    with col_t3:
        only_fast = st.checkbox("⚡ Quick Bite", value=False)

    # -------------------------------------------------------------
    # Apply Filtering
    # -------------------------------------------------------------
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
            or any(
                w in p["name"].lower()
                for w in [
                    "fast", "express", "drive-thru", "taco bell", "mcdonald",
                    "wendy", "burger king", "kfc", "subway", "popeyes", "chipotle"
                ]
            )
        ]

    if search_kw:
        kw = search_kw.lower().strip()
        filtered = [
            p for p in filtered
            if kw in p["name"].lower()
            or kw in p.get("cuisine", "").lower()
            or any(kw in m.lower() for m in p.get("meal_types", []))
            or kw in p.get("desc", "").lower()
            or kw in p.get("reviews_text", "").lower()
        ]

    if chosen_cuisine != "All Cuisines":
        filtered = [
            p for p in filtered if chosen_cuisine.lower() in p.get("cuisine", "").lower()
        ]

    filtered = [p for p in filtered if p.get("price") in allowed_prices]

    unique_list = consolidate_chains(filtered)

    if "Closest" in sort_by:
        unique_list.sort(key=lambda x: (x["drive_time"], -x["rating"]))
    elif "Highest" in sort_by:
        unique_list.sort(key=lambda x: (-x["rating"], x["drive_time"]))
    else:
        unique_list.sort(key=lambda x: (-x["reviews"], -x["rating"]))

    st.markdown(
        f"<p style='color: #6b7280; font-size: 0.88rem; margin-top: 14px; margin-bottom: 12px;'>"
        f"Showing <b>{len(unique_list)}</b> restaurants between {min_price} and {max_price} within {dir_max_drive} mins</p>",
        unsafe_allow_html=True,
    )

    if not unique_list:
        st.info("No restaurants matched these specific filters. Try expanding your price range or drive distance.")

    for r in unique_list:
        render_directory_card(r)
