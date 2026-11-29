import os
import random
import re
import googlemaps
import numpy as np
import pandas as pd
import requests
import streamlit as st
from streamlit_js_eval import get_geolocation

st.set_page_config(
    page_title="What's For Dinner?", page_icon="🍽️", layout="centered"
)

# 1. API Key Setup
API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get(
    "GOOGLE_MAPS_API_KEY"
)
if not API_KEY:
    st.error("Please add GOOGLE_MAPS_API_KEY in your Streamlit Secrets.")
    st.stop()

# 2. Known Brand & Chain Keyword Rules
BRAND_CUISINE_MAP = {
    r"\b(better blend|currito|clean eatz|corelife|bibibop|tropical smoothie|smoothie king|pulp juice|vitality bowls)\b": "Health Foods & Bowls",
    r"\b(taste of jerusalem|anatolian grill|al-madina|cedar land|taziki'?s|pita pit|naf naf|halal guys)\b": "Mediterranean",
    r"\b(taco bell|chipotle|qdoba|del taco|moe's|agave & rye|victor'?s taco)\b": "Mexican",
    r"\b(mcdonald'?s|burger king|wendy'?s|culver'?s|five guys|sonic|white castle|rally'?s|checkers|dairy queen)\b": "American (Burgers)",
    r"\b(chick-fil-a|kfc|popeyes|raising cane'?s|church'?s|wingstop|buffalo wild wings|roosters)\b": "American (Chicken & Wings)",
    r"\b(arby'?s|subway|jersey mike'?s|jimmy john'?s|firehouse subs|penn station|charleys|panera|mcalister'?s)\b": "Sandwiches & Deli",
    r"\b(domino'?s|pizza hut|papa john'?s|little caesars|marion'?s|cassano'?s|marco'?s|donatos|mod pizza|olive garden)\b": "Pizza & Italian",
    r"\b(panda express|pei wei)\b": "Asian",
}

ALL_CUISINES = [
    "Mediterranean",
    "Asian",
    "Mexican",
    "Health Foods & Bowls",
    "Pizza & Italian",
    "Sandwiches & Deli",
    "Barbecue",
    "American (Burgers)",
    "American (Chicken & Wings)",
    "American / Pub",
]


def extract_cuisine(name, primary_type, types):
    name_lower = name.lower()

    # Brand mapping
    for pattern, cuisine in BRAND_CUISINE_MAP.items():
        if re.search(pattern, name_lower):
            return cuisine

    # Strict name keywords
    if any(
        w in name_lower
        for w in [
            "gyro",
            "gyros",
            "shawarma",
            "mediterranean",
            "pita",
            "falafel",
            "kebab",
            "kabob",
            "hummus",
            "greek",
            "turkish",
            "jerusalem",
            "anatolian",
        ]
    ):
        return "Mediterranean"
    if any(
        w in name_lower
        for w in [
            "better blend",
            "currito",
            "clean eatz",
            "corelife",
            "bibibop",
            "smoothie",
            "juice",
            "salad bowl",
        ]
    ):
        return "Health Foods & Bowls"
    if any(
        w in name_lower
        for w in ["asian", "wok", "dim sum", "dumpling", "noodle"]
    ):
        return "Asian"
    if any(w in name_lower for w in ["chinese", "szechuan", "mandarin"]):
        return "Asian"
    if any(
        w in name_lower
        for w in ["japanese", "sushi", "ramen", "teriyaki", "hibachi"]
    ):
        return "Asian"
    if any(w in name_lower for w in ["thai", "pad thai"]):
        return "Asian"
    if any(w in name_lower for w in ["vietnamese", "pho "]):
        return "Asian"
    if any(w in name_lower for w in ["indian", "curry", "tikka"]):
        return "Asian"
    if any(
        w in name_lower
        for w in [
            "taco",
            "cantina",
            "mexican",
            "burrito",
            "agave & rye",
            "chipotle",
            "qdoba",
        ]
    ):
        return "Mexican"
    if any(
        w in name_lower
        for w in ["pizza", "pizzeria", "trattoria", "pasta", "italian"]
    ):
        return "Pizza & Italian"
    if any(
        w in name_lower
        for w in [
            "subway",
            "jersey mike",
            "jimmy john",
            "arby",
            "panera",
            "deli",
            "sandwich",
        ]
    ):
        return "Sandwiches & Deli"
    if any(w in name_lower for w in ["bbq", "barbeque", "smokehouse"]):
        return "Barbecue"
    if any(w in name_lower for w in ["burger", "culver", "five guys", "wendy"]):
        return "American (Burgers)"
    if any(w in name_lower for w in ["wing", "wings", "roosters", "cane"]):
        return "American (Chicken & Wings)"

    # Fallback clean tags
    ignored = {
        "restaurant",
        "food",
        "point_of_interest",
        "establishment",
        "meal_takeaway",
        "meal_delivery",
        "fast_food_restaurant",
        "fast_food",
    }
    for t in [primary_type] + (types or []):
        if t and t not in ignored:
            cleaned = t.replace("_restaurant", "").replace("_", " ").title()
            if "Greek" in cleaned or "Middle Eastern" in cleaned:
                return "Mediterranean"
            if "Fast Food" not in cleaned:
                return cleaned

    return "American / Pub"


