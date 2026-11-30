import json
import os
import random
import re
import googlemaps
import numpy as np
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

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
        padding-top: 0.8rem;
        padding-bottom: 2rem;
        max-width: 480px;
        margin: auto;
    }
    h1, h2, h3 {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        font-weight: 700;
        letter-spacing: -0.5px;
    }
    
    /* Standard Big Action Buttons (Start, Duel, Navigate) */
    .stButton>button {
        border-radius: 14px;
        height: 3.2rem;
        font-size: 1.05rem;
        font-weight: 600;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06);
        transition: all 0.12s ease;
    }
    .stButton>button:active {
        transform: scale(0.97);
    }
    
    /* PURE MINIMALIST HOUSE OUTLINE ICON (img_1 exact match) */
    div.outline-home-btn button {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 0px !important;
        margin-bottom: 8px !important;
        height: 36px !important;
        width: 36px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        cursor: pointer !important;
    }
    div.outline-home-btn svg {
        stroke: #9ca3af;
        stroke-width: 2.2;
        fill: none;
        transition: stroke 0.15s ease, transform 0.1s ease;
    }
    div.outline-home-btn button:hover svg,
    div.outline-home-btn button:active svg {
        stroke: #f1f5f9;
        transform: scale(1.08);
    }

    /* Clean inputs without extra divider lines */
    div[data-testid="stRadio"], 
    div[data-testid="stSlider"],
    hr {
        border: none !important;
        box-shadow: none !important;
    }

    /* Result Food Cards */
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

ALL_CUISINES = [
    "American",
    "Asian",
    "Barbecue",
    "Breakfast",
    "Brewery",
    "Cafe",
    "Chinese",
    "Health Bowls",
    "Indian",
    "Italian",
    "Japanese",
    "Mediterranean",
    "Mexican",
    "Pizza",
    "Sandwiches",
    "Seafood",
    "Steak",
    "Thai",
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
    "BBQ & Smoked",
    "Steakhouse",
    "Seafood",
    "Breakfast",
]

# 3. State Management
if "screen" not in st.session_state:
    st.session_state.screen = "setup"

# SEPARATE LOCATION STATES: Never cross-contaminate!
if "device_gps_coords" not in st.session_state:
    st.session_state.device_gps_coords = (39.6284, -84.1594)
if "device_gps_address" not in st.session_state:
    st.session_state.device_gps_address = "Centerville, OH"

if "typed_address" not in st.session_state:
    st.session_state.typed_address = "Beavercreek, OH"
if "location_mode" not in st.session_state:
    st.session_state.location_mode = "📍 Current Device Location"

# Active address shown in the text input box
if "current_input_value" not in st.session_state:
    st.session_state.current_input_value = st.session_state.device_gps_address

if "max_drive" not in st.session_state:
    st.session_state.max_drive = 20
if "open_now_only" not in st.session_state:
    st.session_state.open_now_only = True
if "only_dine_in" not in st.session_state:
    st.session_state.only_dine_in = False
if "only_fast_food" not in st.session_state:
    st.session_state.only_fast_food = False
if "budget" not in st.session_state:
    st.session_state.budget = ["$", "$$", "$$$", "$$$$"]
if "selected_meals" not in st.session_state:
    st.session_state.selected_meals = []
if "pool" not in st.session_state:
    st.session_state.pool = []
if "rejected_ids" not in st.session_state:
    st.session_state.rejected_ids = set()

# Tri-State Tracker: {cuisine: 0 (neutral), 1 (green like), -1 (red veto)}
if "cuisine_states" not in st.session_state:
    st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

# Read incoming selection when user clicks Duel
query_params = st.query_params
if "grid_data" in query_params:
    try:
        raw_states = json.loads(query_params["grid_data"])
        st.session_state.cuisine_states.update(raw_states)
    except Exception:
        pass
    st.query_params.clear()

# Duel State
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

