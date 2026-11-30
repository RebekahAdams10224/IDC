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
    page_title="What's For Dinner?",
    page_icon="🍽️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# 1. API Key
API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get(
    "GOOGLE_MAPS_API_KEY"
)
if not API_KEY:
    st.error("Please add GOOGLE_MAPS_API_KEY in your Streamlit Secrets.")
    st.stop()

# 2. State Management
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
if "open_now_only" not in st.session_state:
    st.session_state.open_now_only = True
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
if "duel_active" not in st.session_state:
    st.session_state.duel_active = False
if "duel_queue" not in st.session_state:
    st.session_state.duel_queue = []
if "duel_current" not in st.session_state:
    st.session_state.duel_current = None
if "duel_challenger" not in st.session_state:
    st.session_state.duel_challenger = None

# Master Cuisines & Meals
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
            "yaffa",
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


# 3. Optimized API Call with Caching
@st.cache_data(ttl=43200, show_spinner=False)  # Cache for 12 hours
def fetch_places_cached(api_key, lat, lng):
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.id,places.displayName,places.formattedAddress,places.rating,"
            "places.userRatingCount,places.primaryType,places.types,places.editorialSummary,"
            "places.location,places.priceLevel,places.dineIn,places.takeout,places.businessStatus,"
            "places.nationalPhoneNumber,places.websiteUri,places.currentOpeningHours"
        ),
    }
    queries = [
        "restaurants",
        "mediterranean greek gyro",
        "asian restaurant sushi thai chinese",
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
                "text", "Popular neighborhood spot."
            )

            # Open now detection
            open_now = (
                p.get("currentOpeningHours", {}).get("openNow", True)
                if p.get("currentOpeningHours")
                else True
            )

            restaurants.append(
                {
                    "place_id": pid,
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
                    "phone": p.get("nationalPhoneNumber", ""),
                    "website": p.get("websiteUri", ""),
                    "open_now": open_now,
                }
            )
    return restaurants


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


# 4. Optional Master Spreadsheet Integration
user_ratings = {}
excel_file = "nearby_restaurants.xlsx"
if os.path.exists(excel_file):
    try:
        master_df = pd.read_excel(excel_file)
        if "Restaurant Name" in master_df and "My Rating" in master_df:
            for _, r in master_df.dropna(subset=["My Rating"]).iterrows():
                user_ratings[r["Restaurant Name"].lower()] = r["My Rating"]
    except Exception:
        pass


# --- UI HEADER & PROGRESS ---
st.title("🍽️ What's For Dinner?")
progress_map = {1: 0.25, 2: 0.50, 3: 0.75, 4: 1.0}
st.progress(progress_map[st.session_state.step])

