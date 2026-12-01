"""Screen 4: Browse All Restaurants Directory with Live Filtering."""

from components.cards import render_directory_card
from components.nav import render_header_nav
from config import ALL_CUISINES, API_KEY
from services.places import fetch_places_cached
from services.routing import (
    consolidate_chains,
    estimate_drive_mins,
    get_active_origin,
)
import streamlit as st


def render_directory_screen():
  render_header_nav()
  st.markdown(
      "<div style='text-align: center; margin-bottom: 10px;'><h2>📍 Local"
      " Restaurants</h2></div>",
      unsafe_allow_html=True,
  )

  lat, lng = get_active_origin()
  all_raw = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3))

  for p in all_raw:
    p["drive_time"] = estimate_drive_mins(lat, lng, p["lat"], p["lng"])

  col_s1, col_s2 = st.columns([1.5, 1])
  with col_s1:
    search_kw = st.text_input(
        "🔍 Search Name/Dish",
        placeholder="e.g. tacos, pizza...",
        label_visibility="collapsed",
    )
  with col_s2:
    sort_by = st.selectbox(
        "Sort",
        ["🚗 Closest", "⭐ Rating", "🔥 Reviews"],
        label_visibility="collapsed",
    )

  c_f1, c_f2 = st.columns(2)
  with c_f1:
    chosen_cuisine = st.selectbox(
        "Cuisine", ["All Cuisines"] + ALL_CUISINES, label_visibility="collapsed"
    )
  with c_f2:
    chosen_price = st.selectbox(
        "Price",
        ["All Prices", "$", "$$", "$$$", "$$$$"],
        label_visibility="collapsed",
    )

  filtered = all_raw
  if search_kw:
    kw = search_kw.lower()
    filtered = [
        p
        for p in filtered
        if kw in p["name"].lower()
        or kw in p["cuisine"].lower()
        or kw in p["meal_type"].lower()
    ]
  if chosen_cuisine != "All Cuisines":
    filtered = [
        p for p in filtered if chosen_cuisine.lower() in p["cuisine"].lower()
    ]
  if chosen_price != "All Prices":
    filtered = [p for p in filtered if p.get("price") == chosen_price]

  unique_list = consolidate_chains(filtered)

  if sort_by == "🚗 Closest":
    unique_list.sort(key=lambda x: x["drive_time"])
  elif sort_by == "⭐ Rating":
    unique_list.sort(key=lambda x: (-x["rating"], x["drive_time"]))
  else:
    unique_list.sort(key=lambda x: (-x["reviews"], -x["rating"]))

  st.markdown(
      f"<p style='color: #6b7280; font-size: 0.88rem; margin-top: 4px;"
      f" margin-bottom: 12px;'>Showing <b>{len(unique_list)}</b> restaurants"
      " near your location</p>",
      unsafe_allow_html=True,
  )

  for r in unique_list:
    render_directory_card(r)