def parse_price(price_level_str):
    mapping = {
        "PRICE_LEVEL_INEXPENSIVE": "$",
        "PRICE_LEVEL_MODERATE": "$$",
        "PRICE_LEVEL_EXPENSIVE": "$$$",
        "PRICE_LEVEL_VERY_EXPENSIVE": "$$$$",
    }
    return mapping.get(price_level_str, "$$")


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


def fetch_comprehensive_places(api_key, lat, lng):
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

    queries = [
        "best restaurants",
        "mediterranean greek gyro",
        "asian restaurant sushi",
        "health food smoothies bowls",
        "casual dining bar grill",
        "mexican tacos",
    ]

    seen = set()
    restaurants = []

    for q in queries:
        payload = {
            "textQuery": f"{q} near Centerville, OH",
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
            continue

        for p in resp.json().get("places", []):
            pid = p.get("id")
            if not pid or pid in seen:
                continue
            if p.get("businessStatus") in [
                "CLOSED_PERMANENTLY",
                "CLOSED_TEMPORARILY",
            ]:
                continue
            seen.add(pid)

            loc = p.get("location", {})
            name = p.get("displayName", {}).get("text", "Unknown")
            ptype = p.get("primaryType", "")
            types = p.get("types", [])

            restaurants.append(
                {
                    "name": name,
                    "lat": loc.get("latitude"),
                    "lng": loc.get("longitude"),
                    "rating": p.get("rating", 0.0),
                    "reviews": p.get("userRatingCount", 0),
                    "price": parse_price(p.get("priceLevel")),
                    "cuisine": extract_cuisine(name, ptype, types),
                    "desc": p.get("editorialSummary", {}).get(
                        "text", "Popular local spot."
                    ),
                    "dine_in": p.get("dineIn", True),
                    "address": p.get("formattedAddress", ""),
                }
            )

    return restaurants


# --- UI LAYOUT ---

st.title("🍽️ What's For Dinner?")
st.caption(
    "Decision paralysis cured. Tell us your vibe, and we'll pick 3 great options."
)

with st.expander("📍 Location & Drive Limit", expanded=True):
    col_loc, col_drive = st.columns([2, 1])
    with col_loc:
        use_gps = st.toggle("Use Live GPS Location", value=False)
        if use_gps:
            loc = get_geolocation()
            if loc:
                user_lat = loc["coords"]["latitude"]
                user_lng = loc["coords"]["longitude"]
                st.success("GPS locked!")
            else:
                st.info("Allow location access or enter address below:")
                address = st.text_input("Address", "Centerville, OH")
                user_lat, user_lng = None, None
        else:
            address = st.text_input("Address", "Centerville, OH")
            user_lat, user_lng = None, None

    with col_drive:
        max_drive = st.slider("Max Drive (Mins)", 5, 35, 15, step=5)

# --- PSYCHOLOGICAL CHOICE FILTERS ---
st.subheader("🧠 What's the Mood?")

tab1, tab2 = st.tabs(["I know what I want", "VETO MODE: Anything except..."])

with tab1:
    selected_cuisines = st.multiselect(
        "Cuisine Cravings (leave empty for any):",
        options=ALL_CUISINES,
        default=[],
    )
    veto_mode = False

with tab2:
    veto_cuisines = st.multiselect(
        "I DO NOT want to eat (veto):", options=ALL_CUISINES, default=[]
    )
    if veto_cuisines:
        veto_mode = True

col_vibe, col_price = st.columns(2)
with col_vibe:
    service_pref = st.selectbox(
        "Experience:", ["Any Vibe", "Sit-down / Dine-in", "Quick / Fast Casual"]
    )
with col_price:
    price_pref = st.multiselect(
        "Budget:", ["$", "$$", "$$$"], default=["$", "$$"]
    )

st.write("")

# --- SUBMIT BUTTON ---
if st.button("🚀 Find My Dinner", type="primary", use_container_width=True):
    with st.spinner("Finding best spots and computing live drive times..."):
        # Resolve address if needed
        if user_lat is None:
            gmaps = googlemaps.Client(key=API_KEY)
            geo = gmaps.geocode(address)
            if geo:
                user_lat = geo[0]["geometry"]["location"]["lat"]
                user_lng = geo[0]["geometry"]["location"]["lng"]
            else:
                st.error("Could not find coordinates for your address.")
                st.stop()

        pool = fetch_comprehensive_places(API_KEY, user_lat, user_lng)
        if not pool:
            st.warning("No restaurants found.")
            st.stop()

        # Compute drive durations
        dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
        times = compute_routes(API_KEY, (user_lat, user_lng), dests)

        for i, p in enumerate(pool):
            p["drive_time"] = times.get(i, 999)

        # 1. Drive Time Filter
        filtered = [p for p in pool if p["drive_time"] <= max_drive]

        # 2. Cuisine Filter / Veto Filter
        if veto_mode and veto_cuisines:
            filtered = [
                p for p in filtered if p["cuisine"] not in veto_cuisines
            ]
        elif selected_cuisines:
            filtered = [p for p in filtered if p["cuisine"] in selected_cuisines]

        # 3. Price Filter
        if price_pref:
            filtered = [p for p in filtered if p["price"] in price_pref]

        # 4. Service Type Filter
        if service_pref == "Sit-down / Dine-in":
            filtered = [p for p in filtered if p["dine_in"]]
        elif service_pref == "Quick / Fast Casual":
            filtered = [
                p
                for p in filtered
                if not p["dine_in"]
                or p["price"] == "$"
                or "Fast" in p["name"]
            ]

        if not filtered:
            st.warning(
                f"No restaurants matched all filters within a {max_drive} min drive. Try loosening the budget or increasing drive time!"
            )
            st.stop()

        # Psychological Archetype Selection
        # 1. Best Rated
        best_rated = max(filtered, key=lambda x: (x["rating"], x["reviews"]))
        # 2. Closest / Quickest Drive
        quickest = min(filtered, key=lambda x: (x["drive_time"], -x["rating"]))
        # 3. Wildcard / Different Cuisine option
        remaining = [
            p
            for p in filtered
            if p["name"] not in [best_rated["name"], quickest["name"]]
        ]
        wildcard = (
            max(remaining, key=lambda x: x["rating"])
            if remaining
            else best_rated
        )

        st.success(f"Found {len(filtered)} candidates! Here are your top 3:")

        archetypes = [
            ("⭐ The Gold Standard (Top Rated)", best_rated),
            ("⚡ The Quick Fix (Fastest Drive)", quickest),
            ("💎 The Hidden Gem (Wildcard)", wildcard),
        ]

        # Remove duplicate entries if lists are small
        seen_names = set()
        deduped = []
        for label, item in archetypes:
            if item["name"] not in seen_names:
                deduped.append((label, item))
                seen_names.add(item["name"])

        for label, pick in deduped:
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.markdown(f"### {pick['name']}")
                    st.caption(
                        f"**{pick['cuisine']}** • {pick['price']} • {label}"
                    )
                    st.write(pick["desc"])
                with c2:
                    st.metric("Drive", f"{pick['drive_time']}m")
                    st.markdown(f"⭐ **{pick['rating']}** ({pick['reviews']})")

                nav_url = f"https://www.google.com/maps/dir/?api=1&destination={pick['lat']},{pick['lng']}"
                st.link_button(
                    f"🗺️ Open in Google Maps ({pick['drive_time']} mins)",
                    nav_url,
                    use_container_width=True,
                )

        # Gamified Decision Break
        st.divider()
        if st.button("🎲 Still Arguing? Roll The Dice!"):
            final_choice = random.choice([p[1] for p in deduped])
            st.balloons()
            st.info(
                f"🎉 The decision is made! You are going to **{final_choice['name']}** ({final_choice['cuisine']}, {final_choice['drive_time']}m drive). No backsies!"
            )
