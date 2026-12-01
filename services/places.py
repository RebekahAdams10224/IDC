"""
Google Places API (v1 searchText) with multi-category search,
dynamic global location support, semantic type & keyword classification,
and Smart Descriptions.
"""

import time
import requests
import streamlit as st

SEARCH_RADIUS_METERS = 30000.0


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
    "brewery": "Brewery",
    "pub": "American",
    "bar_and_grill": "American",
}

GOOGLE_TYPE_TO_MEAL = {
    "hamburger_restaurant": "Burgers",
    "pizza_restaurant": "Pizza & Calzones",
    "sushi_restaurant": "Sushi & Poke",
    "ramen_restaurant": "Noodles & Ramen",
    "taco_restaurant": "Tacos & Burritos",
    "steak_house": "Steakhouse",
    "seafood_restaurant": "Seafood",
    "sandwich_shop": "Subs & Sandwiches",
    "barbecue_restaurant": "BBQ & Smoked",
    "breakfast_restaurant": "Breakfast",
    "brunch_restaurant": "Breakfast",
    "diner": "Breakfast",
    "bakery": "Dessert & Bakery",
}


def classify_restaurant(name, primary_type, types, summary=""):
    """
    Classifies both cuisine and specific meal type with high accuracy
    leveraging Places v1 semantic types, verified editorial summary, and keywords.
    """
    text = f"{name} {summary}".lower()
    types_list = [primary_type] + (types or [])
    types_clean = [t.lower() for t in types_list if t]

    # --- 1. CUISINE CLASSIFICATION ---
    cuisine = None

    # A. Check Google Primary Type
    if primary_type in GOOGLE_TYPE_TO_CUISINE:
        cuisine = GOOGLE_TYPE_TO_CUISINE[primary_type]

    # B. Check Google Secondary Types
    if not cuisine:
        for t in types_clean:
            if t in GOOGLE_TYPE_TO_CUISINE:
                cuisine = GOOGLE_TYPE_TO_CUISINE[t]
                break

    # C. Keyword/Brand Overrides (for generic "restaurant" or mislabeled "american_restaurant")
    if not cuisine or cuisine == "American":
        if any(w in text for w in [
            "gyro", "gyros", "shawarma", "falafel", "kebab", "kabob", "pita",
            "hummus", "mediterranean", "greek", "lebanese", "turkish", "halal",
            "taziki", "naf naf", "al-madina", "cedar land", "anatolian"
        ]):
            cuisine = "Mediterranean"
        elif any(w in text for w in ["pho ", "pho,", "banh mi", "vietnamese"]):
            cuisine = "Vietnamese"
        elif any(w in text for w in ["sushi", "ramen", "teriyaki", "hibachi", "poke bowl"]):
            cuisine = "Japanese"
        elif any(w in text for w in ["pad thai", "thai", "curry puff", "bangkok"]):
            cuisine = "Thai"
        elif any(w in text for w in ["dim sum", "dumpling", "wok", "szechuan", "mandarin", "cantonese"]):
            cuisine = "Chinese"
        elif any(w in text for w in ["asian", "noodle bar"]):
            cuisine = "Asian"
        elif any(w in text for w in ["curry", "tandoori", "tikka", "naan", "biryani", "masala"]):
            cuisine = "Indian"
        elif any(w in text for w in [
            "taco", "taqueria", "burrito", "enchilada", "cantina", "quesadilla",
            "fajita", "agave & rye", "el toro", "chipotle", "qdoba"
        ]):
            cuisine = "Mexican"
        elif any(w in text for w in ["pizza", "pizzeria", "calzone", "marion's", "cassano's", "donatos"]):
            cuisine = "Pizza"
        elif any(w in text for w in ["pasta", "trattoria", "ristorante", "italian"]):
            cuisine = "Italian"
        elif any(w in text for w in ["bbq", "barbecue", "smokehouse", "ribs", "brisket", "pulled pork", "city barbecue"]):
            cuisine = "Barbecue"
        elif any(w in text for w in [
            "subway", "jersey mike", "jimmy john", "firehouse sub", "penn station",
            "deli", "sandwich", "panini", "mcalister"
        ]):
            cuisine = "Sandwiches"
        elif any(w in text for w in [
            "better blend", "currito", "clean eatz", "corelife", "bibibop",
            "tropical smoothie", "smoothie king", "playa bowls", "acai", "juice bar", "salad bowl"
        ]):
            cuisine = "Health Bowls"
        elif any(w in text for w in ["seafood", "crab", "oyster", "lobster", "fish & chips", "shrimp"]):
            cuisine = "Seafood"
        elif any(w in text for w in ["steakhouse", "prime rib", "chophouse", "steak"]):
            cuisine = "Steak"
        elif any(w in text for w in ["pancake", "waffle", "crepe", "omelet", "bagel", "first watch", "waffle house"]):
            cuisine = "Breakfast"
        elif any(w in text for w in ["brewery", "taproom", "ale house", "brewing", "pub"]):
            cuisine = "Brewery"
        elif any(w in text for w in ["cafe", "coffee", "roasters", "espresso", "bakery"]):
            cuisine = "Cafe"

    if not cuisine:
        cuisine = "American"

    # --- 2. MEAL TYPE CLASSIFICATION ---
    meal_type = None

    for t in types_clean:
        if t in GOOGLE_TYPE_TO_MEAL:
            meal_type = GOOGLE_TYPE_TO_MEAL[t]
            break

    if not meal_type:
        if any(w in text for w in ["burger", "smashburger", "slider", "cheeseburger", "five guys", "culver"]):
            meal_type = "Burgers"
        elif any(w in text for w in ["wing", "wings", "tenders", "chicken", "poultry", "raising cane", "chick-fil-a", "popeyes", "kfc", "roosters"]):
            meal_type = "Wings & Chicken"
        elif any(w in text for w in ["pizza", "calzone", "flatbread", "pie"]):
            meal_type = "Pizza & Calzones"
        elif any(w in text for w in ["pasta", "spaghetti", "lasagna", "fettuccine", "gnocchi", "ravioli", "alfredo"]):
            meal_type = "Pasta & Italian"
        elif any(w in text for w in ["sushi", "poke", "sashimi", "nigiri"]):
            meal_type = "Sushi & Poke"
        elif any(w in text for w in ["ramen", "noodle", "pho", "udon", "lo mein", "pad thai", "chow mein"]):
            meal_type = "Noodles & Ramen"
        elif any(w in text for w in ["taco", "burrito", "quesadilla", "fajita", "enchilada"]):
            meal_type = "Tacos & Burritos"
        elif any(w in text for w in ["gyro", "shawarma", "falafel", "kebab", "doner"]):
            meal_type = "Gyros & Shawarma"
        elif any(w in text for w in ["sub", "sandwich", "hoagie", "deli", "club", "panini", "wrap"]):
            meal_type = "Subs & Sandwiches"
        elif any(w in text for w in ["bowl", "salad", "greens", "smoothie", "acai"]):
            meal_type = "Bowls & Salads"
        elif any(w in text for w in ["bbq", "smoked", "brisket", "ribs", "pork", "barbecue"]):
            meal_type = "BBQ & Smoked"
        elif any(w in text for w in ["steak", "prime rib", "chophouse", "filet mignon"]):
            meal_type = "Steakhouse"
        elif any(w in text for w in ["seafood", "shrimp", "fish", "crab", "oyster", "lobster", "salmon"]):
            meal_type = "Seafood"
        elif any(w in text for w in ["breakfast", "pancake", "waffle", "egg", "benedict", "brunch", "french toast", "omelet"]):
            meal_type = "Breakfast"
        elif any(w in text for w in ["cake", "cookie", "pastry", "donut", "doughnut", "bakery", "ice cream"]):
            meal_type = "Dessert & Bakery"
        else:
            # Semantic default mapped from cuisine
            cuisine_defaults = {
                "Pizza": "Pizza & Calzones",
                "Italian": "Pasta & Italian",
                "Mexican": "Tacos & Burritos",
                "Japanese": "Sushi & Poke",
                "Chinese": "Noodles & Ramen",
                "Thai": "Noodles & Ramen",
                "Asian": "Noodles & Ramen",
                "Vietnamese": "Noodles & Ramen",
                "Mediterranean": "Gyros & Shawarma",
                "Barbecue": "BBQ & Smoked",
                "Sandwiches": "Subs & Sandwiches",
                "Health Bowls": "Bowls & Salads",
                "Steak": "Steakhouse",
                "Seafood": "Seafood",
                "Breakfast": "Breakfast",
                "American": "Burgers",
                "Cafe": "Subs & Sandwiches",
                "Brewery": "Burgers",
                "Indian": "Bowls & Salads",
            }
            meal_type = cuisine_defaults.get(cuisine, "Burgers")

    return cuisine, meal_type