BRAND_CUISINE_MAP = {
    r"\b(better blend|currito|clean eatz|corelife|bibibop|tropical smoothie|smoothie king|pulp juice|playa bowls)\b": "Health Bowls",
    r"\b(taste of jerusalem|anatolian grill|al-madina|cedar land|cedarland|taziki'?s|pita pit|naf naf|halal guys|gyro palace)\b": "Mediterranean",
    r"\b(taco bell|chipotle|qdoba|del taco|moe's|agave & rye|victor'?s taco|el toro|chiapas|sueño|taqueria)\b": "Mexican",
    r"\b(mcdonald'?s|burger king|wendy'?s|culver'?s|five guys|sonic|white castle|smashburger)\b": "American",
    r"\b(chick-fil-a|kfc|popeyes|raising cane'?s|church'?s|wingstop|roosters)\b": "American",
    r"\b(arby'?s|subway|jersey mike'?s|jimmy john'?s|firehouse subs|penn station|mcalister'?s)\b": "Sandwiches",
    r"\b(domino'?s|pizza hut|papa john'?s|little caesars|marion'?s|cassano'?s|marco'?s|donatos|old scratch)\b": "Pizza",
    r"\b(first watch|legacy pancake|original pancake|waffle house)\b": "Breakfast",
    r"\b(city barbecue|city bbq)\b": "Barbecue",
}


def normalize_brand_name(name):
    clean = re.sub(
        r"\s*-\s*(Centerville|Dayton|Kettering|Miamisburg|Springboro|Beavercreek|Cornerstone|Wilmington|Lebanon|Bellbrook|Washington Township|Fairborn).*",
        "",
        name,
        flags=re.IGNORECASE,
    )
    clean = re.sub(r"\s*#\d+.*", "", clean)
    clean = re.sub(r"\s*\(.*?\)", "", clean)
    return clean.strip()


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
        return "BBQ & Smoked"
    if any(w in text for w in ["steak", "prime rib", "chophouse"]):
        return "Steakhouse"
    if any(w in text for w in ["seafood", "fish", "shrimp"]):
        return "Seafood"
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
        return "Health Bowls"
    if any(w in name_lower for w in ["thai", "pad thai"]):
        return "Thai"
    if any(w in name_lower for w in ["japanese", "sushi", "ramen"]):
        return "Japanese"
    if any(w in name_lower for w in ["chinese", "szechuan", "mandarin", "wok"]):
        return "Chinese"
    if any(
        w in name_lower
        for w in [
            "indian",
            "curry",
            "tikka",
            "tandoori",
            "masala",
            "pasha",
            "amar",
        ]
    ):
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
        return "Sandwiches"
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

    return "American"


def parse_price(price_level_str):
    mapping = {
        "PRICE_LEVEL_INEXPENSIVE": "$",
        "PRICE_LEVEL_MODERATE": "$$",
        "PRICE_LEVEL_EXPENSIVE": "$$$",
        "PRICE_LEVEL_VERY_EXPENSIVE": "$$$$",
    }
    return mapping.get(price_level_str, "$$")


