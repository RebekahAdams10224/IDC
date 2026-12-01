"""
Google Places API (v1 searchText) with multi-category search,
exact keyword cuisine classification, and Smart Descriptions.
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


def get_hard_keyword_cuisine(name):
    """Your exact original hard keyword matcher."""
    name_lower = name.lower()

    # Mediterranean / Middle Eastern / Greek
    if any(w in name_lower for w in [
        "gyro", "gyros", "shawarma", "mediterranean", "pita", "falafel",
        "kebab", "kabob", "hummus", "greek", "lebanese", "turkish",
        "jerusalem", "anatolian", "al-madina", "cedar land"
    ]):
        return "Mediterranean"

    # Asian & Regional
    if any(w in name_lower for w in ["asian", "wok", "dim sum", "dumpling", "noodle"]):
        return "Asian"
    if any(w in name_lower for w in ["chinese", "szechuan", "mandarin", "cantonese"]):
        return "Chinese"
    if any(w in name_lower for w in ["japanese", "sushi", "ramen", "teriyaki", "hibachi"]):
        return "Japanese"
    if any(w in name_lower for w in ["thai", "pad thai", "bangkok"]):
        return "Thai"
    if any(w in name_lower for w in ["vietnamese", "pho "]):
        return "Vietnamese"
    if any(w in name_lower for w in ["indian", "curry", "tandoori", "tikka", "masala"]):
        return "Indian"

    # Health Foods & Bowls
    if any(w in name_lower for w in [
        "better blend", "currito", "clean eatz", "corelife", "bibibop",
        "smoothie", "juice", "salad bowl", "vitality bowls"
    ]):
        return "Health Bowls"

    # Mexican / Tex-Mex
    if any(w in name_lower for w in [
        "taco", "cantina", "mexican", "burrito", "taqueria",
        "agave & rye", "chipotle", "qdoba", "del taco"
    ]):
        return "Mexican"

    # Pizza & Italian
    if any(w in name_lower for w in [
        "pizza", "pizzeria", "trattoria", "pasta", "italian",
        "marion's", "cassano's", "donatos"
    ]):
        return "Pizza"

    # Sandwiches & Deli
    if any(w in name_lower for w in [
        "subway", "jersey mike", "jimmy john", "arby", "firehouse subs",
        "penn station", "deli", "sandwich", "panera"
    ]):
        return "Sandwiches"

    # Barbecue
    if any(w in name_lower for w in ["bbq", "barbeque", "smokehouse", "city barbecue", "ribs"]):
        return "Barbecue"

    # American Chains
    if any(w in name_lower for w in ["mcdonald", "burger king", "wendy", "culver", "five guys", "sonic", "white castle"]):
        return "American"
    if any(w in name_lower for w in ["chick-fil-a", "kfc", "popeyes", "raising cane", "roosters", "wingstop", "buffalo wild wings", "fricker"]):
        return "American"

    return None


def default_rule_cuisine(name, primary_type, types):
    """Your exact original fallback rule."""
    ignored = {
        "restaurant", "food", "point_of_interest", "establishment",
        "meal_takeaway", "meal_delivery", "fast_food_restaurant", "fast_food",
    }
    for t in [primary_type] + (types or []):
        if t and t not in ignored:
            cleaned = t.replace("restaurant", "").replace("_", " ").title().strip()
            if "Fast Food" not in cleaned:
                if "Greek" in cleaned or "Middle Eastern" in cleaned:
                    return "Mediterranean"
                if "Indian" in cleaned:
                    return "Indian"
                if "Asian" in cleaned or "Chinese" in cleaned or "Japanese" in cleaned:
                    return "Asian"
                if "Mexican" in cleaned:
                    return "Mexican"
                if "Pizza" in cleaned or "Italian" in cleaned:
                    return "Pizza"
                return cleaned

    name_lower = name.lower()
    if any(w in name_lower for w in ["grill", "tavern", "pub", "brew", "diner"]):
        return "American"

    return "American"


def generate_smart_description(name, cuisine, service_type, rating, reviews, editorial_summary):
    """
    Returns Google's editorial summary if present; otherwise crafts an intelligent,
    appetizing description based on cuisine, rating, vibe, and review volume.
    """
    if editorial_summary and str(editorial_summary).strip() and str(editorial_summary).strip().lower() != "nan":
        return editorial_summary.strip()

    # Vibe adjectives based on rating & review volume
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

    # Cuisine specialty phrases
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
        "Barbecue": "slow-smoking tender ribs, pulled pork, and hearty homemade barbecue sides.",
        "Health Bowls": "crafting nutrient-rich smoothie bowls, customized grain salads, and fresh juices.",
        "Sandwiches": "layering fresh deli cold cuts, toasted subs, and artisan signature wraps.",
        "American": "serving classic comfort favorites, crafted burgers, and familiar draft pairings.",
        "Breakfast": "cooking up fluffy golden pancakes, egg skillets, and breakfast classics all morning."
    }

    specialty_text = specialties.get(cuisine, f"serving signature {cuisine} specialties and delicious neighborhood favorites.")
    return f"{vibe} {specialty_text}"


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_places_cached(api_key, lat, lng):
    """
    Queries Google Places v1 searchText across 14 categories and generates smart descriptions.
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
        "restaurants",
        "indian restaurant",
        "mediterranean restaurant",
        "gyro shawarma greek",
        "asian restaurant",
        "chinese japanese thai restaurant",
        "health food smoothies bowls",
        "casual dining",
        "fast food",
        "pizza",
        "mexican restaurant",
        "food trucks",
        "bar and grill",
        "diner",
    ]

    seen_place_ids = set()
    all_restaurants = []

    for q in queries:
        payload = {
            "textQuery": f"{q} near Centerville, OH",
            "locationBias": {
                "circle": {
                    "center": {"latitude": lat, "longitude": lng},
                    "radius": SEARCH_RADIUS_METERS,
                }
            },
            "maxResultCount": 20,
        }

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=10)
            if resp.status_code != 200:
                continue

            data = resp.json()
            places_data = data.get("places", [])

            for p in places_data:
                place_id = p.get("id")
                if not place_id or place_id in seen_place_ids:
                    continue
                if p.get("businessStatus") in ["CLOSED_PERMANENTLY", "CLOSED_TEMPORARILY"]:
                    continue

                seen_place_ids.add(place_id)
                loc = p.get("location", {})
                display_name = p.get("displayName", {}).get("text", "Unknown")
                primary_type = p.get("primaryType", "")
                types = p.get("types", [])
                editorial_summary = p.get("editorialSummary", {}).get("text", "")
                price_lvl = p.get("priceLevel", "")

                # Assign Cuisine strictly using your exact logic
                hard_match = get_hard_keyword_cuisine(display_name)
                if hard_match:
                    cuisine = hard_match
                else:
                    cuisine = default_rule_cuisine(display_name, primary_type, types)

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

                # Smart description generation
                desc = generate_smart_description(
                    display_name,
                    cuisine,
                    service_type,
                    rating,
                    reviews,
                    editorial_summary
                )

                all_restaurants.append({
                    "place_id": place_id,
                    "name": display_name,
                    "cuisine": cuisine,
                    "meal_type": cuisine,
                    "service_type": service_type,
                    "price": price,
                    "rating": rating,
                    "reviews": reviews,
                    "desc": desc,
                    "address": p.get("formattedAddress", "Centerville, OH"),
                    "phone": "",
                    "lat": loc.get("latitude", lat),
                    "lng": loc.get("longitude", lng),
                    "open_now": True,
                    "dine_in": "Dine-in" in service_type,
                })
        except Exception as e:
            print(f"Error fetching {q}: {e}")

    return all_restaurants