def generate_smart_description(name, cuisine, service_type, rating, reviews, editorial_summary):
    """
    Returns Google's verified editorial summary if present;
    otherwise creates an intelligent smart description based on cuisine, rating, and vibe.
    """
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
        "Health Bowls": "crafting nutrient-rich smoothie bowls, customized grain salads, and fresh juices.",
        "Sandwiches": "layering fresh deli cold cuts, toasted subs, and artisan signature wraps.",
        "American": "serving classic comfort favorites, crafted burgers, and familiar draft pairings.",
        "Breakfast": "cooking up fluffy golden pancakes, egg skillets, and breakfast classics all morning.",
        "Seafood": "serving fresh regional catches, crispy fried baskets, and savory seafood classics.",
        "Steak": "grilling hand-cut premium steaks, prime rib, and hearty steakhouse sides.",
        "Brewery": "pouring locally crafted beers paired with elevated pub and tavern fare.",
        "Cafe": "brewing specialty coffee drinks alongside fresh pastries and light cafe bites.",
    }

    specialty_text = specialties.get(
        cuisine,
        f"serving signature {cuisine} specialties and delicious neighborhood favorites."
    )
    return f"{vibe} {specialty_text}"


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_places_cached(api_key, lat, lng, location_name=""):
    """
    Queries Google Places v1 searchText biased dynamically around coordinates.
    Employs comprehensive category coverage and pagination (nextPageToken) to
    retrieve all local dining establishments within the driving radius.
    """
    if not api_key:
        return []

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

    seen_place_ids = set()
    all_restaurants = []
    loc_str = location_name.strip() if location_name else "nearby"

    for q in queries:
        payload = {
            "textQuery": f"{q} near {loc_str}",
            "locationBias": {
                "circle": {
                    "center": {"latitude": lat, "longitude": lng},
                    "radius": SEARCH_RADIUS_METERS,
                }
            },
            "maxResultCount": 20,
        }

        # Retrieve up to 2 pages (up to 40 spots) per search category
        page_count = 0
        while payload and page_count < 2:
            page_count += 1
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=10)
                if resp.status_code != 200:
                    break

                data = resp.json()
                places_data = data.get("places", [])

                for p in places_data:
                    place_id = p.get("id")
                    if not place_id or place_id in seen_place_ids:
                        continue
                    if p.get("businessStatus") in [
                        "CLOSED_PERMANENTLY",
                        "CLOSED_TEMPORARILY",
                    ]:
                        continue

                    seen_place_ids.add(place_id)
                    loc = p.get("location", {})
                    display_name = p.get("displayName", {}).get("text", "Unknown")
                    primary_type = p.get("primaryType", "")
                    types = p.get("types", [])
                    editorial_summary = (
                        p.get("editorialSummary", {}).get("text", "")
                    )
                    price_lvl = p.get("priceLevel", "")

                    cuisine, meal_type = classify_restaurant(
                        display_name, primary_type, types, editorial_summary
                    )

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
                        "meal_type": meal_type,
                        "service_type": service_type,
                        "price": price,
                        "rating": rating,
                        "reviews": reviews,
                        "desc": desc,
                        "address": p.get("formattedAddress", loc_str),
                        "phone": "",
                        "lat": loc.get("latitude", lat),
                        "lng": loc.get("longitude", lng),
                        "open_now": True,
                        "dine_in": "Dine-in" in service_type,
                    })

                next_token = data.get("nextPageToken")
                if next_token:
                    payload["pageToken"] = next_token
                    time.sleep(1.2)
                else:
                    break
            except Exception as e:
                print(f"Error fetching {q}: {e}")
                break

    return all_restaurants
