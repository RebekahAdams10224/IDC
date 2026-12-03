"""
Google Places API (v1 searchText) with multi-category parallel search,
strict distance bounding, multi-tag meal classification,
learned rules, and Human-in-the-Loop overrides.

Prioritizes Google API Verified Data & Editorial Summary FIRST.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import math
import time
import requests
import streamlit as st
from services.classifier_store import get_override, predict_from_learned_rules

# 45,000 meters (~28 miles) covers a 30-minute drive at highway speeds
SEARCH_RADIUS_METERS = 45000.0
MAX_STRAIGHT_LINE_MILES = 28.0


def haversine_miles(lat1, lon1, lat2, lon2):
    """Calculates straight-line distance in miles between two coordinates."""
    R = 3958.8
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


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

    fast_indicators = {
        "fast_food_restaurant",
        "meal_takeaway",
        "drive_through",
    }
    if primary_type in fast_indicators or types_set.intersection(fast_indicators):
        return "Fast Food / Quick Service"
    if dine_in:
        return "Dine-in"
    if takeout and not dine_in:
        return "Takeout / Quick Service"
    return "Dine-in"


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
    "thai_restaurant": "Thai",
    "vietnamese_restaurant": "Vietnamese",
    "indian_restaurant": "Indian",
    "mediterranean_restaurant": "Mediterranean",
    "greek_restaurant": "Mediterranean",
    "middle_eastern_restaurant": "Mediterranean",
    "lebanese_restaurant": "Mediterranean",
    "turkish_restaurant": "Mediterranean",
    "seafood_restaurant": "Seafood",
    "steak_house": "Steak",
    "barbecue_restaurant": "Barbecue",
    "american_restaurant": "American",
    "hamburger_restaurant": "American",
    "diner": "American",
    "breakfast_restaurant": "Breakfast",
    "brunch_restaurant": "Breakfast",
    "cafe": "Cafe",
    "coffee_shop": "Cafe",
    "bakery": "Cafe",
    "sandwich_shop": "Sandwiches",
    "fast_food_restaurant": "American",
    "brewery": "American",
    "pub": "American",
    "bar_and_grill": "American",
}

GOOGLE_TYPE_TO_MEAL = {
    "hamburger_restaurant": "Burgers & Sliders",
    "pizza_restaurant": "Pizza & Calzones",
    "sushi_restaurant": "Sushi & Poke",
    "ramen_restaurant": "Noodles & Ramen",
    "taco_restaurant": "Tacos & Burritos",
    "steak_house": "Steak & Chops",
    "seafood_restaurant": "Seafood & Fish",
    "sandwich_shop": "Subs & Sandwiches",
    "barbecue_restaurant": "BBQ & Smoked",
    "breakfast_restaurant": "Breakfast & Brunch",
    "brunch_restaurant": "Breakfast & Brunch",
    "diner": "Breakfast & Brunch",
    "bakery": "Dessert & Bakery",
    "coffee_shop": "Coffee & Smoothies",
    "cafe": "Coffee & Smoothies",
}


def classify_restaurant(name, primary_type, types, summary=""):
    """
    Classifies restaurant cuisine and meal types with a clear hierarchy:
    1. Google Verified Editorial Summary & API Types (Highest Authority)
    2. Learned Rules (from your calibration training)
    3. Restaurant Name Keywords
    4. Sensible Defaults
    """
    summary_lower = (summary or "").lower().strip()
    name_lower = name.lower().strip()
    types_list = [primary_type] + (types or [])
    types_clean = [t.lower() for t in types_list if t]

    cuisine = None
    meals = set()

    # =========================================================================
    # STEP 1: INFER FROM GOOGLE EDITORIAL SUMMARY FIRST (If Available)
    # =========================================================================
    if summary_lower and summary_lower != "nan":
        # A. Cuisines from Google Description
        if any(w in summary_lower for w in ["vietnamese", "pho", "banh mi"]):
            cuisine = "Vietnamese"
        elif any(w in summary_lower for w in ["thai", "pad thai", "curry puff", "bangkok"]):
            cuisine = "Thai"
        elif any(w in summary_lower for w in ["japanese", "sushi", "ramen", "teriyaki", "hibachi"]):
            cuisine = "Japanese"
        elif any(w in summary_lower for w in ["chinese", "dim sum", "dumpling", "szechuan", "cantonese"]):
            cuisine = "Chinese"
        elif any(w in summary_lower for w in ["indian", "tandoori", "tikka", "naan", "curry"]):
            cuisine = "Indian"
        elif any(w in summary_lower for w in ["mediterranean", "greek", "lebanese", "turkish", "falafel", "shawarma", "gyro"]):
            cuisine = "Mediterranean"
        elif any(w in summary_lower for w in ["mexican", "taco", "taqueria", "burrito", "fajita", "enchilada"]):
            cuisine = "Mexican"
        elif any(w in summary_lower for w in ["pizzeria", "wood-fired pizza", "thin-crust pizza", "deep-dish pizza", "pizza"]):
            cuisine = "Pizza"
        elif any(w in summary_lower for w in ["italian", "pasta", "trattoria", "risotto"]):
            cuisine = "Italian"
        elif any(w in summary_lower for w in ["barbecue", "bbq", "smokehouse", "smoked meats", "ribs", "brisket", "pulled pork"]):
            cuisine = "Barbecue"
        elif any(w in summary_lower for w in ["seafood", "fish & chips", "oysters", "crab", "lobster", "shrimp"]):
            cuisine = "Seafood"
        elif any(w in summary_lower for w in ["steakhouse", "chophouse", "prime rib", "steaks"]):
            cuisine = "Steak"
        elif any(w in summary_lower for w in ["salad", "organic", "grain bowls", "smoothies", "acai", "juice bar", "healthy"]):
            cuisine = "Health-Conscious"
        elif any(w in summary_lower for w in ["pancakes", "waffles", "omelets", "breakfast", "brunch"]):
            cuisine = "Breakfast"
        elif any(w in summary_lower for w in ["deli", "sandwiches", "paninis", "subs", "hoagies"]):
            cuisine = "Sandwiches"
        elif any(w in summary_lower for w in ["cafe", "coffee", "pastries", "espresso"]):
            cuisine = "Cafe"

        # B. Meal Types from Google Description
        if any(w in summary_lower for w in ["burger", "cheeseburger", "slider", "smashburger"]):
            meals.add("Burgers & Sliders")
        if any(w in summary_lower for w in ["wings", "chicken wings", "tenders", "fried chicken"]):
            meals.add("Wings & Chicken")
            if "tenders" in summary_lower or "fried chicken" in summary_lower:
                meals.add("Tenders & Fried Chicken")
        if any(w in summary_lower for w in ["pizza", "calzone", "flatbread"]):
            meals.add("Pizza & Calzones")
        if any(w in summary_lower for w in ["pasta", "spaghetti", "lasagna", "fettuccine", "ravioli", "gnocchi"]):
            meals.add("Pasta & Italian")
        if any(w in summary_lower for w in ["sushi", "poke", "sashimi", "nigiri", "rolls"]):
            meals.add("Sushi & Poke")
        if any(w in summary_lower for w in ["ramen", "noodle", "pho", "udon", "lo mein", "pad thai", "chow mein"]):
            meals.add("Noodles & Ramen")
        if any(w in summary_lower for w in ["taco", "burrito", "quesadilla", "fajita", "enchilada"]):
            meals.add("Tacos & Burritos")
        if any(w in summary_lower for w in ["gyro", "shawarma", "falafel", "kebab", "pita"]):
            meals.add("Gyros & Shawarma")
        if any(w in summary_lower for w in ["sub", "sandwich", "hoagie", "deli", "panini", "wrap"]):
            meals.add("Subs & Sandwiches")
        if any(w in summary_lower for w in ["bowl", "salad", "greens", "grain bowl"]):
            meals.add("Bowls & Salads")
        if any(w in summary_lower for w in ["bbq", "smoked", "brisket", "ribs", "pulled pork"]):
            meals.add("BBQ & Smoked")
        if any(w in summary_lower for w in ["steak", "prime rib", "chophouse", "filet"]):
            meals.add("Steak & Chops")
        if any(w in summary_lower for w in ["seafood", "fish", "shrimp", "crab", "oyster", "lobster", "salmon"]):
            meals.add("Seafood & Fish")
        if any(w in summary_lower for w in ["breakfast", "pancakes", "waffles", "eggs", "benedict", "brunch", "french toast"]):
            meals.add("Breakfast & Brunch")
        if any(w in summary_lower for w in ["curry", "tikka", "masala", "biryani", "fried rice"]):
            meals.add("Curry & Rice")
        if any(w in summary_lower for w in ["soup", "stew", "chowder", "chili"]):
            meals.add("Soups & Stews")
        if any(w in summary_lower for w in ["tapas", "appetizers", "small plates", "nachos", "pretzels"]):
            meals.add("Appetizers & Tapas")
        if any(w in summary_lower for w in ["pastries", "desserts", "bakery", "cookies", "cakes", "ice cream"]):
            meals.add("Dessert & Bakery")
        if any(w in summary_lower for w in ["coffee", "espresso", "smoothies", "juice", "lattes"]):
            meals.add("Coffee & Smoothies")

    # =========================================================================
    # STEP 2: INFER FROM GOOGLE PRIMARY & SECONDARY PLACE TYPES
    # =========================================================================
    if not cuisine:
        if primary_type in GOOGLE_TYPE_TO_CUISINE:
            cuisine = GOOGLE_TYPE_TO_CUISINE[primary_type]
        else:
            for t in types_clean:
                if t in GOOGLE_TYPE_TO_CUISINE:
                    cuisine = GOOGLE_TYPE_TO_CUISINE[t]
                    break

    # Add meal types derived from Google Place Types
    for t in types_clean:
        if t in GOOGLE_TYPE_TO_MEAL:
            meals.add(GOOGLE_TYPE_TO_MEAL[t])

    # =========================================================================
    # STEP 3: CHECK LEARNED MODEL RULES (From user trainer calibration)
    # =========================================================================
    learned_c, learned_m = predict_from_learned_rules(name, primary_type, types, summary)
    if not cuisine and learned_c:
        cuisine = learned_c
    if learned_m:
        meals.update(learned_m)

    # =========================================================================
    # STEP 4: RESTAURANT NAME KEYWORDS (When Google taxonomy was too generic)
    # =========================================================================
    if not cuisine or cuisine == "American":
        if any(w in name_lower for w in ["gyro", "gyros", "shawarma", "falafel", "kebab", "kabob", "pita", "hummus", "mediterranean", "greek", "lebanese", "turkish", "halal", "taziki", "naf naf", "al-madina"]):
            cuisine = "Mediterranean"
        elif any(w in name_lower for w in ["pho ", "pho,", "banh mi", "vietnamese", "saigon"]):
            cuisine = "Vietnamese"
        elif any(w in name_lower for w in ["pad thai", "thai", "curry puff", "bangkok"]):
            cuisine = "Thai"
        elif any(w in name_lower for w in ["sushi", "ramen", "teriyaki", "hibachi", "poke bowl"]):
            cuisine = "Japanese"
        elif any(w in name_lower for w in ["dim sum", "dumpling", "wok", "szechuan", "mandarin", "cantonese"]):
            cuisine = "Chinese"
        elif any(w in name_lower for w in ["curry", "tandoori", "tikka", "naan", "biryani"]):
            cuisine = "Indian"
        elif any(w in name_lower for w in ["taco", "taqueria", "burrito", "enchilada", "cantina", "quesadilla", "fajita", "chipotle", "qdoba"]):
            cuisine = "Mexican"
        elif any(w in name_lower for w in ["pizza", "pizzeria", "calzone", "marion's", "cassano's", "donatos"]):
            cuisine = "Pizza"
        elif any(w in name_lower for w in ["pasta", "trattoria", "ristorante", "italian"]):
            cuisine = "Italian"
        elif any(w in name_lower for w in ["bbq", "barbecue", "smokehouse", "ribs", "brisket", "city barbecue"]):
            cuisine = "Barbecue"
        elif any(w in name_lower for w in ["subway", "jersey mike", "jimmy john", "firehouse sub", "penn station", "deli", "sandwich", "panini"]):
            cuisine = "Sandwiches"
        elif any(w in name_lower for w in ["better blend", "currito", "clean eatz", "corelife", "bibibop", "tropical smoothie", "smoothie king", "playa bowls", "acai", "vitality bowls", "sweetgreen"]):
            cuisine = "Health-Conscious"
        elif any(w in name_lower for w in ["seafood", "crab", "oyster", "lobster", "fish & chips", "shrimp"]):
            cuisine = "Seafood"
        elif any(w in name_lower for w in ["steakhouse", "prime rib", "chophouse", "steak"]):
            cuisine = "Steak"
        elif any(w in name_lower for w in ["pancake", "waffle", "crepe", "omelet", "bagel", "first watch", "waffle house"]):
            cuisine = "Breakfast"
        elif any(w in name_lower for w in ["cafe", "coffee", "roasters", "espresso", "bakery"]):
            cuisine = "Cafe"

    # Name-based meal cues
    if any(w in name_lower for w in ["burger", "smashburger", "slider", "cheeseburger"]):
        meals.add("Burgers & Sliders")
    if any(w in name_lower for w in ["wings", "wing", "buffalo wild", "wingstop", "roosters", "fricker"]):
        meals.add("Wings & Chicken")
    if any(w in name_lower for w in ["tenders", "fried chicken", "raising cane", "popeyes", "kfc", "chick-fil-a"]):
        meals.add("Tenders & Fried Chicken")
    if any(w in name_lower for w in ["pizza", "pizzeria", "calzone", "slice"]):
        meals.add("Pizza & Calzones")
    if any(w in name_lower for w in ["sushi", "poke", "sashimi"]):
        meals.add("Sushi & Poke")
    if any(w in name_lower for w in ["ramen", "noodle", "pho", "udon"]):
        meals.add("Noodles & Ramen")
    if any(w in name_lower for w in ["taco", "burrito", "taqueria"]):
        meals.add("Tacos & Burritos")
    if any(w in name_lower for w in ["gyro", "shawarma", "falafel"]):
        meals.add("Gyros & Shawarma")
    if any(w in name_lower for w in ["sub", "sandwich", "deli", "subs"]):
        meals.add("Subs & Sandwiches")
    if any(w in name_lower for w in ["bbq", "barbecue", "smokehouse"]):
        meals.add("BBQ & Smoked")
    if any(w in name_lower for w in ["steak", "steakhouse", "chophouse"]):
        meals.add("Steak & Chops")
    if any(w in name_lower for w in ["seafood", "fish", "shrimp", "oyster"]):
        meals.add("Seafood & Fish")

    # =========================================================================
    # STEP 5: DEFAULTS FALLBACK
    # =========================================================================
    if not cuisine:
        cuisine = "American"

    if not meals:
        cuisine_to_defaults = {
            "Pizza": ["Pizza & Calzones"],
            "Italian": ["Pasta & Italian", "Pizza & Calzones"],
            "Mexican": ["Tacos & Burritos"],
            "Japanese": ["Sushi & Poke", "Noodles & Ramen"],
            "Chinese": ["Noodles & Ramen", "Curry & Rice"],
            "Thai": ["Noodles & Ramen", "Curry & Rice"],
            "Vietnamese": ["Noodles & Ramen", "Subs & Sandwiches"],
            "Asian": ["Noodles & Ramen", "Curry & Rice"],
            "Mediterranean": ["Gyros & Shawarma", "Bowls & Salads"],
            "Barbecue": ["BBQ & Smoked", "Burgers & Sliders"],
            "Sandwiches": ["Subs & Sandwiches", "Soups & Stews"],
            "Health-Conscious": ["Bowls & Salads", "Coffee & Smoothies"],
            "Steak": ["Steak & Chops", "Burgers & Sliders"],
            "Seafood": ["Seafood & Fish"],
            "Breakfast": ["Breakfast & Brunch", "Coffee & Smoothies"],
            "American": ["Burgers & Sliders", "Wings & Chicken", "Appetizers & Tapas"],
            "Cafe": ["Subs & Sandwiches", "Coffee & Smoothies", "Dessert & Bakery"],
            "Indian": ["Curry & Rice"],
        }
        meals = set(cuisine_to_defaults.get(cuisine, ["Burgers & Sliders"]))

    return cuisine, sorted(list(meals))


def generate_smart_description(name, cuisine, service_type, rating, reviews, editorial_summary):
    if editorial_summary and str(editorial_summary).strip() and str(editorial_summary).strip().lower() != "nan":
        return editorial_summary.strip()

    if rating >= 4.6 and reviews >= 300:
        vibe = "Highly-rated neighborhood staple beloved by locals"
    elif rating >= 4.5:
        vibe = "Acclaimed local gem known for standout quality and flavor"
    elif "Fast Food" in service_type or "Quick" in service_type:
        vibe = "Popular fast-casual spot perfect for a quick, satisfying bite"
    elif "Food Truck" in service_type:
        vibe = "Crowd-favorite mobile kitchen serving hot, fresh street eats"
    else:
        vibe = "Comfortable, welcoming gathering spot"

    specialties = {
        "Indian": "featuring aromatic curries, clay-oven tandoori classics, and freshly baked naan.",
        "Asian": "serving up bold wok specialties, traditional noodle dishes, and fresh regional plates.",
        "Chinese": "known for comforting wok-fired favorites, dumplings, and savory chef specials.",
        "Japanese": "specializing in fresh sushi, rich brothy ramen, and grilled teppanyaki dishes.",
        "Thai": "turning out vibrant stir-fries, coconut curries, and authentic pad Thai.",
        "Vietnamese": "famous for fragrant pho noodle soups, crispy spring rolls, and banh mi.",
        "Mexican": "serving sizzled fajitas, street-style tacos, and house-made salsas.",
        "Mediterranean": "offering rotisserie shawarma, crisp falafel, gyro platters, and warm pita.",
        "Pizza": "firing up crispy thin-crust and hand-tossed specialty pies with premium toppings.",
        "Italian": "crafting house-made pasta sauces, baked entrees, and rustic Italian favorites.",
        "Barbecue": "slow-smoking tender ribs, pulled pork, and hearty homemade barbecue sides.",
        "Health-Conscious": "crafting nutrient-dense grain bowls, customized organic salads, and fresh juices.",
        "Sandwiches": "layering fresh deli cold cuts, toasted subs, and artisan signature wraps.",
        "American": "serving classic comfort favorites, crafted burgers, and familiar draft pairings.",
        "Breakfast": "cooking up fluffy golden pancakes, egg skillets, and breakfast classics all morning.",
        "Seafood": "serving fresh regional catches, crispy fried baskets, and savory seafood classics.",
        "Steak": "grilling hand-cut premium steaks, prime rib, and hearty steakhouse sides.",
        "Cafe": "brewing specialty coffee drinks alongside fresh pastries and light cafe bites.",
    }

    specialty_text = specialties.get(
        cuisine,
        f"serving signature {cuisine} specialties and delicious neighborhood favorites."
    )
    return f"{vibe} {specialty_text}"


def _fetch_single_query(api_key, query_text, lat, lng):
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.id,places.displayName,places.formattedAddress,places.rating,"
            "places.userRatingCount,places.primaryType,places.types,places.editorialSummary,"
            "places.location,places.dineIn,places.takeout,places.delivery,places.businessStatus,"
            "places.priceLevel,nextPageToken"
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

    collected = []
    page = 0

    while payload and page < 2:
        page += 1
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=8)
            if resp.status_code != 200:
                break
            data = resp.json()
            places = data.get("places", [])
            collected.extend(places)

            next_token = data.get("nextPageToken")
            if next_token and page < 2:
                payload["pageToken"] = next_token
                time.sleep(1.2)
            else:
                break
        except Exception as e:
            print(f"Error fetching {query_text}: {e}")
            break

    return collected


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_places_cached(api_key, lat, lng, location_name=""):
    if not api_key:
        return []

    queries = [
        "restaurant",
        "dining",
        "bar and grill tavern pub",
        "breakfast brunch cafe diner",
        "fast food takeout",
        "pizza pizzeria",
        "mexican tacos cantina",
        "asian sushi ramen thai chinese vietnamese",
        "mediterranean gyro shawarma greek",
        "indian curry",
        "bbq barbecue smokehouse",
        "seafood steakhouse",
        "sub deli sandwiches",
        "smoothies bowls salads healthy",
    ]

    raw_places = []

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [
            executor.submit(_fetch_single_query, api_key, q, lat, lng)
            for q in queries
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
        if p.get("businessStatus") in [
            "CLOSED_PERMANENTLY",
            "CLOSED_TEMPORARILY",
        ]:
            continue

        loc = p.get("location", {})
        p_lat = loc.get("latitude")
        p_lng = loc.get("longitude")

        # Distance clamp
        if p_lat is not None and p_lng is not None:
            dist = haversine_miles(lat, lng, p_lat, p_lng)
            if dist > MAX_STRAIGHT_LINE_MILES:
                continue

        seen_place_ids.add(place_id)
        display_name = p.get("displayName", {}).get("text", "Unknown")
        primary_type = p.get("primaryType", "")
        types = p.get("types", [])
        editorial_summary = p.get("editorialSummary", {}).get("text", "")
        price_lvl = p.get("priceLevel", "")

        override = get_override(place_id, display_name)
        if override:
            cuisine = override["cuisine"]
            meal_types = override.get("meal_types", [override.get("meal_type")])
            is_verified = True
        else:
            # Passes Google's official editorialSummary and Types FIRST
            cuisine, meal_types = classify_restaurant(
                display_name, primary_type, types, editorial_summary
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
        reviews = p.get("userRatingCount", 100)
        price = parse_price_level(price_lvl)

        desc = generate_smart_description(
            display_name,
            cuisine,
            service_type,
            rating,
            reviews,
            editorial_summary,
        )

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
            "reviews": reviews,
            "desc": desc,
            "address": p.get("formattedAddress", loc_str),
            "phone": "",
            "lat": p_lat if p_lat is not None else lat,
            "lng": p_lng if p_lng is not None else lng,
            "open_now": True,
            "dine_in": "Dine-in" in service_type,
            "verified": is_verified,
        })

    return all_restaurants
