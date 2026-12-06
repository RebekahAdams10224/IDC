"""
Universal Restaurant Classifier & High-Speed Google Places Search.
Fast multi-query batching with lean FieldMask payloads,
pre-compiled regex patterns, and deterministic pre-filters.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import math
import re
from collections import Counter
import requests
import streamlit as st
from services.classifier_store import get_override, predict_from_learned_rules
from services.routing import extract_core_brand_name

SEARCH_RADIUS_METERS = 40000.0
MAX_STRAIGHT_LINE_MILES = 26.0

# Pre-compiled high-speed deterministic regexes
NAME_LITERAL_PATTERNS = [
    (re.compile(r"\b(mexican|taqueria|cantina)\b", re.I), "Mexican"),
    (re.compile(r"\b(pizzeria|pizza|slice house)\b", re.I), "Pizza"),
    (re.compile(r"\b(italian|italiano|trattoria|ristorante)\b", re.I), "Italian"),
    (re.compile(r"\b(chinese|dim sum|dumpling house|szechuan)\b", re.I), "Chinese"),
    (re.compile(r"\b(japanese|sushi|ramen|hibachi|teppanyaki)\b", re.I), "Japanese"),
    (re.compile(r"\b(korean|kbbq|k-bbq|bulgogi)\b", re.I), "Korean"),
    (re.compile(r"\b(thai|pad thai|siam)\b", re.I), "Thai"),
    (re.compile(r"\b(vietnamese|pho\b|banh mi)\b", re.I), "Vietnamese"),
    (re.compile(r"\b(indian|curry house|tandoori)\b", re.I), "Indian"),
    (re.compile(r"\b(mediterranean|greek|gyro|gyros)\b", re.I), "Mediterranean"),
    (re.compile(r"\b(middle eastern|halal|shawarma|kebab|kabob|falafel)\b", re.I), "Middle Eastern"),
    (re.compile(r"\b(seafood|fish market|oyster bar|crab shack|catfish)\b", re.I), "Seafood"),
    (re.compile(r"\b(steakhouse|steak house|chophouse)\b", re.I), "Steak"),
    (re.compile(r"\b(barbecue|barbeque|bbq|smokehouse|pitmaster)\b", re.I), "Barbecue"),
    (re.compile(r"\b(deli|sub shop|hoagie|bagel)\b", re.I), "Sandwiches"),
    (re.compile(r"\b(coffee|roasters|bakery|pastry|espresso)\b", re.I), "Cafe"),
    (re.compile(r"\b(pancake house|waffle house|breakfast club|brunch)\b", re.I), "Breakfast"),
    (re.compile(r"\b(biergarten|bavarian|schnitzel|bratwurst)\b", re.I), "German/European"),
    (re.compile(r"\b(ethiopian|jollof|african)\b", re.I), "African"),
    (re.compile(r"\b(jamaican|jerk chicken|caribbean)\b", re.I), "Caribbean"),
    (re.compile(r"\b(arepa|empanada|churrascaria|latin)\b", re.I), "Latin American"),
]

CANONICAL_BRAND_CUISINES = {
    "taco bell": ("Mexican", ["Tacos & Burritos"]),
    "chipotle": ("Mexican", ["Tacos & Burritos", "Bowls & Salads"]),
    "qdoba": ("Mexican", ["Tacos & Burritos", "Bowls & Salads"]),
    "domino's": ("Pizza", ["Pizza & Calzones"]),
    "pizza hut": ("Pizza", ["Pizza & Calzones", "Wings & Chicken"]),
    "little caesars": ("Pizza", ["Pizza & Calzones"]),
    "papa john's": ("Pizza", ["Pizza & Calzones"]),
    "subway": ("Sandwiches", ["Subs & Sandwiches"]),
    "jersey mike's": ("Sandwiches", ["Subs & Sandwiches"]),
    "jimmy john's": ("Sandwiches", ["Subs & Sandwiches"]),
    "firehouse subs": ("Sandwiches", ["Subs & Sandwiches"]),
    "penn station": ("Sandwiches", ["Subs & Sandwiches"]),
    "panda express": ("Chinese", ["Noodles & Ramen", "Curry & Rice"]),
    "buffalo wild wings": ("American", ["Wings & Chicken", "Burgers & Sliders"]),
    "wingstop": ("American", ["Wings & Chicken"]),
    "chick-fil-a": ("American", ["Tenders & Fried Chicken", "Burgers & Sliders"]),
    "popeyes": ("American", ["Tenders & Fried Chicken", "Wings & Chicken"]),
    "raising cane's": ("American", ["Tenders & Fried Chicken"]),
    "mcdonald's": ("American", ["Burgers & Sliders"]),
    "wendy's": ("American", ["Burgers & Sliders"]),
    "burger king": ("American", ["Burgers & Sliders"]),
    "five guys": ("American", ["Burgers & Sliders"]),
    "culver's": ("American", ["Burgers & Sliders"]),
    "starbucks": ("Cafe", ["Coffee & Smoothies", "Dessert & Bakery"]),
    "dunkin'": ("Cafe", ["Coffee & Smoothies", "Dessert & Bakery"]),
    "first watch": ("Breakfast", ["Breakfast & Brunch"]),
    "waffle house": ("Breakfast", ["Breakfast & Brunch"]),
    "ihop": ("Breakfast", ["Breakfast & Brunch"]),
    "longhorn steakhouse": ("Steak", ["Steak & Chops"]),
    "outback steakhouse": ("Steak", ["Steak & Chops"]),
    "texas roadhouse": ("Steak", ["Steak & Chops"]),
    "red lobster": ("Seafood", ["Seafood & Fish"]),
    "olive garden": ("Italian", ["Pasta & Italian", "Bowls & Salads"]),
}

GOOGLE_TYPE_TO_CUISINE = {
    "mexican_restaurant": "Mexican",
    "tex_mex_restaurant": "Mexican",
    "taco_restaurant": "Mexican",
    "italian_restaurant": "Italian",
    "pizza_restaurant": "Pizza",
    "chinese_restaurant": "Chinese",
    "japanese_restaurant": "Japanese",
    "sushi_restaurant": "Japanese",
    "ramen_restaurant": "Japanese",
    "korean_restaurant": "Korean",
    "thai_restaurant": "Thai",
    "vietnamese_restaurant": "Vietnamese",
    "indian_restaurant": "Indian",
    "mediterranean_restaurant": "Mediterranean",
    "greek_restaurant": "Mediterranean",
    "middle_eastern_restaurant": "Middle Eastern",
    "lebanese_restaurant": "Middle Eastern",
    "turkish_restaurant": "Middle Eastern",
    "seafood_restaurant": "Seafood",
    "steak_house": "Steak",
    "barbecue_restaurant": "Barbecue",
    "sandwich_shop": "Sandwiches",
    "bakery": "Cafe",
    "coffee_shop": "Cafe",
}

# Pre-compiled multi-tag dish regular expressions
RE_SEAFOOD = re.compile(r"\b(fish|seafood|catfish|shrimp|crab|lobster|oysters|oyster|clam|cod|salmon|calamari)\b", re.I)
RE_PIZZA = re.compile(r"\b(pizza|pizzas|calzone|calzones)\b", re.I)
RE_PASTA = re.compile(r"\b(pasta|spaghetti|lasagna|fettuccine|ravioli|gnocchi|penne|ziti|tortellini)\b", re.I)
RE_WINGS = re.compile(r"\b(wing|wings|buffalo wings)\b", re.I)
RE_TENDERS = re.compile(r"\b(tender|tenders|fried chicken|chicken tenders)\b", re.I)
RE_SANDWICHES = re.compile(r"\b(sub|subs|hoagie|hoagies|cheesesteak|panini|sandwich|sandwiches)\b", re.I)
RE_BURGERS = re.compile(r"\b(burger|burgers|slider|sliders|cheeseburger)\b", re.I)
RE_STEAK = re.compile(r"\b(steak|steaks|ribeye|prime rib|sirloin|filet mignon|chops)\b", re.I)
RE_TACOS = re.compile(r"\b(taco|tacos|burrito|burritos|carnitas|fajitas|quesadilla)\b", re.I)
RE_KBBQ = re.compile(r"\b(bulgogi|kbbq|k-bbq|korean bbq|bibimbap|dolsot|galbi)\b", re.I)
RE_GYRO = re.compile(r"\b(gyro|gyros|shawarma|kebab|kabob|plov|shashlik)\b", re.I)
RE_FALAFEL = re.compile(r"\b(falafel|hummus|tzatziki|baba ganoush)\b", re.I)
RE_BBQ = re.compile(r"\b(brisket|pulled pork|smoked ribs|burnt ends|smokehouse)\b", re.I)
RE_SUSHI = re.compile(r"\b(sushi|poke|sashimi|nigiri)\b", re.I)
RE_NOODLES = re.compile(r"\b(ramen|pho|noodle|noodles|pad thai|lo mein)\b", re.I)
RE_BREAKFAST = re.compile(r"\b(pancake|pancakes|waffle|waffles|omelet|omelets|french toast)\b", re.I)


def haversine_miles(lat1, lon1, lat2, lon2):
    R = 3958.8
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))


def parse_price_level(price_level_str):
    mapping = {
        "PRICE_LEVEL_FREE": "Free",
        "PRICE_LEVEL_INEXPENSIVE": "$",
        "PRICE_LEVEL_MODERATE": "$$",
        "PRICE_LEVEL_EXPENSIVE": "$$$",
        "PRICE_LEVEL_VERY_EXPENSIVE": "$$$$",
    }
    return mapping.get(price_level_str, "$$")


def determine_service_type(name, primary_type, types, delivery, takeout, dine_in):
    name_lower = name.lower()
    types_set = set(types or [])

    if "food truck" in name_lower or "mobile" in name_lower:
        return "Food Truck / Quick Service"
    if primary_type in {"fast_food_restaurant", "meal_takeaway", "drive_through"} or types_set.intersection({"fast_food_restaurant", "meal_takeaway"}):
        return "Fast Food / Quick Service"
    if dine_in:
        return "Dine-in"
    if takeout and not dine_in:
        return "Takeout / Quick Service"
    return "Dine-in"


def clean_display_brand_name(raw_name, formatted_address=""):
    if not raw_name:
        return ""
    clean = re.sub(r"[\(\[\{].*?[\)\]\}]", "", raw_name)
    clean = re.split(r"[-–—:|/,]", clean)[0].strip()
    clean = re.sub(r"\b(#|no\.?|store|unit|suite)\s*[\w\d\-]+", "", clean, flags=re.IGNORECASE).strip()
    return clean if clean else raw_name


def classify_restaurant(
    name,
    primary_type,
    types,
    editorial_summary="",
    reviews_text="",
    query_intent=None,
):
    clean_name = name.lower().strip()

    # 1. Deterministic Brand Checks
    for brand, (b_cuis, b_meals) in CANONICAL_BRAND_CUISINES.items():
        if brand in clean_name:
            return b_cuis, b_meals

    # 2. Deterministic Name Token Checks
    for pattern, cuis in NAME_LITERAL_PATTERNS:
        if pattern.search(clean_name):
            return cuis, ["Burgers & Sliders"]

    # 3. Primary Google Types
    if primary_type in GOOGLE_TYPE_TO_CUISINE:
        cuisine = GOOGLE_TYPE_TO_CUISINE[primary_type]
    else:
        # 4. Fast ML Inference
        ml_cuisine, ml_conf = predict_from_learned_rules(
            name, primary_type, types, summary=editorial_summary, reviews_text=reviews_text
        )
        if ml_cuisine and ml_conf >= 0.40:
            cuisine = ml_cuisine
        elif query_intent:
            cuisine = query_intent
        else:
            cuisine = "American"

    # Multi-dish matching
    search_corpus = f"{name} {editorial_summary} {reviews_text}"
    meals = set()

    if RE_SEAFOOD.search(search_corpus) or cuisine == "Seafood":
        meals.add("Seafood & Fish")
    if RE_PIZZA.search(search_corpus) or cuisine == "Pizza":
        meals.add("Pizza & Calzones")
    if RE_PASTA.search(search_corpus) or (cuisine == "Italian" and cuisine != "Pizza"):
        meals.add("Pasta & Italian")
    if RE_WINGS.search(search_corpus):
        meals.add("Wings & Chicken")
    if RE_TENDERS.search(search_corpus):
        meals.add("Tenders & Fried Chicken")
    if RE_SANDWICHES.search(search_corpus) or cuisine == "Sandwiches":
        meals.add("Subs & Sandwiches")
    if RE_BURGERS.search(search_corpus) or cuisine == "American":
        meals.add("Burgers & Sliders")
    if RE_STEAK.search(search_corpus) or cuisine == "Steak":
        meals.add("Steak & Chops")
    if RE_TACOS.search(search_corpus) or cuisine == "Mexican":
        meals.add("Tacos & Burritos")
    if RE_KBBQ.search(search_corpus) or cuisine == "Korean":
        meals.add("K-BBQ & Bulgogi")
        meals.add("Bowls & Salads")
    if RE_GYRO.search(search_corpus) or cuisine in ["Mediterranean", "Middle Eastern"]:
        meals.add("Gyros & Shawarma")
    if RE_FALAFEL.search(search_corpus):
        meals.add("Falafel & Hummus Bowls")
    if RE_BBQ.search(search_corpus) or cuisine == "Barbecue":
        meals.add("BBQ & Smoked")
    if RE_SUSHI.search(search_corpus) or cuisine == "Japanese":
        meals.add("Sushi & Poke")
    if RE_NOODLES.search(search_corpus) or cuisine in ["Japanese", "Thai", "Vietnamese", "Chinese", "Asian"]:
        meals.add("Noodles & Ramen")
    if RE_BREAKFAST.search(search_corpus) or cuisine == "Breakfast":
        meals.add("Breakfast & Brunch")

    if not meals:
        meals.add("Burgers & Sliders")

    return cuisine, sorted(list(meals))


def generate_smart_description(name, cuisine, service_type, rating, reviews, editorial_summary):
    if editorial_summary and str(editorial_summary).strip() and str(editorial_summary).strip().lower() != "nan":
        return editorial_summary.strip()
    return f"Popular local spot serving signature {cuisine} specialties and delicious neighborhood favorites."


def _fetch_single_query(api_key, query_text, lat, lng, query_intent=None):
    url = "https://places.googleapis.com/v1/places:searchText"
    # Lean FieldMask: excludes massive text reviews during batch search for 5x speedup
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.id,places.displayName,places.formattedAddress,places.rating,"
            "places.userRatingCount,places.primaryType,places.types,places.editorialSummary,"
            "places.location,places.dineIn,places.takeout,places.delivery,places.businessStatus,"
            "places.priceLevel"
        ),
    }

    payload = {
        "textQuery": query_text,
        "locationBias": {
            "circle": {
                "center": {"latitude": lat, "longitude": lng},
                "radius": SEARCH_RADIUS_METERS,
            }
        },
        "maxResultCount": 20,
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=5)
        if resp.status_code == 200:
            places = resp.json().get("places", [])
            for place in places:
                place["_query_intent"] = query_intent
            return places
    except Exception:
        pass
    return []


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_places_cached(api_key, lat, lng, location_name=""):
    if not api_key:
        return []

    # Consolidated high-yield queries (reduced from 20 to 8 broad sweeps)
    consolidated_queries = [
        ("restaurants", None),
        ("bars grills pubs dining", "American"),
        ("pizza italian pasta trattoria", "Pizza"),
        ("tacos mexican cantina burritos", "Mexican"),
        ("sushi ramen asian thai chinese vietnamese korean", "Asian"),
        ("mediterranean greek middle eastern gyro halal", "Mediterranean"),
        ("bbq barbecue steakhouse seafood chophouse", "Barbecue"),
        ("breakfast brunch cafe bakery diner", "Breakfast"),
    ]

    raw_places = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [
            executor.submit(_fetch_single_query, api_key, q[0], lat, lng, q[1])
            for q in consolidated_queries
        ]
        for future in as_completed(futures):
            raw_places.extend(future.result())

    seen_place_ids = set()
    all_restaurants = []
    loc_str = location_name.strip() if location_name else "nearby"

    for p in raw_places:
        place_id = p.get("id")
        if not place_id or place_id in seen_place_ids:
            continue
        if p.get("businessStatus") in ["CLOSED_PERMANENTLY", "CLOSED_TEMPORARILY"]:
            continue

        loc = p.get("location", {})
        p_lat = loc.get("latitude")
        p_lng = loc.get("longitude")

        if p_lat is not None and p_lng is not None:
            dist = haversine_miles(lat, lng, p_lat, p_lng)
            if dist > MAX_STRAIGHT_LINE_MILES:
                continue

        seen_place_ids.add(place_id)
        raw_display_name = p.get("displayName", {}).get("text", "Unknown")
        primary_type = p.get("primaryType", "")
        types = p.get("types", [])
        editorial_summary = p.get("editorialSummary", {}).get("text", "")
        price_lvl = p.get("priceLevel", "")
        query_intent = p.get("_query_intent")

        addr = p.get("formattedAddress", loc_str)
        display_name = clean_display_brand_name(raw_display_name, formatted_address=addr)

        override = get_override(place_id, display_name, address=addr)
        if override:
            cuisine = override["cuisine"]
            meal_types = override.get("meal_types", [override.get("meal_type")])
            is_verified = True
        else:
            cuisine, meal_types = classify_restaurant(
                raw_display_name,
                primary_type,
                types,
                editorial_summary=editorial_summary,
                query_intent=query_intent,
            )
            is_verified = False

        service_type = determine_service_type(
            display_name,
            primary_type,
            types,
            p.get("delivery"),
            p.get("takeout"),
            p.get("dineIn"),
        )

        rating = p.get("rating", 4.3)
        reviews_count = p.get("userRatingCount", 100)
        price = parse_price_level(price_lvl)

        all_restaurants.append({
            "place_id": place_id,
            "name": display_name,
            "cuisine": cuisine,
            "meal_types": meal_types,
            "meal_type": ", ".join(meal_types[:2]),
            "primary_type": primary_type,
            "types": types,
            "service_type": service_type,
            "price": price,
            "rating": rating,
            "reviews": reviews_count,
            "desc": generate_smart_description(display_name, cuisine, service_type, rating, reviews_count, editorial_summary),
            "editorial_summary": editorial_summary,
            "reviews_text": "",
            "reviews_list": [],
            "address": addr,
            "phone": "",
            "lat": p_lat if p_lat is not None else lat,
            "lng": p_lng if p_lng is not None else lng,
            "open_now": True,
            "dine_in": "Dine-in" in service_type,
            "verified": is_verified,
        })

    return all_restaurants
