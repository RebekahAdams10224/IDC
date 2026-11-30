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

# 1. API Key
API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get(
    "GOOGLE_MAPS_API_KEY"
)
if not API_KEY:
    st.error("Please add GOOGLE_MAPS_API_KEY in your Streamlit Secrets.")
    st.stop()

# 2. State Initialization
if "step" not in st.session_state:
    st.session_state.step = 1
if "user_coords" not in st.session_state:
    st.session_state.user_coords = None
if "max_drive" not in st.session_state:
    st.session_state.max_drive = 15
if "vibe" not in st.session_state:
    st.session_state.vibe = "Any Experience"
if "budget" not in st.session_state:
    st.session_state.budget = ["$", "$$"]
if "selected_cuisines" not in st.session_state:
    st.session_state.selected_cuisines = []
if "selected_meals" not in st.session_state:
    st.session_state.selected_meals = []
if "veto_cuisines" not in st.session_state:
    st.session_state.veto_cuisines = []
if "results" not in st.session_state:
    st.session_state.results = []
if "dice_winner" not in st.session_state:
    st.session_state.dice_winner = None

ALL_CUISINES = [
    "American",
    "Asian",
    "Barbecue",
    "Breakfast",
    "Brewery",
    "Cafe",
    "Chinese",
    "Health Foods & Bowls",
    "Indian",
    "Italian",
    "Japanese",
    "Mediterranean",
    "Mexican",
    "Pizza",
    "Sandwiches & Deli",
    "Seafood",
    "Steak",
    "Thai",
    "Vietnamese",
]

ALL_MEAL_TYPES = [
    "Burgers",
    "Fried Chicken & Wings",
    "Pizza & Calzones",
    "Pasta & Italian Dishes",
    "Sushi & Poke",
    "Ramen & Noodles",
    "Tacos & Burritos",
    "Gyros & Shawarma",
    "Sandwiches & Subs",
    "Bowls & Salads",
    "BBQ & Ribs",
    "Steak & Chops",
    "Seafood & Fish",
    "Pancakes & Breakfast",
]

BRAND_CUISINE_MAP = {
    r"\b(better blend|currito|clean eatz|corelife|bibibop|tropical smoothie|smoothie king|pulp juice|playa bowls|frutta bowls)\b": "Health Foods & Bowls",
    r"\b(taste of jerusalem|anatolian grill|al-madina|cedar land|cedarland|taziki'?s|pita pit|naf naf|halal guys|gyro palace|yaffa grill)\b": "Mediterranean",
    r"\b(taco bell|chipotle|qdoba|del taco|moe's|agave & rye|victor'?s taco|el toro|chiapas|el rancho grande|sueño|taqueria)\b": "Mexican",
    r"\b(mcdonald'?s|burger king|wendy'?s|culver'?s|five guys|sonic|white castle|smashburger|rally'?s)\b": "American",
    r"\b(chick-fil-a|kfc|popeyes|raising cane'?s|church'?s|wingstop|roosters|buffalo wild wings)\b": "American",
    r"\b(arby'?s|subway|jersey mike'?s|jimmy john'?s|firehouse subs|penn station|mcalister'?s|dibella'?s)\b": "Sandwiches & Deli",
    r"\b(domino'?s|pizza hut|papa john'?s|little caesars|marion'?s|cassano'?s|marco'?s|donatos|old scratch|gionino'?s|jet'?s pizza)\b": "Pizza",
    r"\b(first watch|legacy pancake|original pancake|waffle house|brunch pub)\b": "Breakfast",
    r"\b(city barbecue|city bbq)\b": "Barbecue",
}