@st.cache_data(ttl=3600, show_spinner=False)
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
        "top dinner restaurants",
        "popular lunch restaurants",
        "casual dining spots",
        "mediterranean greek gyro falafel",
        "indian restaurant curry tikka",
        "asian restaurant sushi thai ramen chinese",
        "pizza italian pasta",
        "mexican tacos burritos",
        "bbq burgers wings smokehouse",
        "breakfast brunch cafe diner",
        "steakhouse seafood",
        "healthy bowls smoothies salads",
    ]
    seen = set()
    restaurants = []

    for q in queries:
        payload = {
            "textQuery": q,
            "locationBias": {
                "circle": {
                    "center": {"latitude": lat, "longitude": lng},
                    "radius": 32000.0,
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
            raw_name = p.get("displayName", {}).get("text", "Unknown")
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
                    "name": raw_name,
                    "brand_name": normalize_brand_name(raw_name),
                    "lat": loc.get("latitude"),
                    "lng": loc.get("longitude"),
                    "rating": p.get("rating", 0.0),
                    "reviews": p.get("userRatingCount", 0),
                    "price": parse_price(p.get("priceLevel")),
                    "cuisine": extract_cuisine(raw_name, ptype, types),
                    "meal_type": extract_meal_type(raw_name, desc, types),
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


def render_minimalist_home_icon():
    """Renders the simple house outline icon [img_1] with 100% reliable state reset."""
    c_btn, _ = st.columns([1, 8])
    with c_btn:
        st.markdown(
            """
        <div class="outline-home-btn">
            <button onclick="document.querySelector('button[key=hidden_nav_home_btn]').click();" title="Return to Home">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="26" height="26">
                    <path d="M3 9.5L12 3l9 6.5V20a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9.5z" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M9 21V12h6v9" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </button>
        </div>
        """,
            unsafe_allow_html=True,
        )
        if st.button(" ", key="hidden_nav_home_btn", help="Return to Home"):
            st.session_state.screen = "setup"
            st.session_state.duel_champion = None
            st.session_state.duel_challenger = None
            st.session_state.duel_queue = []
            st.session_state.rejected_ids.clear()
            st.rerun()


def consolidate_chains(restaurant_list):
    groups = {}
    for r in restaurant_list:
        b = r["brand_name"].lower()
        if b not in groups:
            groups[b] = []
        groups[b].append(r)

    consolidated = []
    for b, locs in groups.items():
        locs.sort(key=lambda x: x["drive_time"])
        primary = locs[0].copy()
        primary["alt_locations"] = locs[1:]
        consolidated.append(primary)

    return consolidated


def get_active_origin():
    if (
        st.session_state.location_mode == "📍 Current Device Location"
        and st.session_state.device_gps_coords
    ):
        return st.session_state.device_gps_coords
    else:
        try:
            gmaps = googlemaps.Client(key=API_KEY)
            g = gmaps.geocode(st.session_state.typed_address)
            if g:
                return (
                    g[0]["geometry"]["location"]["lat"],
                    g[0]["geometry"]["location"]["lng"],
                )
        except Exception:
            pass
        return (39.6284, -84.1594)


def get_filtered_pool_for_duel():
    lat, lng = get_active_origin()
    pool = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3))
    dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
    times = compute_routes(API_KEY, (lat, lng), dests)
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
            p
            for p in filtered
            if p["meal_type"] in st.session_state.selected_meals
        ]

    green_cuisines = [
        c
        for c, state in st.session_state.cuisine_states.items()
        if state == 1
    ]
    red_cuisines = [
        c
        for c, state in st.session_state.cuisine_states.items()
        if state == -1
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


# Callback when switching Location Mode (Clean, Zero-Glitch)
def on_location_mode_change():
    if (
        st.session_state.loc_selector_radio
        == "📍 Current Device Location"
    ):
        st.session_state.location_mode = "📍 Current Device Location"
        st.session_state.current_input_value = (
            st.session_state.device_gps_address
        )
    else:
        st.session_state.location_mode = "✏️ Type Address"
        st.session_state.current_input_value = st.session_state.typed_address


# Callback when user modifies the address text box
def on_address_text_change():
    val = st.session_state.single_location_input
    st.session_state.current_input_value = val
    if st.session_state.location_mode == "✏️ Type Address":
        st.session_state.typed_address = val


# ==========================================
# SCREEN 1: Setup & Starting Gate
# ==========================================
if st.session_state.screen == "setup":
    st.markdown(
        "<div style='text-align: center; margin-bottom: 20px;'><h1>🍽️ Food Duel</h1><p style='color: #6b7280; margin-top: -8px;'>Cure food indecision in under 60 seconds.</p></div>",
        unsafe_allow_html=True,
    )

    # Clean 2-Way Mode Selector with immediate reactive callback
    st.radio(
        "Location Mode",
        ["📍 Current Device Location", "✏️ Type Address"],
        index=0
        if st.session_state.location_mode == "📍 Current Device Location"
        else 1,
        key="loc_selector_radio",
        on_change=on_location_mode_change,
        horizontal=True,
        label_visibility="collapsed",
    )

    # SINGLE UNIVERSAL ADDRESS BOX (Never unmounts, never shifts, never glitches)
    st.text_input(
        "Address",
        value=st.session_state.current_input_value,
        key="single_location_input",
        on_change=on_address_text_change,
        label_visibility="collapsed",
    )

    st.write("")
    st.session_state.max_drive = st.select_slider(
        "🚗 Maximum Drive Tolerance",
        options=[5, 10, 15, 20, 25, 30],
        value=st.session_state.max_drive,
        format_func=lambda x: f"{x} mins",
    )

    st.session_state.open_now_only = st.toggle(
        "🕒 Open Right Now Only", value=st.session_state.open_now_only
    )

    st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)

    if st.button("⚔️ Start Food Duel!", type="primary", use_container_width=True):
        st.session_state.screen = "cuisine_grid"
        st.rerun()

    if st.button("👀 Browse All Local Restaurants", use_container_width=True):
        st.session_state.screen = "list"
        st.rerun()

