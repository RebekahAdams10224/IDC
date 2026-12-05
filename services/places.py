"""
Google Places API with multi-category parallel query, strict distance bounding,
Google Customer Review extraction, high-precision domain regex, trained ML models,
and manual overrides.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import math
import re
import time
import requests
import streamlit as st
from services.classifier_store import get_override, predict_from_learned_rules

SEARCH_RADIUS_METERS = 45000.0
MAX_STRAIGHT_LINE_MILES = 28.0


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


SPECIFIC_GOOGLE_TYPE_TO_CUISINE = {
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
    "breakfast_restaurant": "Breakfast",
    "brunch_restaurant": "Breakfast",
    "sandwich_shop": "Sandwiches",
    "bakery": "Cafe",
    "coffee_shop": "Cafe",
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

NAME_LEXICON = [
    (
        r"\b(argentin|argentinean|argentinian|empanada|empanadas|arepa|arepas|churrasco|asado|peruvian|ceviche|colombian|venezuelan|cuban|latin|latin american|brazilian|rodizio)\b",
        "Latin American",
        ["Empanadas & Arepas", "Steak & Chops"]
    ),
    (
        r"\b(african|ethiopian|injera|suya|jollof|moroccan|tagine|somali|senegalese|west african|east african)\b",
        "African",
        ["Jollof & African Plates", "Curry & Rice"]
    ),
    (
        r"\b(caribbean|jamaican|jerk chicken|jerk|haitian|puerto rican|mofongo|trinidadian|roti)\b",
        "Caribbean",
        ["Jerk & Caribbean Stews", "Wings & Chicken"]
    ),
    (
        r"\b(korean|kbbq|bulgogi|bibimbap|kimchi|korean bbq|soondubu)\b",
        "Korean",
        ["K-BBQ & Bulgogi", "Bowls & Salads"]
    ),
    (
        r"\b(middle eastern|halal|shawarma|falafel|kebab|kabob|hummus|lebanese|turkish|persian|iranian|afghan)\b",
        "Middle Eastern",
        ["Gyros & Shawarma", "Falafel & Hummus Bowls"]
    ),
    (
        r"\b(german|bavarian|schnitzel|bratwurst|biergarten|irish pub|british pub|fish and chips|pierogi|polish|french bistro|creperie)\b",
        "German/European",
        ["Sausages, Brats & Schnitzel", "Appetizers & Tapas"]
    ),
    (
        r"\b(taqueria|taco|tacos|burrito|burritos|cantina|fajita|enchilada|mexican|carnitas|quesadilla|tortilleria)\b",
        "Mexican",
        ["Tacos & Burritos"]
    ),
    (
        r"\b(asian|wok|pan-asian|oriental)\b",
        "Asian",
        ["Noodles & Ramen", "Curry & Rice"]
    ),
    (
        r"\b(india|indian|curry|masala|tandoori|tikka|biryani|naan|dosa|samosa)\b",
        "Indian",
        ["Curry & Rice"]
    ),
    (
        r"\b(pho|viet|vietnamese|banh mi|saigon|hanoi)\b",
        "Vietnamese",
        ["Noodles & Ramen", "Subs & Sandwiches"]
    ),
    (
        r"\b(thai|pad thai|siam|bangkok|curry puff)\b",
        "Thai",
        ["Noodles & Ramen", "Curry & Rice"]
    ),
    (
        r"\b(sushi|ramen|japanese|teriyaki|hibachi|poke|sashimi|yakitori|udon|izakaya|tokyo)\b",
        "Japanese",
        ["Sushi & Poke", "Noodles & Ramen"]
    ),
    (
        r"\b(chinese|dim sum|dumpling|dumplings|szechuan|cantonese|shanghai|beijing|mandarin|chow mein|lo mein)\b",
        "Chinese",
        ["Noodles & Ramen", "Curry & Rice"]
    ),
    (
        r"\b(pizzeria|pizza|pizzas|calzone|calzones|crust|wood-fired|deep-dish)\b",
        "Pizza",
        ["Pizza & Calzones"]
    ),
    (
        r"\b(trattoria|ristorante|italian|italiano|pasta|lasagna|spaghetti|risotto|parmigiana)\b",
        "Italian",
        ["Pasta & Italian"]
    ),
    (
        r"\b(gyro|gyros|mediterranean|greek|pita)\b",
        "Mediterranean",
        ["Gyros & Shawarma", "Falafel & Hummus Bowls"]
    ),
    (
        r"\b(bbq|barbecue|barbeque|smokehouse|pitmaster|brisket|pulled pork|smoked meats)\b",
        "Barbecue",
        ["BBQ & Smoked"]
    ),
    (
        r"\b(deli|sandwiches|sandwich|sub|subs|hoagie|hoagies|panini|cheesesteak)\b",
        "Sandwiches",
        ["Subs & Sandwiches"]
    ),
    (
        r"\b(seafood|fish|oyster|oysters|crab|lobster|shrimp|clam|chowder|crawfish)\b",
        "Seafood",
        ["Seafood & Fish"]
    ),
    (
        r"\b(steak|steaks|steakhouse|chophouse|prime rib|butcher)\b",
        "Steak",
        ["Steak & Chops"]
    ),
    (
        r"\b(salad|salads|smoothie|smoothies|acai|grain bowl|clean eatz|organic|healthy)\b",
        "Health-Conscious",
        ["Bowls & Salads", "Coffee & Smoothies"]
    ),
    (
        r"\b(pancake|pancakes|waffle|waffles|crepe|omelet|omelets|breakfast|brunch|bagel|bagels)\b",
        "Breakfast",
        ["Breakfast & Brunch"]
    ),
    (
        r"\b(cafe|coffee|roasters|espresso|bakery|patisserie|pastries|bakeshop)\b",
        "Cafe",
        ["Coffee & Smoothies", "Dessert & Bakery"]
    ),
]


def classify_restaurant(name, primary_type, types, editorial_summary="", reviews_text=""):
    """
    Robust Classification Hierarchy:
    1. Obvious High-Precision Lexicon in Restaurant Name
    2. Google Verified Editorial Summary
    3. Specific Google Place Types
    4. Google Customer Reviews Signal Matching
    5. Scikit-Learn ML Model Prediction (Name + Types + Summary + Reviews)
    6. Broad Google Place Types
    7. Default Fallback
    """
    name_clean = name.lower()
    summary_clean = (editorial_summary or "").lower()
    reviews_clean = (reviews_text or "").lower()
    types_list = [primary_type] + (types or [])
    types_clean = [t.lower() for t in types_list if t]

    cuisine = None
    meals = set()

    # 1. High-Precision Name Matching
    for pattern, matched_cuisine, matched_meals in NAME_LEXICON:
        if re.search(pattern, name_clean):
            cuisine = matched_cuisine
            meals.update(matched_meals)
            break

    # 2. Google Verified Editorial Summary
    if not cuisine and summary_clean and summary_clean != "nan":
        for pattern, matched_cuisine, matched_meals in NAME_LEXICON:
            if re.search(pattern, summary_clean):
                cuisine = matched_cuisine
                meals.update(matched_meals)
                break

    # 3. Specific Google Place Types
    if not cuisine:
        if primary_type in SPECIFIC_GOOGLE_TYPE_TO_CUISINE:
            cuisine = SPECIFIC_GOOGLE_TYPE_TO_CUISINE[primary_type]
        else:
            for t in types_clean:
                if t in SPECIFIC_GOOGLE_TYPE_TO_CUISINE:
                    cuisine = SPECIFIC_GOOGLE_TYPE_TO_CUISINE[t]
                    break

    # 4. Google Customer Reviews (Real Diner Signals)
    if not cuisine and reviews_clean:
        for pattern, matched_cuisine, matched_meals in NAME_LEXICON:
            if re.search(pattern, reviews_clean):
                cuisine = matched_cuisine
                meals.update(matched_meals)
                break

    # 5. Scikit-Learn Model Prediction
    if not cuisine:
        predicted_c, predicted_m = predict_from_learned_rules(
            name, primary_type, types, editorial_summary, reviews_text
        )
        if predicted_c:
            cuisine = predicted_c
        if predicted_m:
            meals.update(predicted_m)

    # 6. Broad Google Place Types
    if not cuisine:
        if any(t in ["brewery", "pub", "bar_and_grill", "american_restaurant", "diner"] for t in types_clean):
            cuisine = "American"
            meals.add("Burgers & Sliders")

    for t in types_clean:
        if t in GOOGLE_TYPE_TO_MEAL:
            meals.add(GOOGLE_TYPE_TO_MEAL[t])

    # Extract meal dishes from both name and reviews
    combined_dish_text = f"{name_clean} {reviews_clean}"
    if re.search(r"\b(burger|burgers|slider|sliders)\b", combined_dish_text):
        meals.add("Burgers & Sliders")
    if re.search(r"\b(wing|wings)\b", combined_dish_text):
        meals.add("Wings & Chicken")
    if re.search(r"\b(tender|tenders|fried chicken)\b", combined_dish_text):
        meals.add("Tenders & Fried Chicken")
    if re.search(r"\b(empanada|empanadas|arepa|arepas)\b", combined_dish_text):
        meals.add("Empanadas & Arepas")
    if re.search(r"\b(falafel|hummus)\b", combined_dish_text):
        meals.add("Falafel & Hummus Bowls")
    if re.search(r"\b(jerk|jamaican)\b", combined_dish_text):
        meals.add("Jerk & Caribbean Stews")
    if re.search(r"\b(jollof|injera)\b", combined_dish_text):
        meals.add("Jollof & African Plates")
    if re.search(r"\b(bratwurst|schnitzel|kielbasa|sausage)\b", combined_dish_text):
        meals.add("Sausages, Brats & Schnitzel")
    if re.search(r"\b(bulgogi|kbbq)\b", combined_dish_text):
        meals.add("K-BBQ & Bulgogi")
    if re.search(r"\b(sushi|poke|sashimi|nigiri)\b", combined_dish_text):
        meals.add("Sushi & Poke")
    if re.search(r"\b(ramen|pho|noodle|noodles|pad thai)\b", combined_dish_text):
        meals.add("Noodles & Ramen")
    if re.search(r"\b(taco|tacos|burrito|burritos|quesadilla)\b", combined_dish_text):
        meals.add("Tacos & Burritos")

    # 7. Default Fallback
    if not cuisine:
        cuisine = "American"

    if not meals:
        defaults = {
            "Latin American": ["Empanadas & Arepas", "Steak & Chops"],
            "African": ["Jollof & African Plates", "Curry & Rice"],
            "Caribbean": ["Jerk & Caribbean Stews", "Wings & Chicken"],
            "Korean": ["K-BBQ & Bulgogi", "Bowls & Salads"],
            "Middle Eastern": ["Gyros & Shawarma", "Falafel & Hummus Bowls"],
            "German/European": ["Sausages, Brats & Schnitzel", "Subs & Sandwiches"],
            "Pizza": ["Pizza & Calzones"],
            "Italian": ["Pasta & Italian", "Pizza & Calzones"],
            "Mexican": ["Tacos & Burritos"],
            "Japanese": ["Sushi & Poke", "Noodles & Ramen"],
            "Chinese": ["Noodles & Ramen", "Curry & Rice"],
            "Thai": ["Noodles & Ramen", "Curry & Rice"],
            "Vietnamese": ["Noodles & Ramen", "Subs & Sandwiches"],
            "Asian": ["Noodles & Ramen", "Curry & Rice"],
            "Mediterranean": ["Gyros & Shawarma", "Falafel & Hummus Bowls"],
            "Barbecue": ["BBQ & Smoked", "Burgers & Sliders"],
            "Sandwiches": ["Subs & Sandwiches"],
            "Health-Conscious": ["Bowls & Salads", "Coffee & Smoothies"],
            "Steak": ["Steak & Chops"],
            "Seafood": ["Seafood & Fish"],
            "Breakfast": ["Breakfast & Brunch"],
            "American": ["Burgers & Sliders", "Wings & Chicken"],
            "Cafe": ["Coffee & Smoothies", "Dessert & Bakery"],
            "Indian": ["Curry & Rice"],
        }
        meals = set(defaults.get(cuisine, ["Burgers & Sliders"]))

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
        "Latin American": "serving authentic regional cuts, savory empanadas, and vibrant South American specialties.",
        "African": "serving fragrant stews, rich jollof rice, and traditional spiced entrees.",
        "Caribbean": "cooking up authentic jerk spices, tender slow-cooked curries, and tropical island flavors.",
        "Korean": "famous for sizzling table barbecue, rich kimchi stews, and savory bibimbap bowls.",
        "Middle Eastern": "serving tender rotisserie shawarma, freshly fried falafel, and creamy hummus plates.",
        "German/European": "serving traditional hearty specialties, artisan sausages, and comforting European classics.",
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
            "places.priceLevel,places.reviews,nextPageToken"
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
        "asian sushi ramen thai chinese vietnamese korean",
        "mediterranean gyro shawarma greek middle eastern",
        "latin american empanadas caribbean",
        "african jollof ethiopian",
        "german european schnitzel",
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
        display_name = p.get("displayName", {}).get("text", "Unknown")
        primary_type = p.get("primaryType", "")
        types = p.get("types", [])
        editorial_summary = p.get("editorialSummary", {}).get("text", "")
        price_lvl = p.get("priceLevel", "")

        # Extract authentic customer review text snippets
        raw_reviews = p.get("reviews", [])
        reviews_snippets = []
        for r in raw_reviews:
            r_text = r.get("text", {}).get("text", "")
            if r_text:
                reviews_snippets.append(r_text)
        reviews_text = " ".join(reviews_snippets)

        override = get_override(place_id, display_name)
        if override:
            cuisine = override["cuisine"]
            meal_types = override.get("meal_types", [override.get("meal_type")])
            is_verified = True
        else:
            cuisine, meal_types = classify_restaurant(
                display_name, primary_type, types, editorial_summary, reviews_text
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

        desc = generate_smart_description(
            display_name,
            cuisine,
            service_type,
            rating,
            reviews_count,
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
            "reviews": reviews_count,
            "desc": desc,
            "editorial_summary": editorial_summary,
            "reviews_text": reviews_text,
            "address": p.get("formattedAddress", loc_str),
            "phone": "",
            "lat": p_lat if p_lat is not None else lat,
            "lng": p_lng if p_lng is not None else lng,
            "open_now": True,
            "dine_in": "Dine-in" in service_type,
            "verified": is_verified,
        })

    return all_restaurants