def extract_meal_type(name, desc, types):
    """Categorizes the specific food/dish craving."""
    text = f"{name} {desc} {' '.join(types or [])}".lower()

    if any(
        w in text
        for w in [
            "sushi",
            "sashimi",
            "poke bowl",
            "nigiri",
            "raw fish",
            "revolving sushi",
        ]
    ):
        return "Sushi & Poke"
    if any(
        w in text
        for w in ["ramen", "noodle", "pho ", "pad thai", "lo mein", "udon"]
    ):
        return "Ramen & Noodles"
    if any(
        w in text
        for w in [
            "pizza",
            "calzone",
            "pizzeria",
            "thin-crust",
            "piazza",
            "marion",
        ]
    ):
        return "Pizza & Calzones"
    if any(
        w in text
        for w in [
            "pasta",
            "spaghetti",
            "lasagna",
            "fettuccine",
            "ravioli",
            "piada",
        ]
    ):
        return "Pasta & Italian Dishes"
    if any(
        w in text
        for w in [
            "burger",
            "burgers",
            "steakburger",
            "cheeseburger",
            "smashburger",
        ]
    ):
        return "Burgers"
    if any(
        w in text
        for w in [
            "wing",
            "wings",
            "fried chicken",
            "tenders",
            "chicken fingers",
            "chick-fil-a",
            "cane",
        ]
    ):
        return "Fried Chicken & Wings"
    if any(
        w in text
        for w in [
            "taco",
            "tacos",
            "burrito",
            "burritos",
            "enchilada",
            "quesadilla",
            "taqueria",
        ]
    ):
        return "Tacos & Burritos"
    if any(
        w in text
        for w in ["gyro", "gyros", "shawarma", "falafel", "kebab", "kabob"]
    ):
        return "Gyros & Shawarma"
    if any(
        w in text
        for w in [
            "sub",
            "subs",
            "sandwich",
            "sandwiches",
            "deli",
            "cheesesteak",
            "hoagie",
        ]
    ):
        return "Sandwiches & Subs"
    if any(
        w in text
        for w in [
            "bowl",
            "bowls",
            "smoothie",
            "salad",
            "acai",
            "grain bowl",
            "health foods",
        ]
    ):
        return "Bowls & Salads"
    if any(
        w in text
        for w in ["bbq", "barbeque", "ribs", "brisket", "pulled pork", "smoke"]
    ):
        return "BBQ & Ribs"
    if any(w in text for w in ["steak", "steaks", "prime rib", "chophouse"]):
        return "Steak & Chops"
    if any(
        w in text
        for w in [
            "seafood",
            "fish & chips",
            "shrimp",
            "crab",
            "lobster",
            "cajun",
        ]
    ):
        return "Seafood & Fish"
    if any(
        w in text
        for w in [
            "pancake",
            "pancakes",
            "waffle",
            "waffles",
            "omelet",
            "french toast",
            "brunch",
        ]
    ):
        return "Pancakes & Breakfast"

    return "General Dining"


