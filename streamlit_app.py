import os
import random
import re
import googlemaps
import numpy as np
import pandas as pd
import requests
import streamlit as st
from streamlit_js_eval import get_geolocation

# 1. Page Config & Mobile Styling
st.set_page_config(
    page_title="Food Duel",
    page_icon="🍽️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 480px;
        margin: auto;
    }
    h1, h2, h3 {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        font-weight: 700;
        letter-spacing: -0.5px;
    }
    .stButton>button {
        border-radius: 14px;
        height: 3.2rem;
        font-size: 1.05rem;
        font-weight: 600;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06);
        transition: all 0.15s ease;
    }
    .stButton>button:active {
        transform: scale(0.97);
    }
    .food-card {
        background: #ffffff;
        border-radius: 18px;
        padding: 16px;
        border: 1px solid #edeef0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.04);
        margin-bottom: 12px;
    }
    .badge {
        display: inline-block;
        padding: 3px 9px;
        border-radius: 8px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 4px;
        background-color: #f0f2f5;
        color: #4b5563;
    }
    .badge-primary {
        background-color: #eff6ff;
        color: #2563eb;
    }
</style>
""",
    unsafe_allow_html=True,
)

# 2. API Key
API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get(
    "GOOGLE_MAPS_API_KEY"
)
if not API_KEY:
    st.error("Please add GOOGLE_MAPS_API_KEY in your Streamlit Secrets.")
    st.stop()

# 3. State Management
if "screen" not in st.session_state:
    st.session_state.screen = "setup"
if "user_coords" not in st.session_state:
    st.session_state.user_coords = None
if "max_drive" not in st.session_state:
    st.session_state.max_drive = 15
if "open_now_only" not in st.session_state:
    st.session_state.open_now_only = True
if "selected_meals" not in st.session_state:
    st.session_state.selected_meals = []
if "selected_cuisines" not in st.session_state:
    st.session_state.selected_cuisines = []
if "veto_cuisines" not in st.session_state:
    st.session_state.veto_cuisines = []
if "budget" not in st.session_state:
    st.session_state.budget = ["$", "$$"]
if "vibe" not in st.session_state:
    st.session_state.vibe = "Any"
if "pool" not in st.session_state:
    st.session_state.pool = []
if "rejected_ids" not in st.session_state:
    st.session_state.rejected_ids = set()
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
    "Wings & Chicken",
    "Pizza & Calzones",
    "Pasta & Italian",
    "Sushi & Poke",
    "Noodles & Ramen",
    "Tacos & Burritos",
    "Gyros & Shawarma",
    "Subs & Sandwiches",
    "Bowls & Salads",
    "BBQ & Smoked Meats",
    "Steakhouse",
    "Seafood",
    "Breakfast",
]

BRAND_CUISINE_MAP = {
    r"\b(better blend|currito|clean eatz|corelife|bibibop|tropical smoothie|smoothie king|pulp juice|playa bowls)\b": "Health Foods & Bowls",
    r"\b(taste of jerusalem|anatolian grill|al-madina|cedar land|cedarland|taziki'?s|pita pit|naf naf|halal guys|gyro palace)\b": "Mediterranean",
    r"\b(taco bell|chipotle|qdoba|del taco|moe's|agave & rye|victor'?s taco|el toro|chiapas|sueño|taqueria)\b": "Mexican",
    r"\b(mcdonald'?s|burger king|wendy'?s|culver'?s|five guys|sonic|white castle|smashburger)\b": "American",
    r"\b(chick-fil-a|kfc|popeyes|raising cane'?s|church'?s|wingstop|roosters)\b": "American",
    r"\b(arby'?s|subway|jersey mike'?s|jimmy john'?s|firehouse subs|penn station|mcalister'?s)\b": "Sandwiches & Deli",
    r"\b(domino'?s|pizza hut|papa john'?s|little caesars|marion'?s|cassano'?s|marco'?s|donatos|old scratch)\b": "Pizza",
    r"\b(first watch|legacy pancake|original pancake|waffle house)\b": "Breakfast",
    r"\b(city barbecue|city bbq)\b": "Barbecue",
}


def extract_meal_type(name, desc, types):
    text = f"{name} {desc} {' '.join(types or [])}".lower()
    if any(w in text for w in ["sushi", "poke", "nigiri", "raw fish"]):
        return "Sushi & Poke"
    if any(
        w in text for w in ["ramen", "noodle", "pho ", "pad thai", "lo mein"]
    ):
        return "Noodles & Ramen"
    if any(w in text for w in ["pizza", "calzone", "pizzeria"]):
        return "Pizza & Calzones"
    if any(w in text for w in ["pasta", "spaghetti", "lasagna", "italian"]):
        return "Pasta & Italian"
    if any(w in text for w in ["burger", "burgers", "cheeseburger"]):
        return "Burgers"
    if any(w in text for w in ["wing", "wings", "tenders", "chicken fingers"]):
        return "Wings & Chicken"
    if any(w in text for w in ["taco", "tacos", "burrito", "enchilada"]):
        return "Tacos & Burritos"
    if any(w in text for w in ["gyro", "gyros", "shawarma", "falafel"]):
        return "Gyros & Shawarma"
    if any(w in text for w in ["sub", "sandwich", "deli"]):
        return "Subs & Sandwiches"
    if any(w in text for w in ["bowl", "smoothie", "salad"]):
        return "Bowls & Salads"
    if any(w in text for w in ["bbq", "barbeque", "ribs", "brisket"]):
        return "BBQ & Smoked Meats"
    if any(w in text for w in ["steak", "prime rib", "chophouse"]):
        return "Steakhouse"
    if any(w in text for w in ["seafood", "fish", "shrimp"]):
        return "Seafood"
    if any(w in text for w in ["pancake", "waffle", "brunch", "breakfast"]):
        return "Breakfast"
    return "Comfort Food"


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
    if any(w in name_lower for w in ["thai", "pad thai"]):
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
    if any(w in name_lower for w in ["indian", "curry", "tikka"]):
        return "Indian"
    if any(w in name_lower for w in ["asian", "kpot", "noodle"]):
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
        for w in ["pizza", "pizzeria", "marion's", "cassano's", "donatos"]
    ):
        return "Pizza"
    if any(w in name_lower for w in ["italian", "trattoria", "pasta"]):
        return "Italian"
    if any(
        w in name_lower
        for w in ["subway", "jersey mike", "jimmy john", "arby", "deli", "panera"]
    ):
        return "Sandwiches & Deli"
    if any(
        w in name_lower
        for w in ["bbq", "barbeque", "smokehouse", "city barbecue"]
    ):
        return "Barbecue"
    if any(w in name_lower for w in ["pancake", "waffle", "brunch", "breakfast"]):
        return "Breakfast"
    if any(w in name_lower for w in ["brewery", "brewing", "brewpub"]):
        return "Brewery"
    if any(w in name_lower for w in ["steakhouse", "chophouse", "steak"]):
        return "Steak"
    if any(w in name_lower for w in ["seafood", "fish"]):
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


@st.cache_data(ttl=43200, show_spinner=False)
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
        "top restaurants",
        "mediterranean greek gyro",
        "asian restaurant sushi thai ramen",
        "health food smoothies bowls",
        "pizza italian",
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
                "text", "Local neighborhood favorite."
            )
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


def return_to_home():
    """Resets tournament queues and returns to setup screen."""
    st.session_state.screen = "setup"
    st.session_state.duel_champion = None
    st.session_state.duel_challenger = None
    st.session_state.duel_queue = []
    st.session_state.rejected_ids.clear()
    st.rerun()


# ==========================================
# SCREEN 1: Setup & Starting Gate
# ==========================================
if st.session_state.screen == "setup":
    st.markdown(
        "<div style='text-align: center; margin-bottom: 20px;'><h1>🍽️ Food Duel</h1><p style='color: #6b7280; margin-top: -10px;'>Cure food indecision in under 60 seconds.</p></div>",
        unsafe_allow_html=True,
    )

    with st.container():
        loc_choice = st.radio(
            "Location",
            ["📍 Auto-GPS Location", "✏️ Type Address"],
            horizontal=True,
            label_visibility="collapsed",
        )
        if loc_choice == "📍 Auto-GPS Location":
            coords = get_geolocation()
            if coords:
                st.session_state.user_coords = (
                    coords["coords"]["latitude"],
                    coords["coords"]["longitude"],
                )
                st.caption("✅ GPS Locked")
            else:
                st.caption(
                    "Allow browser location access or select 'Type Address'"
                )
        else:
            typed_addr = st.text_input(
                "Address", "Centerville, OH", label_visibility="collapsed"
            )
            if typed_addr:
                gmaps = googlemaps.Client(key=API_KEY)
                g = gmaps.geocode(typed_addr)
                if g:
                    st.session_state.user_coords = (
                        g[0]["geometry"]["location"]["lat"],
                        g[0]["geometry"]["location"]["lng"],
                    )

        st.session_state.max_drive = st.select_slider(
            "🚗 Maximum Drive Tolerance",
            options=[5, 10, 15, 20, 25, 30],
            value=st.session_state.max_drive,
            format_func=lambda x: f"{x} mins",
        )

    # 1. OPTIONAL PREFERENCES EXPANDER
    with st.expander("🎯 Filter Preferences (Optional)", expanded=False):
        st.session_state.selected_meals = st.multiselect(
            "Craving a specific meal?",
            ALL_MEAL_TYPES,
            default=st.session_state.selected_meals,
            placeholder="e.g. Burgers, Tacos, Sushi...",
        )

        tab_c1, tab_c2 = st.tabs(["Cuisine Cravings", "VETO Cuisines"])
        with tab_c1:
            st.session_state.selected_cuisines = st.multiselect(
                "Cuisines you want:",
                ALL_CUISINES,
                default=st.session_state.selected_cuisines,
                placeholder="Leave empty for all cuisines",
            )
        with tab_c2:
            st.session_state.veto_cuisines = st.multiselect(
                "Cuisines to exclude:",
                ALL_CUISINES,
                default=st.session_state.veto_cuisines,
                placeholder="Select cuisines to eliminate",
            )

        c_vibe, c_price = st.columns(2)
        with c_vibe:
            st.session_state.vibe = st.selectbox(
                "Vibe:",
                ["Any", "Sit-down / Dine-in", "Quick / Fast Casual"],
                index=["Any", "Sit-down / Dine-in", "Quick / Fast Casual"].index(
                    st.session_state.vibe
                ),
            )
        with c_price:
            st.session_state.budget = st.multiselect(
                "Price:",
                ["$", "$$", "$$$", "$$$$"],
                default=st.session_state.budget,
            )

    # 2. OPEN NOW TOGGLE
    st.session_state.open_now_only = st.toggle(
        "🕒 Open Right Now Only", value=st.session_state.open_now_only
    )

    st.write("")

    # Action Buttons
    col_duel, col_list = st.columns([1.5, 1])

    with col_duel:
        if st.button("⚔️ Start Duel!", type="primary", use_container_width=True):
            if not st.session_state.user_coords:
                st.session_state.user_coords = (39.6284, -84.1594)

            with st.spinner("Finding contenders..."):
                pool = fetch_places_cached(
                    API_KEY, *st.session_state.user_coords
                )
                dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
                times = compute_routes(
                    API_KEY, st.session_state.user_coords, dests
                )
                for i, p in enumerate(pool):
                    p["drive_time"] = times.get(i, 999)

                # Filter contenders
                filtered = [
                    p
                    for p in pool
                    if p["drive_time"] <= st.session_state.max_drive
                    and p["place_id"] not in st.session_state.rejected_ids
                ]
                if st.session_state.open_now_only:
                    filtered = [p for p in filtered if p.get("open_now", True)]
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
                        if p["cuisine"] in st.session_state.selected_cuisines
                    ]
                if st.session_state.veto_cuisines:
                    filtered = [
                        p
                        for p in filtered
                        if p["cuisine"] not in st.session_state.veto_cuisines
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

                filtered.sort(
                    key=lambda x: (
                        -x["rating"],
                        x["drive_time"],
                        -x["reviews"],
                    )
                )

                if len(filtered) < 2:
                    st.error(
                        "Not enough matching restaurants found! Try loosening filters or increasing drive time."
                    )
                else:
                    st.session_state.pool = filtered
                    tournament_pool = filtered[:6]
                    random.shuffle(tournament_pool)
                    st.session_state.duel_champion = tournament_pool[0]
                    st.session_state.duel_challenger = tournament_pool[1]
                    st.session_state.duel_queue = tournament_pool[2:]
                    st.session_state.round_num = 1
                    st.session_state.total_rounds = (
                        len(st.session_state.duel_queue) + 1
                    )
                    st.session_state.screen = "duel"
                    st.rerun()

    with col_list:
        if st.button("👀 Just Top 3", use_container_width=True):
            if not st.session_state.user_coords:
                st.session_state.user_coords = (39.6284, -84.1594)
            with st.spinner("Finding picks..."):
                pool = fetch_places_cached(
                    API_KEY, *st.session_state.user_coords
                )
                dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
                times = compute_routes(
                    API_KEY, st.session_state.user_coords, dests
                )
                for i, p in enumerate(pool):
                    p["drive_time"] = times.get(i, 999)

                filtered = [
                    p
                    for p in pool
                    if p["drive_time"] <= st.session_state.max_drive
                    and p["place_id"] not in st.session_state.rejected_ids
                ]
                if st.session_state.open_now_only:
                    filtered = [p for p in filtered if p.get("open_now", True)]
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
                        if p["cuisine"] in st.session_state.selected_cuisines
                    ]
                if st.session_state.veto_cuisines:
                    filtered = [
                        p
                        for p in filtered
                        if p["cuisine"] not in st.session_state.veto_cuisines
                    ]
                if st.session_state.budget:
                    filtered = [
                        p
                        for p in filtered
                        if p["price"] in st.session_state.budget
                    ]

                filtered.sort(key=lambda x: (-x["rating"], x["drive_time"]))
                st.session_state.pool = filtered[:3]
                st.session_state.screen = "list"
                st.rerun()

# ==========================================
# SCREEN 2: The Duel Showdowns
# ==========================================
elif st.session_state.screen == "duel":
    # Top navigation bar
    top_c1, top_c2 = st.columns([1, 4])
    with top_c1:
        if st.button("🏠 Home", use_container_width=True):
            return_to_home()

    champ = st.session_state.duel_champion
    challenger = st.session_state.duel_challenger

    progress_val = st.session_state.round_num / st.session_state.total_rounds
    st.progress(
        progress_val,
        text=f"Showdown {st.session_state.round_num} of {st.session_state.total_rounds}",
    )

    st.markdown(
        "<div style='text-align: center; font-size: 1.15rem; font-weight: 700; margin-bottom: 12px;'>Which one sounds better right now?</div>",
        unsafe_allow_html=True,
    )

    # CARD A
    with st.container():
        st.markdown(
            f"""
        <div class="food-card">
            <span class="badge badge-primary">{champ['cuisine']}</span>
            <span class="badge">{champ['meal_type']}</span>
            <span class="badge">{champ['price']}</span>
            <h3 style="margin-top: 6px; margin-bottom: 2px;">{champ['name']}</h3>
            <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 8px;">🚗 {champ['drive_time']} mins away • ⭐ {champ['rating']} ({champ['reviews']})</p>
            <p style="font-size: 0.9rem; color: #374151; margin-bottom: 0;">{champ['desc']}</p>
        </div>
        """,
            unsafe_allow_html=True,
        )

        if st.button(
            f"😋 Choose {champ['name']}",
            key="btn_champ",
            type="primary",
            use_container_width=True,
        ):
            if st.session_state.duel_queue:
                st.session_state.duel_challenger = (
                    st.session_state.duel_queue.pop(0)
                )
                st.session_state.round_num += 1
                st.rerun()
            else:
                st.session_state.screen = "winner"
                st.rerun()

    st.markdown(
        "<div style='text-align: center; font-weight: 800; font-size: 1.1rem; color: #9ca3af; margin: 6px 0;'>— VS —</div>",
        unsafe_allow_html=True,
    )

    # CARD B
    with st.container():
        st.markdown(
            f"""
        <div class="food-card">
            <span class="badge badge-primary">{challenger['cuisine']}</span>
            <span class="badge">{challenger['meal_type']}</span>
            <span class="badge">{challenger['price']}</span>
            <h3 style="margin-top: 6px; margin-bottom: 2px;">{challenger['name']}</h3>
            <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 8px;">🚗 {challenger['drive_time']} mins away • ⭐ {challenger['rating']} ({challenger['reviews']})</p>
            <p style="font-size: 0.9rem; color: #374151; margin-bottom: 0;">{challenger['desc']}</p>
        </div>
        """,
            unsafe_allow_html=True,
        )

        if st.button(
            f"😋 Choose {challenger['name']}",
            key="btn_challenger",
            type="primary",
            use_container_width=True,
        ):
            st.session_state.duel_champion = challenger
            if st.session_state.duel_queue:
                st.session_state.duel_challenger = (
                    st.session_state.duel_queue.pop(0)
                )
                st.session_state.round_num += 1
                st.rerun()
            else:
                st.session_state.screen = "winner"
                st.rerun()

# ==========================================
# SCREEN 3: The Crowned Winner
# ==========================================
elif st.session_state.screen == "winner":
    # Top navigation bar
    top_c1, top_c2 = st.columns([1, 4])
    with top_c1:
        if st.button("🏠 Home", use_container_width=True):
            return_to_home()

    winner = st.session_state.duel_champion
    st.balloons()

    st.markdown(
        "<div style='text-align: center;'><h1>👑 We Have a Winner!</h1><p style='color: #6b7280;'>Decision locked in.</p></div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
    <div class="food-card" style="border: 2px solid #2563eb; background: #fafcff;">
        <span class="badge badge-primary">Tournament Champion</span>
        <span class="badge">{winner['cuisine']}</span>
        <span class="badge">{winner['meal_type']}</span>
        <h2 style="margin-top: 8px; margin-bottom: 4px; color: #1e3a8a;">{winner['name']}</h2>
        <p style="color: #4b5563; font-size: 0.95rem; margin-bottom: 10px;">
            🚗 <b>{winner['drive_time']} mins drive</b> • ⭐ <b>{winner['rating']}</b> ({winner['reviews']} reviews) • {winner['price']}
        </p>
        <p style="font-size: 0.92rem; color: #374151;">{winner['desc']}</p>
        <p style="font-size: 0.8rem; color: #9ca3af; margin-top: 8px;">📍 {winner['address']}</p>
    </div>
    """,
        unsafe_allow_html=True,
    )

    nav_url = f"https://www.google.com/maps/dir/?api=1&destination={winner['lat']},{winner['lng']}"
    st.link_button(
        f"🚗 Navigate to {winner['name']}",
        nav_url,
        type="primary",
        use_container_width=True,
    )

    col_w1, col_w2 = st.columns(2)
    with col_w1:
        if winner.get("phone"):
            st.link_button(
                "📞 Call", f"tel:{winner['phone']}", use_container_width=True
            )
        else:
            st.button("📞 No Phone", disabled=True, use_container_width=True)
    with col_w2:
        if winner.get("website"):
            st.link_button(
                "🌐 View Menu", winner["website"], use_container_width=True
            )
        else:
            st.button("🌐 No Menu", disabled=True, use_container_width=True)

    st.write("")

    if st.button(
        "🙅‍♂️ Not feeling this? Reject & Try Runner-Up", use_container_width=True
    ):
        st.session_state.rejected_ids.add(winner["place_id"])
        remaining_pool = [
            p
            for p in st.session_state.pool
            if p["place_id"] not in st.session_state.rejected_ids
        ]
        if len(remaining_pool) >= 2:
            st.session_state.duel_champion = remaining_pool[0]
            st.session_state.duel_challenger = remaining_pool[1]
            st.session_state.duel_queue = remaining_pool[2:5]
            st.session_state.round_num = 1
            st.session_state.total_rounds = len(st.session_state.duel_queue) + 1
            st.session_state.screen = "duel"
            st.rerun()
        elif remaining_pool:
            st.session_state.duel_champion = remaining_pool[0]
            st.rerun()
        else:
            st.info("No more alternatives found. Let's adjust filters!")
            return_to_home()

# ==========================================
# SCREEN 4: Top 3 Cards
# ==========================================
elif st.session_state.screen == "list":
    top_c1, top_c2 = st.columns([1, 4])
    with top_c1:
        if st.button("🏠 Home", use_container_width=True):
            return_to_home()

    st.subheader("🎯 Top 3 Curated Picks")
    for pick in st.session_state.pool:
        with st.container():
            st.markdown(
                f"""
            <div class="food-card">
                <span class="badge badge-primary">{pick['cuisine']}</span>
                <span class="badge">{pick['meal_type']}</span>
                <span class="badge">{pick['price']}</span>
                <h3 style="margin-top: 4px; margin-bottom: 2px;">{pick['name']}</h3>
                <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 6px;">🚗 {pick['drive_time']} mins • ⭐ {pick['rating']}</p>
                <p style="font-size: 0.88rem; color: #374151; margin-bottom: 8px;">{pick['desc']}</p>
            </div>
            """,
                unsafe_allow_html=True,
            )
            nav_url = f"https://www.google.com/maps/dir/?api=1&destination={pick['lat']},{pick['lng']}"
            st.link_button(
                f"🚗 Drive to {pick['name']}",
                nav_url,
                use_container_width=True,
            )