# ==========================================
# STEP 1: Location, Drive Time & Panic Button
# ==========================================
if st.session_state.step == 1:
    st.subheader("Step 1: Where & How Far?")
    st.caption("Let's set your starting point and driving radius.")

    # PANIC BUTTON
    if st.button(
        "🚨 I Don't Care! Just Pick Somewhere Great (≤12 mins)",
        type="primary",
        use_container_width=True,
    ):
        with st.spinner("Locking in coordinates and finding dinner..."):
            coords = (39.6284, -84.1594)  # Default Centerville coords
            st.session_state.user_coords = coords
            st.session_state.max_drive = 12
            st.session_state.open_now_only = True
            pool = fetch_places_cached(API_KEY, *coords)
            dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
            times = compute_routes(API_KEY, coords, dests)
            for i, p in enumerate(pool):
                p["drive_time"] = times.get(i, 999)
            filtered = [
                p
                for p in pool
                if p["drive_time"] <= 12 and p.get("open_now", True)
            ]
            st.session_state.results = filtered
            st.session_state.dice_winner = (
                random.choice(filtered[:3]) if filtered else None
            )
            st.session_state.step = 4
            st.rerun()

    st.divider()

    loc_mode = st.radio(
        "Location method:",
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
            st.info("Allow browser location access or type address below.")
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
    st.session_state.open_now_only = st.checkbox(
        "🕒 Only show restaurants that are OPEN NOW",
        value=st.session_state.open_now_only,
    )

    if st.button("Next ➡️", type="secondary", use_container_width=True):
        if st.session_state.user_coords:
            st.session_state.step = 2
            st.rerun()
        else:
            st.error("Please confirm your location first.")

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
    st.subheader("Step 3: What sounds good?")
    st.caption("Target a specific dish or cuisine, or veto foods.")

    st.session_state.selected_meals = st.multiselect(
        "Specific Craving (optional):",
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
            "Cuisines (Leave empty to allow all):",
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
            with st.spinner("Calculating drive times and finding food..."):
                pool = fetch_places_cached(API_KEY, *st.session_state.user_coords)
                if pool:
                    dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
                    times = compute_routes(
                        API_KEY, st.session_state.user_coords, dests
                    )
                    for i, p in enumerate(pool):
                        p["drive_time"] = times.get(i, 999)
                        p["my_rating"] = user_ratings.get(
                            p["name"].lower(), None
                        )

                    # Filters
                    filtered = [
                        p
                        for p in pool
                        if p["drive_time"] <= st.session_state.max_drive
                    ]
                    if st.session_state.open_now_only:
                        filtered = [
                            p for p in filtered if p.get("open_now", True)
                        ]
                    if st.session_state.selected_meals:
                        filtered = [
                            p
                            for p in filtered
                            if p["meal_type"] in st.session_state.selected_meals
                        ]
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
                    st.session_state.duel_active = False
                    st.session_state.step = 4
                    st.rerun()
                else:
                    st.error("No restaurants found.")

# ==========================================
# STEP 4: Decision Hub & Head-to-Head Duel
# ==========================================
elif st.session_state.step == 4:
    results = st.session_state.results

    if not results:
        st.warning("No restaurants matched your filters! Try loosening them.")
        if st.button("🔄 Start Over"):
            st.session_state.step = 1
            st.rerun()
    else:
        # --- HEAD-TO-HEAD DUEL MODE ---
        if st.session_state.duel_active:
            st.subheader("⚔️ Head-to-Head Food Duel")
            st.caption(
                "Tap your favorite. Loser gets eliminated until one winner remains!"
            )

            current = st.session_state.duel_current
            challenger = st.session_state.duel_challenger

            col_a, col_b = st.columns(2)

            with col_a:
                with st.container(border=True):
                    st.markdown(f"### {current['name']}")
                    st.caption(
                        f"**{current['cuisine']}** • {current['meal_type']}"
                    )
                    st.metric("Drive", f"{current['drive_time']}m")
                    st.markdown(
                        f"⭐ **{current['rating']}** ({current['reviews']})"
                    )
                    if st.button(
                        f"👉 Choose {current['name']}",
                        use_container_width=True,
                        type="primary",
                    ):
                        if st.session_state.duel_queue:
                            st.session_state.duel_challenger = (
                                st.session_state.duel_queue.pop(0)
                            )
                            st.rerun()
                        else:
                            st.session_state.dice_winner = current
                            st.session_state.duel_active = False
                            st.rerun()

            with col_b:
                with st.container(border=True):
                    st.markdown(f"### {challenger['name']}")
                    st.caption(
                        f"**{challenger['cuisine']}** • {challenger['meal_type']}"
                    )
                    st.metric("Drive", f"{challenger['drive_time']}m")
                    st.markdown(
                        f"⭐ **{challenger['rating']}** ({challenger['reviews']})"
                    )
                    if st.button(
                        f"👉 Choose {challenger['name']}",
                        use_container_width=True,
                        type="primary",
                    ):
                        st.session_state.duel_current = challenger
                        if st.session_state.duel_queue:
                            st.session_state.duel_challenger = (
                                st.session_state.duel_queue.pop(0)
                            )
                            st.rerun()
                        else:
                            st.session_state.dice_winner = challenger
                            st.session_state.duel_active = False
                            st.rerun()

            if st.button("Cancel Duel"):
                st.session_state.duel_active = False
                st.rerun()

        # --- STANDARD 3-CARD DECISION VIEW ---
        else:
            st.subheader("🎯 Your Top 3 Curated Picks")
            st.caption("No second guessing!")

            best_rated = max(
                results, key=lambda x: (x["rating"], x["reviews"])
            )
            quickest = min(
                results, key=lambda x: (x["drive_time"], -x["rating"])
            )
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

            for label, pick in deduped:
                with st.container(border=True):
                    c1, c2 = st.columns([3, 1])
                    with c1:
                        fav_badge = (
                            f" | 🏆 My Rating: {pick['my_rating']}★"
                            if pick.get("my_rating")
                            else ""
                        )
                        st.markdown(f"### {pick['name']}{fav_badge}")
                        st.caption(
                            f"**{pick['cuisine']}** • 🍽️ **{pick['meal_type']}** • {pick['price']} • {label}"
                        )
                        st.write(pick["desc"])
                    with c2:
                        st.metric("Drive", f"{pick['drive_time']}m")
                        st.markdown(
                            f"⭐ **{pick['rating']}** ({pick['reviews']})"
                        )

                    # Action Buttons Row
                    col_nav, col_call, col_web = st.columns(3)
                    with col_nav:
                        nav_url = f"https://www.google.com/maps/dir/?api=1&destination={pick['lat']},{pick['lng']}"
                        st.link_button(
                            "🗺️ Navigate", nav_url, use_container_width=True
                        )
                    with col_call:
                        if pick.get("phone"):
                            st.link_button(
                                "📞 Call",
                                f"tel:{pick['phone']}",
                                use_container_width=True,
                            )
                        else:
                            st.button(
                                "📞 No Phone",
                                disabled=True,
                                use_container_width=True,
                            )
                    with col_web:
                        if pick.get("website"):
                            st.link_button(
                                "🌐 Menu",
                                pick["website"],
                                use_container_width=True,
                            )
                        else:
                            st.button(
                                "🌐 No Menu",
                                disabled=True,
                                use_container_width=True,
                            )

            st.divider()

            # Game Controls
            c_duel, c_dice, c_reset = st.columns(3)
            with c_duel:
                if (
                    st.button("⚔️ 2-Player Duel", use_container_width=True)
                    and len(results) >= 2
                ):
                    shuffled = results.copy()
                    random.shuffle(shuffled)
                    st.session_state.duel_current = shuffled[0]
                    st.session_state.duel_challenger = shuffled[1]
                    st.session_state.duel_queue = shuffled[2:6]
                    st.session_state.duel_active = True
                    st.rerun()

            with c_dice:
                if st.button("🎲 Roll The Dice", use_container_width=True):
                    st.session_state.dice_winner = random.choice(
                        [p[1] for p in deduped]
                    )

            with c_reset:
                if st.button("🔄 Start Over", use_container_width=True):
                    st.session_state.step = 1
                    st.session_state.results = []
                    st.session_state.dice_winner = None
                    st.session_state.duel_active = False
                    st.rerun()

            # Winner Announcement
            if st.session_state.dice_winner:
                st.balloons()
                w = st.session_state.dice_winner
                st.success(
                    f"🎉 **Decision Locked!** You are going to **{w['name']}** ({w['cuisine']}, {w['drive_time']}m drive). No backsies!"
                )
                nav_url = f"https://www.google.com/maps/dir/?api=1&destination={w['lat']},{w['lng']}"
                st.link_button(
                    f"🚗 Navigate to {w['name']} Now",
                    nav_url,
                    use_container_width=True,
                    type="primary",
                )