def extract_cuisine(name, primary_type, types):
    name_lower = name.lower()

    for pattern, cuisine in BRAND_CUISINE_MAP.items():
        if re.search(pattern, name_lower):
            return cuisine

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
            "blend",
            "smoothie",
            "juice",
            "salad bowl",
            "clean eatz",
            "currito",
            "playa bowls",
        ]
    ):
        return "Health Foods & Bowls"
    if any(w in name_lower for w in ["thai", "pad thai", "bangkok"]):
        return "Thai"
    if any(w in name_lower for w in ["vietnamese", "pho ", "wat da pho"]):
        return "Vietnamese"
    if any(
        w in name_lower
        for w in ["japanese", "sushi", "ramen", "hibachi", "teriyaki"]
    ):
        return "Japanese"
    if any(
        w in name_lower
        for w in ["chinese", "szechuan", "mandarin", "wok", "dim sum"]
    ):
        return "Chinese"
    if any(
        w in name_lower
        for w in ["indian", "curry", "tandoori", "tikka", "masala"]
    ):
        return "Indian"
    if any(w in name_lower for w in ["asian", "kpot", "noodle", "mongolian"]):
        return "Asian"

    if any(
        w in name_lower
        for w in [
            "taco",
            "cantina",
            "mexican",
            "burrito",
            "taqueria",
            "agave & rye",
        ]
    ):
        return "Mexican"
    if any(
        w in name_lower
        for w in [
            "pizza",
            "pizzeria",
            "marion's",
            "cassano's",
            "donatos",
            "pies & pints",
        ]
    ):
        return "Pizza"
    if any(
        w in name_lower
        for w in ["italian", "trattoria", "pasta", "piada", "fazoli"]
    ):
        return "Italian"
    if any(
        w in name_lower
        for w in [
            "subway",
            "jersey mike",
            "jimmy john",
            "arby",
            "deli",
            "sandwich",
            "panera",
            "subs",
        ]
    ):
        return "Sandwiches & Deli"
    if any(
        w in name_lower
        for w in ["bbq", "barbeque", "smokehouse", "city barbecue"]
    ):
        return "Barbecue"
    if any(w in name_lower for w in ["pancake", "waffle", "brunch", "breakfast"]):
        return "Breakfast"
    if any(w in name_lower for w in ["brewery", "brewing", "brewpub", "ale"]):
        return "Brewery"
    if any(w in name_lower for w in ["steakhouse", "chophouse", "steak"]):
        return "Steak"
    if any(w in name_lower for w in ["seafood", "cajun", "fish"]):
        return "Seafood"

    ignored = {
        "restaurant",
        "food",
        "point_of_interest",
        "establishment",
        "fast_food_restaurant",
        "fast_food",
    }
    for t in [primary_type] + (types or []):
        if t and t not in ignored:
            cleaned = t.replace("_restaurant", "").replace("_", " ").title()
            if "Greek" in cleaned or "Middle Eastern" in cleaned:
                return "Mediterranean"
            if "Fast Food" not in cleaned and cleaned in ALL_CUISINES:
                return cleaned

    return "American"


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
    queries = [
        "restaurants",
        "mediterranean greek gyro",
        "asian restaurant sushi thai ramen",
        "health food smoothies bowls",
        "pizza italian pasta",
        "mexican tacos burritos",
        "bbq burgers wings",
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
            if (
                not pid
                or pid in seen
                or p.get("businessStatus")
                in ["CLOSED_PERMANENTLY", "CLOSED_TEMPORARILY"]
            ):
                continue
            seen.add(pid)
            loc = p.get("location", {})
            name = p.get("displayName", {}).get("text", "Unknown")
            ptype = p.get("primaryType", "")
            types = p.get("types", [])
            desc = p.get("editorialSummary", {}).get(
                "text", "Popular local spot."
            )

            restaurants.append(
                {
                    "name": name,
                    "lat": loc.get("latitude"),
                    "lng": loc.get("longitude"),
                    "rating": p.get("rating", 0.0),
                    "reviews": p.get("userRatingCount", 0),
                    "price": parse_price(p.get("priceLevel")),
                    "cuisine": extract_cuisine(name, ptype, types),
                    "meal_type": extract_meal_type(name, desc, types),
                    "desc": desc,
                    "dine_in": p.get("dineIn", True),
                    "address": p.get("formattedAddress", ""),
                }
            )
    return restaurants


# --- HEADER & PROGRESS ---
st.title("🍽️ What's For Dinner?")
progress_values = {1: 0.25, 2: 0.50, 3: 0.75, 4: 1.0}
st.progress(progress_values[st.session_state.step])

# ==========================================
# STEP 1: Location & Drive Tolerance
# ==========================================
if st.session_state.step == 1:
    st.subheader("Step 1: Where & How Far?")
    st.caption("Set your starting location and maximum drive time.")

    loc_mode = st.radio(
        "Choose location method:",
        ["📍 Current Device Location", "✏️ Enter Address"],
        horizontal=True,
    )

    if loc_mode == "📍 Current Device Location":
        coords = get_geolocation()
        if coords:
            st.session_state.user_coords = (
                coords["coords"]["latitude"],
                coords["coords"]["longitude"],
            )
            st.success("GPS locked!")
        else:
            st.info("Allow browser location access or switch to 'Enter Address'.")
    else:
        addr = st.text_input("Your Location", "Centerville, OH")
        if addr:
            gmaps = googlemaps.Client(key=API_KEY)
            g = gmaps.geocode(addr)
            if g:
                st.session_state.user_coords = (
                    g[0]["geometry"]["location"]["lat"],
                    g[0]["geometry"]["location"]["lng"],
                )

    st.session_state.max_drive = st.slider(
        "🚗 Max Drive Time (Minutes)", 5, 40, st.session_state.max_drive, step=5
    )

    if st.button("Next ➡️", type="primary", use_container_width=True):
        if st.session_state.user_coords:
            st.session_state.step = 2
            st.rerun()
        else:
            st.error("Please confirm your location coordinates first.")

# ==========================================
# STEP 2: Vibe & Budget Check
# ==========================================
elif st.session_state.step == 2:
    st.subheader("Step 2: The Vibe Check")
    st.caption("Casual takeout or a real sit-down meal?")

    st.session_state.vibe = st.radio(
        "Experience Type:",
        ["Any Experience", "Sit-down / Dine-in", "Quick / Fast Casual"],
        index=[
            "Any Experience",
            "Sit-down / Dine-in",
            "Quick / Fast Casual",
        ].index(st.session_state.vibe),
    )

    st.session_state.budget = st.multiselect(
        "Price Budget:",
        options=["$", "$$", "$$$", "$$$$"],
        default=st.session_state.budget,
    )

    c1, c2 = st.columns(2)
    with c1:
        if st.button("⬅️ Back"):
            st.session_state.step = 1
            st.rerun()
    with c2:
        if st.button("Next ➡️", type="primary"):
            st.session_state.step = 3
            st.rerun()

# ==========================================
# STEP 3: Cravings, Meals & Vetoes
# ==========================================
elif st.session_state.step == 3:
    st.subheader("Step 3: What are you craving?")
    st.caption(
        "Filter by specific meal archetype, regional cuisine, or veto foods."
    )

    # 1. Direct Meal / Dish Craving
    st.session_state.selected_meals = st.multiselect(
        "Specific Meal Craving (optional):",
        ALL_MEAL_TYPES,
        default=st.session_state.selected_meals,
        placeholder="e.g. Burgers, Tacos, Sushi, Pasta...",
    )

    choice_style = st.radio(
        "Cuisine Mode:",
        ["Cuisine Preferences", "Veto Mode (Anything EXCEPT...)"],
        horizontal=True,
    )

    if choice_style == "Cuisine Preferences":
        st.session_state.selected_cuisines = st.multiselect(
            "Cuisines (Leave empty to allow any):",
            ALL_CUISINES,
            default=st.session_state.selected_cuisines,
        )
        st.session_state.veto_cuisines = []
    else:
        st.session_state.veto_cuisines = st.multiselect(
            "Cuisines to VETO:",
            ALL_CUISINES,
            default=st.session_state.veto_cuisines,
        )
        st.session_state.selected_cuisines = []

    c1, c2 = st.columns(2)
    with c1:
        if st.button("⬅️ Back"):
            st.session_state.step = 2
            st.rerun()
    with c2:
        if st.button(
            "🚀 Find My Food!", type="primary", use_container_width=True
        ):
            with st.spinner("Finding best spots and computing drive times..."):
                pool = fetch_places(API_KEY, *st.session_state.user_coords)
                if pool:
                    dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
                    times = compute_routes(
                        API_KEY, st.session_state.user_coords, dests
                    )
                    for i, p in enumerate(pool):
                        p["drive_time"] = times.get(i, 999)

                    # 1. Drive Time
                    filtered = [
                        p
                        for p in pool
                        if p["drive_time"] <= st.session_state.max_drive
                    ]

                    # 2. Meal Type Filter
                    if st.session_state.selected_meals:
                        filtered = [
                            p
                            for p in filtered
                            if p["meal_type"] in st.session_state.selected_meals
                        ]

                    # 3. Cuisine / Veto Filter
                    if st.session_state.selected_cuisines:
                        filtered = [
                            p
                            for p in filtered
                            if p["cuisine"]
                            in st.session_state.selected_cuisines
                        ]
                    if st.session_state.veto_cuisines:
                        filtered = [
                            p
                            for p in filtered
                            if p["cuisine"]
                            not in st.session_state.veto_cuisines
                        ]

                    # 4. Budget & Vibe
                    if st.session_state.budget:
                        filtered = [
                            p
                            for p in filtered
                            if p["price"] in st.session_state.budget
                        ]
                    if st.session_state.vibe == "Sit-down / Dine-in":
                        filtered = [p for p in filtered if p["dine_in"]]
                    elif st.session_state.vibe == "Quick / Fast Casual":
                        filtered = [
                            p
                            for p in filtered
                            if not p["dine_in"]
                            or p["price"] == "$"
                            or "Fast" in p["name"]
                        ]

                    st.session_state.results = filtered
                    st.session_state.dice_winner = None
                    st.session_state.step = 4
                    st.rerun()
                else:
                    st.error("No restaurants found in this area.")

# ==========================================
# STEP 4: Decision Hub (The Results)
# ==========================================
elif st.session_state.step == 4:
    st.subheader("🎯 Your Curated Choices")
    st.caption("Pick from your top recommendations—no second-guessing!")

    results = st.session_state.results

    if not results:
        st.warning(
            "No restaurants matched all your strict filters! Try loosening the meal type, drive time, or budget."
        )
        if st.button("🔄 Try Again"):
            st.session_state.step = 1
            st.rerun()
    else:
        # Archetype Selection
        best_rated = max(results, key=lambda x: (x["rating"], x["reviews"]))
        quickest = min(results, key=lambda x: (x["drive_time"], -x["rating"]))
        remaining = [
            p
            for p in results
            if p["name"] not in [best_rated["name"], quickest["name"]]
        ]
        wildcard = (
            max(remaining, key=lambda x: x["rating"])
            if remaining
            else best_rated
        )

        archetypes = [
            ("⭐ The Gold Standard (Top Rated)", best_rated),
            ("⚡ The Quick Fix (Fastest Drive)", quickest),
            ("💎 The Hidden Gem (Wildcard)", wildcard),
        ]

        seen = set()
        deduped = []
        for label, item in archetypes:
            if item["name"] not in seen:
                deduped.append((label, item))
                seen.add(item["name"])

        # Display Cards with Meal Type
        for label, pick in deduped:
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.markdown(f"### {pick['name']}")
                    st.caption(
                        f"**{pick['cuisine']}** • 🍽️ **{pick['meal_type']}** • {pick['price']} • {label}"
                    )
                    st.write(pick["desc"])
                with c2:
                    st.metric("Drive", f"{pick['drive_time']}m")
                    st.markdown(f"⭐ **{pick['rating']}** ({pick['reviews']})")

                nav_url = f"https://www.google.com/maps/dir/?api=1&destination={pick['lat']},{pick['lng']}"
                st.link_button(
                    f"🗺️ Drive to {pick['name']}",
                    nav_url,
                    use_container_width=True,
                )

        st.divider()

        # Reliable Roll the Dice
        col_dice, col_restart = st.columns(2)
        with col_dice:
            if st.button(
                "🎲 Still Arguing? Roll The Dice!", use_container_width=True
            ):
                st.session_state.dice_winner = random.choice(
                    [p[1] for p in deduped]
                )

        with col_restart:
            if st.button("🔄 Start Over", use_container_width=True):
                st.session_state.step = 1
                st.session_state.results = []
                st.session_state.dice_winner = None
                st.rerun()

        # Display Dice Winner
        if st.session_state.dice_winner:
            st.balloons()
            winner = st.session_state.dice_winner
            st.success(
                f"🎉 The dice has spoken! You are going to **{winner['name']}** ({winner['meal_type']}, {winner['drive_time']}m drive). No backsies!"
            )
            nav_url = f"https://www.google.com/maps/dir/?api=1&destination={winner['lat']},{winner['lng']}"
            st.link_button(
                f"🚗 Go to {winner['name']} Now",
                nav_url,
                use_container_width=True,
                type="primary",
            )