# ==========================================
# SCREEN 1B: Cuisine & Meal Preferences Grid
# ==========================================
elif st.session_state.screen == "cuisine_grid":
    render_minimalist_home_icon()

    st.markdown(
        "<div style='text-align: center; margin-top: 2px; margin-bottom: 16px;'><h2>🍽️ What's the Mood?</h2></div>",
        unsafe_allow_html=True,
    )

    # 1. Clean Checkboxes for Service Type (Side by Side)
    col_chk1, col_chk2 = st.columns(2)
    with col_chk1:
        st.session_state.only_dine_in = st.checkbox(
            "🍽️ Sit-down only",
            value=st.session_state.only_dine_in,
        )
    with col_chk2:
        st.session_state.only_fast_food = st.checkbox(
            "⚡ Quick bite only",
            value=st.session_state.only_fast_food,
        )

    # 2. Price Multi-Selector
    st.session_state.budget = st.multiselect(
        "Price range:",
        ["$", "$$", "$$$", "$$$$"],
        default=st.session_state.budget,
        placeholder="Select price levels (e.g. $, $$)",
    )

    # 3. Preferred Meals Selector (Optional)
    st.session_state.selected_meals = st.multiselect(
        "Craving a specific dish? (optional)",
        ALL_MEAL_TYPES,
        default=st.session_state.selected_meals,
        placeholder="e.g. Burgers, Tacos, Sushi, Pasta...",
    )

    # 4. Grid Instructions: Positioned IMMEDIATELY above the grid
    st.markdown(
        "<div style='text-align: center; margin-top: 14px; margin-bottom: 8px;'><p style='color: #6b7280; font-size: 0.88rem;'>Tap <b>1x for Green</b> (Craving), <b>2x for Red</b> (Veto), <b>3x to Clear</b>.</p></div>",
        unsafe_allow_html=True,
    )

    cuisines_init = [
        {"name": c, "state": st.session_state.cuisine_states[c]}
        for c in ALL_CUISINES
    ]
    cuisines_json_str = json.dumps(cuisines_init)

    # PURE IN-MEMORY 1-TAP GRID (Instantaneous, 0ms double-click bug)
    grid_component_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            user-select: none;
            touch-action: manipulation;
            -webkit-tap-highlight-color: transparent;
        }}
        body {{
            background: transparent;
            padding: 0px 2px;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 8px;
            width: 100%;
        }}
        .tile {{
            display: flex;
            align-items: center;
            justify-content: center;
            text-align: center;
            height: 56px;
            border-radius: 15px;
            font-weight: 700;
            font-size: 13.5px;
            padding: 4px;
            cursor: pointer;
            color: #ffffff;
            border: 2px solid rgba(255, 255, 255, 0.85);
            box-shadow: 0 4px 10px rgba(0,0,0,0.15);
            transition: transform 0.05s ease;
        }}
        .tile:active {{
            transform: scale(0.93);
        }}
        .state-0 {{
            background-color: #0284c7 !important;
        }}
        .state-1 {{
            background-color: #10b981 !important;
            border-color: #ffffff !important;
            box-shadow: 0 0 12px rgba(16, 185, 129, 0.7) !important;
        }}
        .state-neg1 {{
            background-color: #ef4444 !important;
            border-color: #ffffff !important;
            box-shadow: 0 0 12px rgba(239, 68, 68, 0.7) !important;
        }}
    </style>
    </head>
    <body>
        <div class="grid" id="cuisine-grid"></div>

        <script>
            let items = {cuisines_json_str};

            function render() {{
                const container = document.getElementById('cuisine-grid');
                container.innerHTML = '';
                items.forEach((item, idx) => {{
                    const el = document.createElement('div');
                    const cssClass = item.state === 1 ? 'state-1' : (item.state === -1 ? 'state-neg1' : 'state-0');
                    el.className = 'tile ' + cssClass;
                    
                    let prefix = '';
                    if (item.state === 1) prefix = '✓ ';
                    if (item.state === -1) prefix = '✕ ';
                    el.innerText = prefix + item.name;

                    // Direct pointerdown: Instant 0ms response
                    el.addEventListener('pointerdown', (e) => {{
                        e.preventDefault();
                        if (item.state === 0) item.state = 1;
                        else if (item.state === 1) item.state = -1;
                        else item.state = 0;
                        
                        // In-place CSS toggle without destroying DOM
                        el.className = 'tile ' + (item.state === 1 ? 'state-1' : (item.state === -1 ? 'state-neg1' : 'state-0'));
                        let p = item.state === 1 ? '✓ ' : (item.state === -1 ? '✕ ' : '');
                        el.innerText = p + item.name;
                        
                        // Silently store without reloading page
                        sessionStorage.setItem('food_duel_grid', JSON.stringify(items));
                    }});

                    container.appendChild(el);
                }});
            }}
            render();
        </script>
    </body>
    </html>
    """

    components.html(grid_component_html, height=395)

    # Clean spacing separating grid from action buttons
    st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)

    c_start, c_skip = st.columns([1.5, 1])
    with c_start:
        if st.button("⚔️ Duel Selected!", type="primary", use_container_width=True):
            with st.spinner(""):
                pool = get_filtered_pool_for_duel()
                if len(pool) < 2:
                    st.error(
                        "Not enough open restaurants matched your selections within your drive time! Try increasing drive time or budget."
                    )
                else:
                    st.session_state.pool = pool
                    t_pool = pool[:6]
                    random.shuffle(t_pool)
                    st.session_state.duel_champion = t_pool[0]
                    st.session_state.duel_challenger = t_pool[1]
                    st.session_state.duel_queue = t_pool[2:]
                    st.session_state.round_num = 1
                    st.session_state.total_rounds = (
                        len(st.session_state.duel_queue) + 1
                    )
                    st.session_state.screen = "duel"
                    st.rerun()

    with c_skip:
        if st.button("Skip Grid ➡️", use_container_width=True):
            st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}
            pool = get_filtered_pool_for_duel()
            if len(pool) >= 2:
                st.session_state.pool = pool
                t_pool = pool[:6]
                random.shuffle(t_pool)
                st.session_state.duel_champion = t_pool[0]
                st.session_state.duel_challenger = t_pool[1]
                st.session_state.duel_queue = t_pool[2:]
                st.session_state.round_num = 1
                st.session_state.total_rounds = (
                    len(st.session_state.duel_queue) + 1
                )
                st.session_state.screen = "duel"
                st.rerun()

# ==========================================
# SCREEN 2: Restaurant Showdowns
# ==========================================
elif st.session_state.screen == "duel":
    render_minimalist_home_icon()

    champ = st.session_state.duel_champion
    challenger = st.session_state.duel_challenger

    progress_val = st.session_state.round_num / st.session_state.total_rounds
    st.progress(
        progress_val,
        text=f"Restaurant Showdown {st.session_state.round_num} of {st.session_state.total_rounds}",
    )

    st.markdown(
        "<div style='text-align: center; font-size: 1.15rem; font-weight: 700; margin-bottom: 12px;'>Which spot sounds better?</div>",
        unsafe_allow_html=True,
    )

    # Contender A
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

    # Contender B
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
# SCREEN 3: Winner Screen
# ==========================================
elif st.session_state.screen == "winner":
    render_minimalist_home_icon()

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

    # Show alternate branches if a multi-location chain won
    if winner.get("alt_locations"):
        with st.expander(
            f"📍 Other Nearby Locations for {winner['brand_name']}"
        ):
            for alt in winner["alt_locations"]:
                c_a, c_b = st.columns([3, 1])
                with c_a:
                    st.write(
                        f"**{alt['name']}**\n\n📍 {alt['address']} ({alt['drive_time']} mins away)"
                    )
                with c_b:
                    st.link_button(
                        "Directions",
                        f"https://www.google.com/maps/dir/?api=1&destination={alt['lat']},{alt['lng']}",
                        use_container_width=True,
                    )
                st.divider()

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
            st.info("No more alternatives found. Starting over!")
            st.session_state.screen = "setup"
            st.rerun()

# ==========================================
# SCREEN 4: Browse All Restaurants Directory
# ==========================================
elif st.session_state.screen == "list":
    render_minimalist_home_icon()

    st.markdown(
        "<div style='text-align: center; margin-bottom: 12px;'><h2>🍽️ All Nearby Restaurants</h2></div>",
        unsafe_allow_html=True,
    )

    lat, lng = get_active_origin()
    raw_list = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3))
    dests = [{"lat": p["lat"], "lng": p["lng"]} for p in raw_list]
    times = compute_routes(API_KEY, (lat, lng), dests)
    for i, p in enumerate(raw_list):
        p["drive_time"] = times.get(i, 999)

    consolidated_all = consolidate_chains(raw_list)

    # DEDICATED LIVE FILTER CONTROLS FOR BROWSE ALL
    search_query = st.text_input(
        "🔍 Search restaurant, dish, or cuisine", placeholder="e.g. Pizza, Thai, Burgers..."
    )

    f_col1, f_col2 = st.columns(2)
    with f_col1:
        f_cuisine = st.selectbox(
            "Cuisine Filter", ["All Cuisines"] + ALL_CUISINES
        )
    with f_col2:
        f_price = st.multiselect(
            "Price",
            ["$", "$$", "$$$", "$$$$"],
            default=["$", "$$", "$$$", "$$$$"],
        )

    f_drive = st.select_slider(
        "Max Drive Time",
        options=[5, 10, 15, 20, 25, 30, 45],
        value=30,
        format_func=lambda x: f"{x} mins",
    )

    filtered_browse = [p for p in consolidated_all if p["drive_time"] <= f_drive]
    if f_cuisine != "All Cuisines":
        filtered_browse = [
            p
            for p in filtered_browse
            if f_cuisine.lower() in p["cuisine"].lower()
            or f_cuisine.lower() in p["meal_type"].lower()
        ]
    if f_price:
        filtered_browse = [
            p for p in filtered_browse if p.get("price") in f_price
        ]
    if search_query:
        sq = search_query.lower()
        filtered_browse = [
            p
            for p in filtered_browse
            if sq in p["name"].lower()
            or sq in p["cuisine"].lower()
            or sq in p["meal_type"].lower()
            or sq in p["desc"].lower()
        ]

    filtered_browse.sort(
        key=lambda x: (x["drive_time"], -x["rating"], -x["reviews"])
    )

    st.markdown(
        f"<p style='color: #9ca3af; font-size: 0.88rem; margin-top: 6px; margin-bottom: 14px;'>Showing <b>{len(filtered_browse)}</b> places near your location.</p>",
        unsafe_allow_html=True,
    )

    for r in filtered_browse:
        st.markdown(
            f"""
        <div class="food-card">
            <span class="badge badge-primary">{r['cuisine']}</span>
            <span class="badge">{r['meal_type']}</span>
            <span class="badge">{r['price']}</span>
            <h3 style="margin-top: 6px; margin-bottom: 2px;">{r['name']}</h3>
            <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 6px;">🚗 {r['drive_time']} mins away • ⭐ {r['rating']} ({r['reviews']})</p>
            <p style="font-size: 0.88rem; color: #374151; margin-bottom: 8px;">{r['desc']}</p>
            <p style="font-size: 0.8rem; color: #9ca3af; margin-bottom: 0;">📍 {r['address']}</p>
        </div>
        """,
            unsafe_allow_html=True,
        )
        st.link_button(
            f"🚗 Directions to {r['name']}",
            f"https://www.google.com/maps/dir/?api=1&destination={r['lat']},{r['lng']}",
            use_container_width=True,
        )
        st.write("")
