"""Restaurant filtering, constraint matching, and bracket generation."""

import random
from config import API_KEY
from services.places import fetch_places_cached
from services.routing import (
    compute_routes,
    consolidate_chains,
    estimate_drive_mins,
    get_active_origin,
)
import streamlit as st


def get_filtered_pool_for_duel():
  lat, lng = get_active_origin()
  pool = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3))
  dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
  times = compute_routes(API_KEY, (lat, lng), dests)

  for i, p in enumerate(pool):
    if i in times:
      p["drive_time"] = times[i]
    else:
      p["drive_time"] = estimate_drive_mins(lat, lng, p["lat"], p["lng"])

  filtered = [
      p
      for p in pool
      if p["drive_time"] <= st.session_state.max_drive
      and p["place_id"] not in st.session_state.rejected_ids
  ]

  if st.session_state.open_now_only:
    filtered = [p for p in filtered if p.get("open_now", True)]

  if st.session_state.only_dine_in and not st.session_state.only_fast_food:
    filtered = [p for p in filtered if p.get("dine_in", True)]
  elif st.session_state.only_fast_food and not st.session_state.only_dine_in:
    filtered = [
        p
        for p in filtered
        if not p.get("dine_in", True)
        or p.get("price") == "$"
        or "fast" in p["name"].lower()
        or "express" in p["name"].lower()
    ]

  if st.session_state.budget:
    filtered = [p for p in filtered if p.get("price") in st.session_state.budget]

  if st.session_state.selected_meals:
    filtered = [
        p for p in filtered if p["meal_type"] in st.session_state.selected_meals
    ]

  green_cuisines = [
      c for c, state in st.session_state.cuisine_states.items() if state == 1
  ]
  red_cuisines = [
      c for c, state in st.session_state.cuisine_states.items() if state == -1
  ]

  if green_cuisines:
    filtered = [
        p
        for p in filtered
        if any(
            g.lower() in p["cuisine"].lower()
            or g.lower() in p["meal_type"].lower()
            for g in green_cuisines
        )
    ]

  if red_cuisines:
    filtered = [
        p
        for p in filtered
        if not any(
            r.lower() in p["cuisine"].lower()
            or r.lower() in p["meal_type"].lower()
            for r in red_cuisines
        )
    ]

  unique_brands = consolidate_chains(filtered)
  unique_brands.sort(
      key=lambda x: (-x["rating"], x["drive_time"], -x["reviews"])
  )
  return unique_brands


def start_duel_from_pool():
  unique_brands = get_filtered_pool_for_duel()
  if len(unique_brands) < 2:
    return False
  else:
    st.session_state.pool = unique_brands
    t_pool = unique_brands[:6]
    random.shuffle(t_pool)
    st.session_state.duel_champion = t_pool[0]
    st.session_state.duel_challenger = t_pool[1]
    st.session_state.duel_queue = t_pool[2:]
    st.session_state.round_num = 1
    st.session_state.total_rounds = len(st.session_state.duel_queue) + 1
    st.session_state.screen = "duel"
    return True
