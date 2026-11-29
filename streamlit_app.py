import os
import random
import googlemaps
import numpy as np
import pandas as pd
import requests
import streamlit as st
from streamlit_js_eval import get_geolocation

st.set_page_config(page_title="What's For Dinner?", page_icon="🍽️")

# Check Streamlit secrets first, fallback to os.environ
API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get(
    "GOOGLE_MAPS_API_KEY"
)
if not API_KEY:
    st.error("Please configure GOOGLE_MAPS_API_KEY in your Streamlit Secrets.")
    st.stop()

st.title("🍽️ What's For Dinner?")
st.caption("Curing food indecision in under 60 seconds.")

# --- 1. User Inputs ---
col1, col2 = st.columns([2, 1])

with col1:
    use_gps = st.checkbox("📍 Use Current Phone Location", value=True)
    if use_gps:
        loc = get_geolocation()
        if loc:
            user_lat = loc["coords"]["latitude"]
            user_lng = loc["coords"]["longitude"]
            st.success("Location locked!")
        else:
            st.info("Waiting for GPS permission... (or type address below)")
            address = st.text_input("Home Address", "Centerville, OH")
            user_lat, user_lng = None, None
    else:
        address = st.text_input("Address", "Centerville, OH")
        user_lat, user_lng = None, None

with col2:
    max_drive = st.slider("🚗 Max Drive (Mins)", 5, 45, 15, step=5)

vibe = st.radio(
    "Vibe:",
    ["Any", "Dine-in Only", "Quick / Fast Food Only"],
    horizontal=True,
)

# --- 2. Helper Functions ---


def compute_routes(api_key, origin_coords, destinations):
    url = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "originIndex,destinationIndex,status,duration",
    }
    payload = {
        "origins": [
            {
                "waypoint": {
                    "location": {
                        "latLng": {
                            "latitude": origin_coords[0],
                            "longitude": origin_coords[1],
                        }
                    }
                }
            }
        ],
        "destinations": [
            {
                "waypoint": {
                    "location": {
                        "latLng": {
                            "latitude": d["lat"],
                            "longitude": d["lng"],
                        }
                    }
                }
            }
            for d in destinations[:50]
        ],
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE",
    }
    resp = requests.post(url, headers=headers, json=payload)
    results = {}
    if resp.status_code == 200:
        for item in resp.json():
            if item.get("status", {}).get("code", 0) == 0:
                idx = item.get("destinationIndex", 0)
                sec = int(item.get("duration", "0s").replace("s", ""))
                results[idx] = round(sec / 60)
    return results


def fetch_places(api_key, lat, lng):
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.id,places.displayName,places.formattedAddress,places.rating,"
            "places.userRatingCount,places.primaryType,places.types,places.editorialSummary,"
            "places.location,places.priceLevel,places.dineIn,places.takeout,places.businessStatus"
        ),
    }
    payload = {
        "textQuery": "best restaurants near me",
        "locationBias": {
            "circle": {
                "center": {"latitude": lat, "longitude": lng},
                "radius": 25000.0,
            }
        },
        "maxResultCount": 20,
    }
    resp = requests.post(url, headers=headers, json=payload)
    if resp.status_code != 200:
        return []

    data = resp.json().get("places", [])
    restaurants = []
    for p in data:
        if p.get("businessStatus") in [
            "CLOSED_PERMANENTLY",
            "CLOSED_TEMPORARILY",
        ]:
            continue
        loc = p.get("location", {})
        price_map = {
            "PRICE_LEVEL_INEXPENSIVE": "$",
            "PRICE_LEVEL_MODERATE": "$$",
            "PRICE_LEVEL_EXPENSIVE": "$$$",
            "PRICE_LEVEL_VERY_EXPENSIVE": "$$$$",
        }
        restaurants.append(
            {
                "name": p.get("displayName", {}).get("text", "Unknown"),
                "lat": loc.get("latitude"),
                "lng": loc.get("longitude"),
                "rating": p.get("rating", 0.0),
                "reviews": p.get("userRatingCount", 0),
                "price": price_map.get(p.get("priceLevel"), "$$"),
                "desc": p.get("editorialSummary", {}).get(
                    "text", "Great neighborhood dining spot."
                ),
                "dine_in": p.get("dineIn", True),
                "address": p.get("formattedAddress", ""),
            }
        )
    return restaurants


# --- 3. Action Button ---
if st.button("🚀 Find Me Food", type="primary", use_container_width=True):
    with st.spinner("Calculating routes and picking the best options..."):
        # Resolve coordinates if not using GPS
        if user_lat is None:
            gmaps = googlemaps.Client(key=API_KEY)
            geo = gmaps.geocode(address)
            if geo:
                user_lat = geo[0]["geometry"]["location"]["lat"]
                user_lng = geo[0]["geometry"]["location"]["lng"]
            else:
                st.error("Could not find address.")
                st.stop()

        places = fetch_places(API_KEY, user_lat, user_lng)
        if not places:
            st.warning("No restaurants found.")
            st.stop()

        # Compute drive times
        dests = [{"lat": p["lat"], "lng": p["lng"]} for p in places]
        times = compute_routes(API_KEY, (user_lat, user_lng), dests)

        for i, p in enumerate(places):
            p["drive_time"] = times.get(i, 999)

        # Filter by drive time and vibe
        filtered = [p for p in places if p["drive_time"] <= max_drive]
        if vibe == "Dine-in Only":
            filtered = [p for p in filtered if p["dine_in"]]
        elif vibe == "Quick / Fast Food Only":
            filtered = [p for p in filtered if not p["dine_in"] or p["price"] == "$"]

        if not filtered:
            st.info(
                f"No restaurants found within {max_drive} minutes. Try increasing the drive slider!"
            )
            st.stop()

        # Sort by rating & proximity
        filtered.sort(key=lambda x: (-x["rating"], x["drive_time"]))

        st.subheader("🎯 Your 3 Curated Picks")
        st.write("Pick one—no second-guessing allowed!")

        picks = filtered[:3]
        labels = [
            "⭐ Top Rated Pick",
            "⚡ Quickest Drive",
            "🎲 Crowd Favorite",
        ]

        for i, pick in enumerate(picks):
            with st.container(border=True):
                col_a, col_b = st.columns([3, 1])
                with col_a:
                    st.markdown(
                        f"**{labels[i if i < len(labels) else 0]}: {pick['name']}**"
                    )
                    st.caption(
                        f"{pick['desc']} • {pick['price']} • {pick['address']}"
                    )
                with col_b:
                    st.metric(label="Drive Time", value=f"{pick['drive_time']}m")
                    st.markdown(f"⭐ **{pick['rating']}** ({pick['reviews']})")

                # One-tap directions in Google Maps
                nav_url = f"https://www.google.com/maps/dir/?api=1&destination={pick['lat']},{pick['lng']}"
                st.link_button(
                    f"🗺️ Drive to {pick['name']}",
                    nav_url,
                    use_container_width=True,
                )

        # Emergency Decision Helper: Wheel Spin
        st.divider()
        if st.button("🎲 I still can't choose! Pick for me."):
            chosen = random.choice(picks)
            st.balloons()
            st.success(
                f"Your decision is made! You are going to **{chosen['name']}** ({chosen['drive_time']} mins away). Go eat!"
            )
