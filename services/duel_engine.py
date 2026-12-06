"""
Fast Restaurant filtering, constraint matching, and bracket generation.
Calculates lightning-fast mathematical drive estimates for the initial pool,
only pinging the Google Matrix API for the selected top bracket.
"""

import streamlit as st
import random
from config import API_KEY
from services.places import fetch_places_cached
from services.routing import (
    compute_routes,
    estimate_drive_mins,
    consolidate_chains,
    get_active_origin
)


def get_filtered_pool_for_duel():
    lat, lng = get_active_origin()
    pool = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3))

    # Instant mathematical drive times (sub-millisecond)
    for p in pool:
        p["drive_time"] = estimate_drive_mins(lat, lng, p["lat"], p["lng"])

    # 1. Drive Time Filter
    filtered = [
        p for p in pool
        if p["drive_time"] <= st.session_state.max_drive
        and p["place_id"] not in st.session_state.rejected_ids
    ]

    # 2. Open Now
    if st.session_state.open_now_only:
        filtered = [p for p in filtered if p.get("open_now", True)]

    # 3. Dining Format
    if st.session_state.only_dine_in and not st.session_state.only_fast_food:
        filtered = [p for p in filtered if p.get("dine_in", True)]
    elif st.session_state.only_fast_food and not st.session_state.only_dine_in:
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

    # 4. Budget Filter
    if st.session_state.budget:
        filtered = [p for p in filtered if p.get("price") in st.session_state.budget]

    # 5. Dish / Meal Filter
    if st.session_state.selected_meals:
        filtered = [
            p for p in filtered
            if any(
                m in p.get("meal_types", [p.get("meal_type")])
                for m in st.session_state.selected_meals
            )
        ]

    # 6. Tri-State Cuisine Moods
    green_cuisines = [
        c.strip().lower() 
        for c, state in st.session_state.cuisine_states.items() 
        if state == 1
    ]
    red_cuisines = [
        c.strip().lower() 
        for c, state in st.session_state.cuisine_states.items() 
        if state == -1
    ]

    if green_cuisines:
        filtered = [
            p for p in filtered
            if p.get("cuisine", "").strip().lower() in green_cuisines
        ]

    if red_cuisines:
        filtered = [
            p for p in filtered
            if p.get("cuisine", "").strip().lower() not in red_cuisines
        ]

    unique_brands = consolidate_chains(filtered)
    unique_brands.sort(key=lambda x: (-x["rating"], x["drive_time"], -x["reviews"]))
    return unique_brands


def start_duel_from_pool():
    unique_brands = get_filtered_pool_for_duel()

    if len(unique_brands) < 2:
        return False

    st.session_state.pool = unique_brands
    t_pool = unique_brands[:6]
    random.shuffle(t_pool)

    # Only call live traffic routing on the final 6 tournament contestants
    lat, lng = get_active_origin()
    dests = [{"lat": p["lat"], "lng": p["lng"]} for p in t_pool]
    live_times = compute_routes(API_KEY, (lat, lng), dests)
    for i, p in enumerate(t_pool):
        if i in live_times:
            p["drive_time"] = live_times[i]

    st.session_state.duel_champion = t_pool[0]
    st.session_state.duel_challenger = t_pool[1]
    st.session_state.duel_queue = t_pool[2:]
    st.session_state.round_num = 1
    st.session_state.total_rounds = len(st.session_state.duel_queue) + 1
    st.session_state.screen = "duel"
    return True
