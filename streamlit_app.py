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
    
    /* KILL THE BLACK LINE (Hidden streamlit_js_eval iframe container) */
    iframe[title="streamlit_js_eval.streamlit_js_eval"],
    div[data-testid="stCustomComponentV1"]:has(iframe[title="streamlit_js_eval.streamlit_js_eval"]) {
        display: none !important;
        height: 0px !important;
        width: 0px !important;
        margin: 0px !important;
        padding: 0px !important;
        border: none !important;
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
    
    /* Clean standalone SVG Home Icon */
    div.home-btn-container button {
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
    }
    div.home-btn-container svg {
        fill: #9ca3af;
        transition: fill 0.15s ease, transform 0.1s ease;
    }
    div.home-btn-container button:hover svg,
    div.home-btn-container button:active svg {
        fill: #4b5563;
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
if "user_coords" not in st.session_state:
    st.session_state.user_coords = None
if "active_address" not in st.session_state:
    st.session_state.active_address = "Centerville, OH"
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

# Read incoming selection from Grid JS bridge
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
        "popular dinner restaurants",
        "casual dining lunch restaurants",
        "mediterranean greek gyro falafel",
        "indian restaurant curry tikka",
        "asian restaurant sushi thai ramen chinese",
        "pizza italian pasta",
        "mexican tacos burritos",
        "bbq burgers wings smokehouse",
        "breakfast brunch cafe diner",
        "steakhouse seafood",
        "health food smoothies clean bowls",
    ]
    seen = set()
    restaurants = []

    for q in queries:
        payload = {
            "textQuery": f"{q} near Centerville, OH",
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


def render_standalone_home_button():
    """Renders the exact vector house silhouette [img_1] with 100% reliable state reset."""
    c_btn, _ = st.columns([1, 8])
    with c_btn:
        st.markdown(
            """
        <div class="home-btn-container">
            <button onclick="window.parent.postMessage({type: 'streamlit:setComponentValue', value: 'home'}, '*'); document.querySelector('button[key=hidden_nav_home_btn]').click();" title="Return to Home">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="28" height="28">
                    <path d="M 50 14 L 8 49 L 20 49 L 20 86 L 39 86 L 39 63 C 39 57 43 53 49 53 L 51 53 C 57 53 61 57 61 63 L 61 86 L 80 86 L 80 49 L 92 49 Z"/>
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


def get_filtered_pool():
    if not st.session_state.user_coords:
        st.session_state.user_coords = (39.6284, -84.1594)

    pool = fetch_places_cached(API_KEY, *st.session_state.user_coords)
    dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
    times = compute_routes(API_KEY, st.session_state.user_coords, dests)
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

    # 1. Apply Checkbox Service Filters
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

    # 2. Apply Budget Multi-Select Filter
    if st.session_state.budget:
        filtered = [p for p in filtered if p.get("price") in st.session_state.budget]

    # 3. Apply Preferred Meals Filter
    if st.session_state.selected_meals:
        filtered = [
            p
            for p in filtered
            if p["meal_type"] in st.session_state.selected_meals
        ]

    # 4. Enforce Green & Red Cuisines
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


def start_duel_from_pool():
    unique_brands = get_filtered_pool()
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


# ==========================================
# SCREEN 1: Setup & Starting Gate
# ==========================================
if st.session_state.screen == "setup":
    st.markdown(
        "<div style='text-align: center; margin-bottom: 20px;'><h1>🍽️ Food Duel</h1><p style='color: #6b7280; margin-top: -8px;'>Cure food indecision in under 60 seconds.</p></div>",
        unsafe_allow_html=True,
    )

    loc_choice = st.radio(
        "Location",
        ["📍 Current Device Location", "✏️ Type Address"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if loc_choice == "📍 Current Device Location":
        coords = get_geolocation()
        if coords:
            lat = coords["coords"]["latitude"]
            lng = coords["coords"]["longitude"]
            st.session_state.user_coords = (lat, lng)
            try:
                gmaps = googlemaps.Client(key=API_KEY)
                res = gmaps.reverse_geocode((lat, lng))
                if res:
                    st.session_state.active_address = res[0]["formatted_address"]
            except Exception:
                st.session_state.active_address = f"{lat:.4f}, {lng:.4f}"
        else:
            # High-accuracy IP fallback if browser GPS takes a moment
            if (
                not st.session_state.user_coords
                or st.session_state.active_address == "Centerville, OH"
            ):
                try:
                    ip_data = requests.get(
                        "https://ipapi.co/json/", timeout=2
                    ).json()
                    st.session_state.user_coords = (
                        ip_data["latitude"],
                        ip_data["longitude"],
                    )
                    st.session_state.active_address = f"{ip_data.get('city', 'Centerville')}, {ip_data.get('region_code', 'OH')}"
                except Exception:
                    st.session_state.user_coords = (39.6284, -84.1594)
                    st.session_state.active_address = "Centerville, OH"

        # Enabled input with identical white font and black-line-free styling
        val = st.text_input(
            "Address",
            value=st.session_state.active_address,
            key="input_live_loc",
            label_visibility="collapsed",
        )
        if val != st.session_state.active_address:
            st.session_state.active_address = val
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
                st.session_state.active_address = typed_addr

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

    if st.button("👀 Skip Duel & Browse All Restaurants", use_container_width=True):
        st.session_state.pool = get_filtered_pool()
        st.session_state.screen = "list"
        st.rerun()

# ==========================================
# SCREEN 1B: Cuisine & Meal Preferences Grid
# ==========================================
elif st.session_state.screen == "cuisine_grid":
    render_standalone_home_button()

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

    # Interactive Grid Component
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
            transition: transform 0.08s ease, background-color 0.12s ease;
        }}
        .tile:active {{
            transform: scale(0.94);
        }}
        .state-0 {{
            background-color: #0284c7;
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

            function syncWithParent() {{
                const stateMap = {{}};
                items.forEach(i => stateMap[i.name] = i.state);
                const jsonStr = encodeURIComponent(JSON.stringify(stateMap));
                window.parent.history.replaceState(null, '', '?grid_data=' + jsonStr);
            }}

            function render() {{
                const container = document.getElementById('cuisine-grid');
                container.innerHTML = '';
                items.forEach(item => {{
                    const el = document.createElement('div');
                    const cssClass = item.state === 1 ? 'state-1' : (item.state === -1 ? 'state-neg1' : 'state-0');
                    el.className = 'tile ' + cssClass;
                    
                    let prefix = '';
                    if (item.state === 1) prefix = '✓ ';
                    if (item.state === -1) prefix = '✕ ';
                    el.innerText = prefix + item.name;

                    el.onclick = () => {{
                        if (item.state === 0) item.state = 1;
                        else if (item.state === 1) item.state = -1;
                        else item.state = 0;
                        render();
                        syncWithParent();
                    }};
                    container.appendChild(el);
                }});
            }}
            render();
        </script>
    </body>
    </html>
    """

    components.html(grid_component_html, height=395)

    st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)

    c_start, c_skip = st.columns([1.5, 1])
    with c_start:
        if st.button("⚔️ Duel Selected!", type="primary", use_container_width=True):
            success = start_duel_from_pool()
            if not success:
                st.error(
                    "Not enough open restaurants matched your selections within your drive time! Try increasing drive time or budget."
                )
            else:
                st.rerun()

    with c_skip:
        if st.button("Skip Grid ➡️ Show List", use_container_width=True):
            st.session_state.pool = get_filtered_pool()
            st.session_state.screen = "list"
            st.rerun()

# ==========================================
# SCREEN 2: Restaurant Showdowns
# ==========================================
elif st.session_state.screen == "duel":
    render_standalone_home_button()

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
# SCREEN 3: The Crowned Winner
# ==========================================
elif st.session_state.screen == "winner":
    render_standalone_home_button()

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

    # Multi-Location Options (If chain has multiple branches nearby)
    if winner.get("alt_locations"):
        with st.expander(
            f"📍 Other Nearby {winner['brand_name']} Locations ({len(winner['alt_locations'])})",
            expanded=False,
        ):
            for alt in winner["alt_locations"]:
                st.markdown(
                    f"**{alt['name']}** • 🚗 {alt['drive_time']} mins away"
                )
                st.caption(f"{alt['address']}")
                alt_nav_url = f"https://www.google.com/maps/dir/?api=1&destination={alt['lat']},{alt['lng']}"
                st.link_button(f"Navigate here", alt_nav_url)
                st.divider()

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
            st.info("No more alternatives found. Starting over!")
            st.session_state.screen = "setup"
            st.rerun()

# ==========================================
# SCREEN 4: Browse All Filtered Restaurants
# ==========================================
elif st.session_state.screen == "list":
    render_standalone_home_button()

    all_matches = st.session_state.pool
    st.markdown(
        f"<h2>🍽️ All Matching Restaurants ({len(all_matches)})</h2>",
        unsafe_allow_html=True,
    )

    if not all_matches:
        st.warning(
            "No restaurants matched your filters! Try widening your drive time or loosening restrictions."
        )
        if st.button("⬅️ Adjust Filters", use_container_width=True):
            st.session_state.screen = "cuisine_grid"
            st.rerun()
    else:
        # Sort Selector
        sort_choice = st.selectbox(
            "Sort by:",
            [
                "🚗 Shortest Drive Time",
                "⭐ Highest Rating",
                "💬 Most Reviews",
            ],
            label_visibility="collapsed",
        )
        if sort_choice == "🚗 Shortest Drive Time":
            all_matches.sort(key=lambda x: (x["drive_time"], -x["rating"]))
        elif sort_choice == "⭐ Highest Rating":
            all_matches.sort(key=lambda x: (-x["rating"], x["drive_time"]))
        else:
            all_matches.sort(key=lambda x: (-x["reviews"], -x["rating"]))

        for p in all_matches:
            with st.container():
                st.markdown(
                    f"""
                <div class="food-card">
                    <span class="badge badge-primary">{p['cuisine']}</span>
                    <span class="badge">{p['meal_type']}</span>
                    <span class="badge">{p['price']}</span>
                    <h3 style="margin-top: 6px; margin-bottom: 2px;">{p['name']}</h3>
                    <p style="color: #6b7280; font-size: 0.85rem; margin-bottom: 6px;">🚗 {p['drive_time']} mins away • ⭐ {p['rating']} ({p['reviews']} reviews)</p>
                    <p style="font-size: 0.9rem; color: #374151; margin-bottom: 6px;">{p['desc']}</p>
                    <p style="font-size: 0.8rem; color: #9ca3af; margin-bottom: 8px;">📍 {p['address']}</p>
                </div>
                """,
                    unsafe_allow_html=True,
                )
                col_l1, col_l2 = st.columns(2)
                with col_l1:
                    nav_url = f"https://www.google.com/maps/dir/?api=1&destination={p['lat']},{p['lng']}"
                    st.link_button(
                        "🚗 Directions", nav_url, use_container_width=True
                    )
                with col_l2:
                    if p.get("website"):
                        st.link_button(
                            "🌐 Menu", p["website"], use_container_width=True
                        )
                    else:
                        st.button(
                            "🌐 No Menu",
                            key=f"no_web_{p['place_id']}",
                            disabled=True,
                            use_container_width=True,
                        )
                st.write("")
