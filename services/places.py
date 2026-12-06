"""
Universal Restaurant Classifier & High-Speed Google Places Search.
Hybrid Engine: Instant Brand/Name Rules + Batch LLM Classification + Local Fallback.
Maps Breakfast & Brunch institutions (like The Blueberry Cafe), handles pan-Asian,
K-BBQ, and auto-sanitizes previously misclassified cache entries.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import math
import re
from collections import Counter
import requests
import streamlit as st
from services.classifier_store import get_override
from services.llm_classifier import load_llm_cache, batch_classify_with_llm
from services.routing import extract_core_brand_name

SEARCH_RADIUS_METERS = 40000.0
MAX_STRAIGHT_LINE_MILES = 26.0

# Natural, cuisine-specific fallback meal types
CUISINE_DEFAULT_MEALS = {
    "Mexican": ["Tacos & Burritos"],
    "Pizza": ["Pizza & Calzones"],
    "Italian": ["Pasta & Italian"],
    "Japanese": ["Sushi & Poke", "Noodles & Ramen"],
    "Chinese": ["Noodles & Ramen", "Curry & Rice"],
    "Thai": ["Noodles & Ramen", "Curry & Rice"],
    "Vietnamese": ["Noodles & Ramen", "Subs & Sandwiches"],
    "Asian": ["Sushi & Poke", "Noodles & Ramen", "Bowls & Salads"],
    "Korean": ["K-BBQ & Bulgogi", "Bowls & Salads"],
    "Indian": ["Curry & Rice"],
    "Mediterranean": ["Gyros & Shawarma", "Falafel & Hummus Bowls"],
    "Middle Eastern": ["Gyros & Shawarma", "Falafel & Hummus Bowls"],
    "Barbecue": ["BBQ & Smoked"],
    "Seafood": ["Seafood & Fish"],
    "Steak": ["Steak & Chops"],
    "Sandwiches": ["Subs & Sandwiches"],
    "Breakfast": ["Breakfast & Brunch"],
    "Cafe": ["Coffee & Smoothies", "Dessert & Bakery"],
    "Health-Conscious": ["Bowls & Salads", "Coffee & Smoothies"],
    "German/European": ["Sausages, Brats & Schnitzel", "Subs & Sandwiches"],
    "Latin American": ["Empanadas & Arepas", "Steak & Chops"],
    "African": ["Jollof & African Plates", "Curry & Rice"],
    "Caribbean": ["Jerk & Caribbean Stews", "Wings & Chicken"],
    "American": ["Burgers & Sliders", "Wings & Chicken"],
}

# Pre-compiled high-speed deterministic regexes
NAME_LITERAL_PATTERNS = [
    # Breakfast & Brunch (Includes Blueberry Cafe, Diners, Pancake Houses)
    (re.compile(r"\b(blueberry cafe|pancake|pancakes|waffle|waffles|breakfast|brunch|omelet|omelette|crepe|creperie|biscuit|biscuits|bagel|bagels|diner)\b", re.I), "Breakfast"),
    # Asian General & Pan-Asian (Catches "Sky Asian Cuisine", "Asian Grill", etc.)
    (re.compile(r"\b(asian cuisine|asian bistro|asian kitchen|asian grill|asian garden|asian palace|pan-asian|asian|boba|bubble tea)\b", re.I), "Asian"),
    # Asian Bowls & Korean
    (re.compile(r"\b(bibibop|bibimbap)\b", re.I), "Asian"),
    (re.compile(r"\b(kpot|k-pot|kbbq|k-bbq|korean bbq|korean|bulgogi)\b", re.I), "Korean"),
    # Japanese (Sushi, Ramen, Hibachi)
    (re.compile(r"\b(japanese|sushi|ramen|hibachi|teppanyaki|izakaya|yakitori|poke)\b", re.I), "Japanese"),
    # Chinese & East Asian Specialties
    (re.compile(r"\bkung fu noodle\b", re.I), "Chinese"),
    (re.compile(r"\bkung fu tea\b", re.I), "Cafe"),
    (re.compile(r"\bkung fu\b", re.I), "Chinese"),
    (re.compile(r"\b(chinese|dim sum|dumpling|dumplings|szechuan|cantonese|shanghai|hot pot|hotpot|peking)\b", re.I), "Chinese"),
    (re.compile(r"\b(thai|pad thai|siam|bangkok)\b", re.I), "Thai"),
    (re.compile(r"\b(vietnamese|pho\b|banh mi|saigon)\b", re.I), "Vietnamese"),
    # Mexican & Latin
    (re.compile(r"\b(mexican|taqueria|cantina)\b", re.I), "Mexican"),
    (re.compile(r"\b(arepa|empanada|churrascaria|latin)\b", re.I), "Latin American"),
    # Pizza & Italian
    (re.compile(r"\b(pizzeria|pizza|slice house)\b", re.I), "Pizza"),
    (re.compile(r"\b(italian|italiano|trattoria|ristorante)\b", re.I), "Italian"),
    # Middle Eastern & Mediterranean
    (re.compile(r"\b(mediterranean|greek|gyro|gyros|souvlaki)\b", re.I), "Mediterranean"),
    (re.compile(r"\b(middle eastern|halal|shawarma|kebab|kabob|falafel|plov|tashkent)\b", re.I), "Middle Eastern"),
    # Indian
    (re.compile(r"\b(indian|curry house|tandoori|masala|biryani)\b", re.I), "Indian"),
    # Smokehouse & Proteins
    (re.compile(r"\b(barbecue|barbeque|bbq|smokehouse|pitmaster)\b", re.I), "Barbecue"),
    (re.compile(r"\b(seafood|fish market|oyster bar|crab shack|catfish)\b", re.I), "Seafood"),
    (re.compile(r"\b(steakhouse|steak house|chophouse)\b", re.I), "Steak"),
    # Quick / Casual / Bakery
    (re.compile(r"\b(deli|sub shop|hoagie)\b", re.I), "Sandwiches"),
    (re.compile(r"\b(coffee|roasters|bakery|pastry|espresso)\b", re.I), "Cafe"),
    (re.compile(r"\b(biergarten|bavarian|schnitzel|bratwurst)\b", re.I), "German/European"),
    (re.compile(r"\b(ethiopian|jollof|african)\b", re.I), "African"),
    (re.compile(r"\b(jamaican|jerk chicken|caribbean)\b", re.I), "Caribbean"),
]

CANONICAL_BRAND_CUISINES = {
    # Breakfast Local & National
    "blueberry cafe": ("Breakfast", ["Breakfast & Brunch"]),
    "the blueberry cafe": ("Breakfast", ["Breakfast & Brunch"]),
    "first watch": ("Breakfast", ["Breakfast & Brunch"]),
    "waffle house": ("Breakfast", ["Breakfast & Brunch"]),
    "ihop": ("Breakfast", ["Breakfast & Brunch"]),
    "another broken egg": ("Breakfast", ["Breakfast & Brunch"]),
    "original pancake house": ("Breakfast", ["Breakfast & Brunch"]),
    # Asian Specialties
    "sky asian cuisine": ("Asian", ["Sushi & Poke", "Noodles & Ramen"]),
    "bibibop": ("Asian", ["Bowls & Salads", "Noodles & Ramen"]),
    "bibibop asian grill": ("Asian", ["Bowls & Salads", "Noodles & Ramen"]),
    "kpot": ("Korean", ["K-BBQ & Bulgogi", "Bowls & Salads"]),
    "k-pot": ("Korean", ["K-BBQ & Bulgogi", "Bowls & Salads"]),
    "kpot korean": ("Korean", ["K-BBQ & Bulgogi", "Bowls & Salads"]),
    "kung fu noodle": ("Chinese", ["Noodles & Ramen"]),
    "kung fu tea": ("Cafe", ["Coffee & Smoothies", "Dessert & Bakery"]),
    "panda express": ("Chinese", ["Noodles & Ramen", "Curry & Rice"]),
    # Mexican
    "taco bell": ("Mexican", ["Tacos & Burritos"]),
    "chipotle": ("Mexican", ["Tacos & Burritos", "Bowls & Salads"]),
    "qdoba": ("Mexican", ["Tacos & Burritos", "Bowls & Salads"]),
    # Pizza
    "domino's": ("Pizza", ["Pizza & Calzones"]),
    "pizza hut": ("Pizza", ["Pizza & Calzones", "Wings & Chicken"]),
    "little caesars": ("Pizza", ["Pizza & Calzones"]),
    "papa john's": ("Pizza", ["Pizza & Calzones"]),
    # Sandwiches
    "subway": ("Sandwiches", ["Subs & Sandwiches"]),
    "jersey mike's": ("Sandwiches", ["Subs & Sandwiches"]),
    "jimmy john's": ("Sandwiches", ["Subs & Sandwiches"]),
    "firehouse subs": ("Sandwiches", ["Subs & Sandwiches"]),
    "penn station": ("Sandwiches", ["Subs & Sandwiches"]),
    # Chicken / Wings (American)
    "buffalo wild wings": ("American", ["Wings & Chicken", "Burgers & Sliders"]),
    "wingstop": ("American", ["Wings & Chicken"]),
    "chick-fil-a": ("American", ["Tenders & Fried Chicken", "Burgers & Sliders"]),
    "popeyes": ("American", ["Tenders & Fried Chicken", "Wings & Chicken"]),
    "raising cane's": ("American", ["Tenders & Fried Chicken"]),
    # Burgers (American)
    "mcdonald's": ("American", ["Burgers & Sliders"]),
    "wendy's": ("American", ["Burgers & Sliders"]),
    "burger king": ("American", ["Burgers & Sliders"]),
    "five guys": ("American", ["Burgers & Sliders"]),
    "culver's": ("American", ["Burgers & Sliders"]),
    # Cafe
    "starbucks": ("Cafe", ["Coffee & Smoothies", "Dessert & Bakery"]),
    "dunkin'": ("Cafe", ["Coffee & Smoothies", "Dessert & Bakery"]),
    # Steak & Seafood
    "longhorn steakhouse": ("Steak", ["Steak & Chops"]),
    "outback steakhouse": ("Steak", ["Steak & Chops"]),
    "texas roadhouse": ("Steak", ["Steak & Chops"]),
    "red lobster": ("Seafood", ["Seafood & Fish"]),
    # Italian
    "olive garden": ("Italian", ["Pasta & Italian", "Bowls & Salads"]),
}

GOOGLE_TYPE_TO_CUISINE = {
    "breakfast_restaurant": "Breakfast",
    "brunch_restaurant": "Breakfast",
    "diner": "Breakfast",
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

# Pre-compiled dish regexes
RE_BREAKFAST = re.compile(r"\b(pancake|pancakes|waffle|waffles|omelet|omelets|french toast|hash browns|skillet|muffin|muffins|eggs benedict|crepe|crepes)\b", re.I)
RE_BOWLS = re.compile(r"\b(grain bowl|rice bowl|salad bowl|bibimbap|bibibop|poke bowl|acai bowl)\b", re.I)
RE_TACOS = re.compile(r"\b(taco|tacos|burrito|burritos|carnitas|fajita|fajitas|quesadilla|enchilada|enchiladas|birria|tortilla|tortillas|nacho|nachos|tamale|tamales|al pastor|asada|chimi)\b", re.I)
RE_NOODLES = re.compile(r"\b(ramen|pho|noodle|noodles|hand-pulled|hand pulled|pad thai|lo mein|chow mein|dan dan|udon|soba)\b", re.I)
RE_SUSHI = re.compile(r"\b(sushi|poke|sashimi|nigiri|maki)\b", re.I)
RE_SEAFOOD = re.compile(r"\b(fish|seafood|catfish|shrimp|crab|lobster|oysters|oyster|clam|cod|salmon|calamari)\b", re.I)
RE_PIZZA = re.compile(r"\b(pizza|pizzas|calzone|calzones)\b", re.I)
RE_PASTA = re.compile(r"\b(pasta|spaghetti|lasagna|fettuccine|ravioli|gnocchi|penne|ziti|tortellini)\b", re.I)
RE_WINGS = re.compile(r"\b(wing|wings|buffalo wings)\b", re.I)
RE_TENDERS = re.compile(r"\b(tender|tenders|fried chicken|chicken tenders)\b", re.I)
RE_SANDWICHES = re.compile(r"\b(sub|subs|hoagie|hoagies|cheesesteak|panini|sandwich|sandwiches)\b", re.I)
RE_BURGERS = re.compile(r"\b(burger|burgers|slider|sliders|cheeseburger)\b", re.I)
RE_STEAK = re.compile(r"\b(steak|steaks|ribeye|prime rib|sirloin|filet mignon|chops)\b", re.I)
RE_KBBQ = re.compile(r"\b(kpot|k-pot|bulgogi|kbbq|k-bbq|korean bbq|bibimbap|dolsot|galbi)\b", re.I)
RE_GYRO = re.compile(r"\b(gyro|gyros|shawarma|kebab|kabob|plov|shashlik)\b", re.I)
RE_FALAFEL = re.compile(r"\b(falafel|hummus|tzatziki|baba ganoush)\b", re.I)
RE_BBQ = re.compile(r"\b(brisket|pulled pork|smoked ribs|burnt ends|smokehouse)\b", re.I)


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
    clean = re.sub(r"[\(\[\{].*?[\)\]\}]", "", raw_name).strip()
    clean = re.sub(r"\b(#|no\.?|store|unit|suite)\s*[\w\d\-]+", "", clean, flags=re.IGNORECASE).strip()

    if formatted_address:
        addr_clean = re.sub(r"[^\w\s]", " ", formatted_address.lower())
        geo_tokens = {t for t in addr_clean.split() if len(t) >= 3 and not t.isdigit()}
        words = clean.split()
        while len(words) > 1 and words[-1].lower() in geo_tokens:
            words.pop()
        clean = " ".join(words).strip()

    return clean if clean else raw_name


def local_fallback_classify(name, primary_type, editorial_summary=""):
    """Instant local rules fallback if offline or LLM unavailable."""
    clean_name = name.lower().strip()

    # Check canonical chains
    for brand, (b_cuis, b_meals) in CANONICAL_BRAND_CUISINES.items():
        if brand in clean_name:
            return b_cuis, b_meals

    cuisine = None
    for pattern, cuis in NAME_LITERAL_PATTERNS:
        if pattern.search(clean_name):
            cuisine = cuis
            break

    if not cuisine:
        if primary_type in GOOGLE_TYPE_TO_CUISINE:
            cuisine = GOOGLE_TYPE_TO_CUISINE[primary_type]
        else:
            cuisine = "American"

    search_corpus = f"{name} {editorial_summary}"
    meals = set()

    if RE_BREAKFAST.search(search_corpus) or cuisine == "Breakfast":
        meals.add("Breakfast & Brunch")
    if RE_SUSHI.search(search_corpus) or cuisine == "Japanese":
        meals.add("Sushi & Poke")
    if RE_NOODLES.search(search_corpus) or cuisine in ["Chinese", "Japanese", "Thai", "Vietnamese", "Asian"]:
        meals.add("Noodles & Ramen")
    if RE_BOWLS.search(search_corpus) or cuisine in ["Asian", "Health-Conscious"]:
        meals.add("Bowls & Salads")
    if RE_KBBQ.search(search_corpus) or cuisine == "Korean":
        meals.add("K-BBQ & Bulgogi")
        meals.add("Bowls & Salads")
    if RE_TACOS.search(search_corpus) or cuisine == "Mexican":
        meals.add("Tacos & Burritos")
    if RE_PIZZA.search(search_corpus) or cuisine == "Pizza":
        meals.add("Pizza & Calzones")
    if RE_PASTA.search(search_corpus) or (cuisine == "Italian" and cuisine != "Pizza"):
        meals.add("Pasta & Italian")
    if RE_SEAFOOD.search(search_corpus) or cuisine == "Seafood":
        meals.add("Seafood & Fish")
    if RE_WINGS.search(search_corpus):
        meals.add("Wings & Chicken")
    if RE_TENDERS.search(search_corpus):
        meals.add("Tenders & Fried Chicken")
    if RE_SANDWICHES.search(search_corpus) or cuisine == "Sandwiches":
        meals.add("Subs & Sandwiches")
    if RE_BURGERS.search(search_corpus) or (cuisine == "American" and not meals):
        meals.add("Burgers & Sliders")
    if RE_STEAK.search(search_corpus) or cuisine == "Steak":
        meals.add("Steak & Chops")
    if RE_GYRO.search(search_corpus) or cuisine in ["Mediterranean", "Middle Eastern"]:
        meals.add("Gyros & Shawarma")
    if RE_FALAFEL.search(search_corpus):
        meals.add("Falafel & Hummus Bowls")
    if RE_BBQ.search(search_corpus) or cuisine == "Barbecue":
        meals.add("BBQ & Smoked")

    if not meals:
        meals = set(CUISINE_DEFAULT_MEALS.get(cuisine, ["Burgers & Sliders"]))

    return cuisine, sorted(list(meals))


def _fetch_single_query(api_key, query_text, lat, lng, query_intent=None):
    url = "https://places.googleapis.com/v1/places:searchText"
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

    consolidated_queries = [
        ("restaurants", None),
        ("bars grills pubs dining", "American"),
        ("pizza italian pasta trattoria", "Pizza"),
        ("tacos mexican cantina burritos", "Mexican"),
        ("sushi ramen asian thai chinese vietnamese korean noodles", "Asian"),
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
    pre_processed = []
    needs_llm_classification = []
    llm_cache = load_llm_cache()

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
        editorial_summary = p.get("editorialSummary", {}).get("text", "")
        addr = p.get("formattedAddress", "nearby")
        display_name = clean_display_brand_name(raw_display_name, formatted_address=addr)
        lower_name = display_name.lower()

        # 1. Check verified overrides
        override = get_override(place_id, display_name, address=addr)
        if override:
            cuis = override["cuisine"]
            meals = override.get("meal_types", [override.get("meal_type")])
            verified = True
        # 2. Check canonical chain brands
        elif any(b in lower_name for b in CANONICAL_BRAND_CUISINES):
            for b, (c, m) in CANONICAL_BRAND_CUISINES.items():
                if b in lower_name:
                    cuis, meals = c, m
                    break
            verified = False
        # 3. Check persistent LLM cache
        elif place_id in llm_cache:
            cuis = llm_cache[place_id]["cuisine"]
            meals = llm_cache[place_id]["meal_types"]

            # Auto-sanitize any past misclassifications in cache
            if "blueberry cafe" in lower_name:
                cuis = "Breakfast"
                meals = ["Breakfast & Brunch"]
                llm_cache[place_id] = {"cuisine": cuis, "meal_types": meals}
            elif "asian" in lower_name and cuis == "American":
                cuis = "Asian"
                llm_cache[place_id] = {"cuisine": cuis, "meal_types": meals}
            elif "bibibop" in lower_name:
                cuis = "Asian"
                meals = ["Bowls & Salads", "Noodles & Ramen"]
                llm_cache[place_id] = {"cuisine": cuis, "meal_types": meals}
            elif "kpot" in lower_name or "k-pot" in lower_name:
                cuis = "Korean"
                meals = ["K-BBQ & Bulgogi", "Bowls & Salads"]
                llm_cache[place_id] = {"cuisine": cuis, "meal_types": meals}
            elif "kung fu" in lower_name and cuis == "American":
                cuis, meals = "Chinese", ["Noodles & Ramen"]
                llm_cache[place_id] = {"cuisine": cuis, "meal_types": meals}
            elif cuis == "Mexican" and meals == ["Burgers & Sliders"]:
                meals = ["Tacos & Burritos"]
                llm_cache[place_id] = {"cuisine": cuis, "meal_types": meals}

            verified = False
        else:
            cuis, meals = None, None
            verified = False
            needs_llm_classification.append({
                "place_id": place_id,
                "name": display_name,
                "primary_type": primary_type,
                "editorial_summary": editorial_summary
            })

        pre_processed.append({
            "place": p,
            "place_id": place_id,
            "name": display_name,
            "cuisine": cuis,
            "meal_types": meals,
            "primary_type": primary_type,
            "editorial_summary": editorial_summary,
            "address": addr,
            "p_lat": p_lat,
            "p_lng": p_lng,
            "verified": verified
        })

    # Execute Batch LLM Classification on remaining unclassified spots
    if needs_llm_classification:
        llm_results = batch_classify_with_llm(needs_llm_classification, api_key=api_key)
        for item in pre_processed:
            if item["cuisine"] is None:
                p_id = item["place_id"]
                if p_id in llm_results:
                    item["cuisine"] = llm_results[p_id]["cuisine"]
                    item["meal_types"] = llm_results[p_id]["meal_types"]
                else:
                    c, m = local_fallback_classify(item["name"], item["primary_type"], item["editorial_summary"])
                    item["cuisine"] = c
                    item["meal_types"] = m

    all_restaurants = []
    for item in pre_processed:
        p = item["place"]
        price_lvl = p.get("priceLevel", "")
        service_type = determine_service_type(
            item["name"], item["primary_type"], p.get("types", []),
            p.get("delivery"), p.get("takeout"), p.get("dineIn")
        )
        rating = p.get("rating", 4.3)
        reviews_count = p.get("userRatingCount", 100)
        price = parse_price_level(price_lvl)

        all_restaurants.append({
            "place_id": item["place_id"],
            "name": item["name"],
            "cuisine": item["cuisine"],
            "meal_types": item["meal_types"],
            "meal_type": ", ".join(item["meal_types"][:2]),
            "primary_type": item["primary_type"],
            "types": p.get("types", []),
            "service_type": service_type,
            "price": price,
            "rating": rating,
            "reviews": reviews_count,
            "desc": item["editorial_summary"] or f"Local favorite serving signature {item['cuisine']} specialties.",
            "editorial_summary": item["editorial_summary"],
            "address": item["address"],
            "phone": "",
            "lat": item["p_lat"] if item["p_lat"] is not None else lat,
            "lng": item["p_lng"] if item["p_lng"] is not None else lng,
            "open_now": True,
            "dine_in": "Dine-in" in service_type,
            "verified": item["verified"],
        })

    return all_restaurants
