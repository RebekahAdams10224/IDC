"""
Universal Restaurant Classifier & Google Places Search.
Applies Deterministic Name & Chain Rules first, then cascades to
Scikit-Learn Model Predictions, Google Types, and Inverse-Specificity Lexicons.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import math
import re
import time
from collections import Counter
import requests
import streamlit as st
from services.classifier_store import get_override, predict_from_learned_rules
from services.routing import extract_core_brand_name

SEARCH_RADIUS_METERS = 45000.0
MAX_STRAIGHT_LINE_MILES = 28.0

# --------------------------------------------------------------------------
# 1. HARD DETERMINISTIC RULES (Run before heuristics)
# --------------------------------------------------------------------------

# Literal cuisine tokens appearing directly in the restaurant's name
NAME_LITERAL_CUISINES = {
    r"\bmexican\b": "Mexican",
    r"\btaqueria\b": "Mexican",
    r"\bcantina\b": "Mexican",
    r"\bitalian\b": "Italian",
    r"\bitaliano\b": "Italian",
    r"\btrattoria\b": "Italian",
    r"\bristorante\b": "Italian",
    r"\bpizzeria\b": "Pizza",
    r"\bpizza\b": "Pizza",
    r"\bchinese\b": "Chinese",
    r"\bdim sum\b": "Chinese",
    r"\bjapanese\b": "Japanese",
    r"\bsushi\b": "Japanese",
    r"\bramen\b": "Japanese",
    r"\bhibachi\b": "Japanese",
    r"\bkorean\b": "Korean",
    r"\bkbbq\b": "Korean",
    r"\bk-bbq\b": "Korean",
    r"\bthai\b": "Thai",
    r"\bvietnamese\b": "Vietnamese",
    r"\bpho\b": "Vietnamese",
    r"\bindian\b": "Indian",
    r"\bcurry house\b": "Indian",
    r"\bmediterranean\b": "Mediterranean",
    r"\bgreek\b": "Mediterranean",
    r"\bmiddle eastern\b": "Middle Eastern",
    r"\blebanese\b": "Middle Eastern",
    r"\bturkish\b": "Middle Eastern",
    r"\bpersian\b": "Middle Eastern",
    r"\bafghan\b": "Middle Eastern",
    r"\bseafood\b": "Seafood",
    r"\bfish market\b": "Seafood",
    r"\boyster bar\b": "Seafood",
    r"\bcrab shack\b": "Seafood",
    r"\bsteakhouse\b": "Steak",
    r"\bchophouse\b": "Steak",
    r"\bbarbecue\b": "Barbecue",
    r"\bbarbeque\b": "Barbecue",
    r"\bbbq\b": "Barbecue",
    r"\bsmokehouse\b": "Barbecue",
    r"\bpitmaster\b": "Barbecue",
    r"\bdeli\b": "Sandwiches",
    r"\bsub shop\b": "Sandwiches",
    r"\bhoagie\b": "Sandwiches",
    r"\bcoffee\b": "Cafe",
    r"\broasters\b": "Cafe",
    r"\bbakery\b": "Cafe",
    r"\bpancake house\b": "Breakfast",
    r"\bwaffle house\b": "Breakfast",
    r"\bbagel\b": "Breakfast",
    r"\bbiergarten\b": "German/European",
    r"\bbavarian\b": "German/European",
    r"\bschnitzel\b": "German/European",
    r"\bethiopian\b": "African",
    r"\bjollof\b": "African",
    r"\bjamaican\b": "Caribbean",
    r"\bjerk\b": "Caribbean",
    r"\barepa\b": "Latin American",
    r"\bempanada\b": "Latin American",
    r"\bchurrascaria\b": "Latin American",
}

# Universal National Chains (Worldwide instant classification)
CANONICAL_BRAND_CUISINES = {
    # Mexican
    "taco bell": ("Mexican", ["Tacos & Burritos"]),
    "chipotle": ("Mexican", ["Tacos & Burritos", "Bowls & Salads"]),
    "qdoba": ("Mexican", ["Tacos & Burritos", "Bowls & Salads"]),
    "moe's southwest grill": ("Mexican", ["Tacos & Burritos"]),
    # Pizza
    "domino's": ("Pizza", ["Pizza & Calzones"]),
    "pizza hut": ("Pizza", ["Pizza & Calzones", "Wings & Chicken"]),
    "little caesars": ("Pizza", ["Pizza & Calzones"]),
    "papa john's": ("Pizza", ["Pizza & Calzones"]),
    "marcos pizza": ("Pizza", ["Pizza & Calzones"]),
    # Sandwiches
    "subway": ("Sandwiches", ["Subs & Sandwiches"]),
    "jersey mike's": ("Sandwiches", ["Subs & Sandwiches"]),
    "jimmy john's": ("Sandwiches", ["Subs & Sandwiches"]),
    "firehouse subs": ("Sandwiches", ["Subs & Sandwiches"]),
    "penn station": ("Sandwiches", ["Subs & Sandwiches"]),
    "charleys cheesesteaks": ("Sandwiches", ["Subs & Sandwiches"]),
    # Asian / Chinese / Japanese
    "panda express": ("Chinese", ["Noodles & Ramen", "Curry & Rice"]),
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
    # Breakfast & Cafe
    "starbucks": ("Cafe", ["Coffee & Smoothies", "Dessert & Bakery"]),
    "dunkin'": ("Cafe", ["Coffee & Smoothies", "Dessert & Bakery"]),
    "first watch": ("Breakfast", ["Breakfast & Brunch"]),
    "waffle house": ("Breakfast", ["Breakfast & Brunch"]),
    "ihop": ("Breakfast", ["Breakfast & Brunch"]),
    # Steak & Seafood
    "longhorn steakhouse": ("Steak", ["Steak & Chops"]),
    "outback steakhouse": ("Steak", ["Steak & Chops"]),
    "texas roadhouse": ("Steak", ["Steak & Chops"]),
    "red lobster": ("Seafood", ["Seafood & Fish"]),
    # Italian
    "olive garden": ("Italian", ["Pasta & Italian", "Bowls & Salads"]),
}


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


def clean_display_brand_name(raw_name, formatted_address=""):
    if not raw_name:
        return ""
    clean = re.sub(r"[\(\[\{].*?[\)\]\}]", "", raw_name)
    clean = re.split(r"[-–—:|/,]", clean)[0].strip()
    clean = re.sub(r"\b(#|no\.?|store|unit|suite)\s*[\w\d\-]+", "", clean, flags=re.IGNORECASE).strip()

    if formatted_address:
        addr_clean = re.sub(r"[^\w\s]", " ", formatted_address.lower())
        geo_tokens = {t for t in addr_clean.split() if len(t) >= 3 and not t.isdigit()}
        words = clean.split()
        while len(words) > 1 and words[-1].lower() in geo_tokens:
            words.pop()
        clean = " ".join(words).strip()

    return clean if clean else raw_name


# Direct Google Places types mapping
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

# --------------------------------------------------------------------------
# DECLARATIVE EVIDENCE LEXICON
# Format: {Cuisine: [(term, specificity_multiplier)]}
# --------------------------------------------------------------------------
CUISINE_LEXICON = {
    "Korean": [
        ("dolsot", 4.0), ("bibimbap", 4.0), ("kbbq", 4.0), ("k-bbq", 4.0), ("korean bbq", 4.0),
        ("korean", 3.0), ("bulgogi", 3.0), ("galbi", 3.0), ("samgyeopsal", 3.0), ("kimchi", 2.0),
        ("soondubu", 3.0), ("kpot", 3.0), ("k-pot", 3.0), ("japchae", 3.0), ("tteokbokki", 3.0)
    ],
    "Middle Eastern": [
        ("tashkent", 4.0), ("samarkand", 4.0), ("bukhara", 4.0), ("uzbek", 4.0), ("silk road", 3.0),
        ("plov", 4.0), ("shashlik", 4.0), ("manti", 3.0), ("samsa", 3.0), ("middle eastern", 3.0),
        ("halal", 2.0), ("shawarma", 2.5), ("falafel", 2.5), ("kebab", 2.0), ("kabob", 2.0),
        ("lebanese", 3.0), ("turkish", 3.0), ("persian", 3.0), ("iranian", 3.0), ("afghan", 3.0)
    ],
    "Mediterranean": [
        ("gyro", 3.0), ("gyros", 3.0), ("mediterranean", 3.0), ("greek", 3.0), ("souvlaki", 3.0),
        ("tzatziki", 3.0), ("pita house", 3.0), ("qbarbeq", 4.0), ("q-barbe-q", 4.0), ("qbarbeque", 4.0)
    ],
    "Latin American": [
        ("argentin", 4.0), ("argentinean", 4.0), ("argentinian", 4.0), ("buenos aires", 4.0),
        ("empanada", 3.0), ("empanadas", 3.0), ("arepa", 3.5), ("arepas", 3.5), ("churrasco", 3.0),
        ("asado", 3.0), ("chimichurri", 3.0), ("peruvian", 3.5), ("ceviche", 3.0), ("colombian", 3.5),
        ("venezuelan", 3.5), ("cuban", 3.0), ("latin american", 3.0), ("brazilian", 3.0), ("rodizio", 3.5)
    ],
    "African": [
        ("african", 3.0), ("ethiopian", 4.0), ("injera", 4.0), ("suya", 4.0), ("jollof", 4.0),
        ("moroccan", 3.5), ("tagine", 4.0), ("somali", 3.5), ("senegalese", 3.5), ("west african", 3.5),
        ("east african", 3.5), ("nigerian", 3.5), ("doro wat", 4.0)
    ],
    "Caribbean": [
        ("caribbean", 3.0), ("jamaican", 3.5), ("kingston", 3.5), ("jerk chicken", 3.5), ("jerk", 2.5),
        ("haitian", 3.5), ("puerto rican", 3.5), ("mofongo", 4.0), ("trinidadian", 3.5), ("cubano", 2.5)
    ],
    "German/European": [
        ("biergarten", 4.0), ("beer hall", 3.0), ("bavarian", 4.0), ("schnitzel", 4.0), ("bratwurst", 3.5),
        ("german", 3.0), ("irish pub", 3.0), ("british pub", 3.0), ("celtic pub", 3.0), ("creperie", 3.5),
        ("french bistro", 3.0), ("pierogi", 4.0)
    ],
    "Mexican": [
        ("taqueria", 4.0), ("taco", 2.5), ("tacos", 2.5), ("burrito", 2.5), ("burritos", 2.5),
        ("cantina", 2.5), ("fajita", 2.5), ("fajitas", 2.5), ("enchilada", 3.0), ("enchiladas", 3.0),
        ("mexican", 3.0), ("carnitas", 3.0), ("tortilleria", 4.0), ("birria", 3.5)
    ],
    "Indian": [
        ("india", 3.0), ("indian", 3.0), ("curry", 2.0), ("masala", 3.0), ("tandoori", 3.0),
        ("tikka", 3.0), ("biryani", 3.5), ("naan", 2.5), ("dosa", 3.5), ("samosa", 3.0), ("paneer", 3.0)
    ],
    "Vietnamese": [
        ("pho", 3.5), ("viet", 3.0), ("vietnamese", 3.5), ("banh mi", 4.0), ("saigon", 3.0), ("hanoi", 3.0)
    ],
    "Thai": [
        ("thai", 3.0), ("pad thai", 4.0), ("siam", 3.0), ("bangkok", 3.0), ("curry puff", 3.5),
        ("tom yum", 3.5), ("drunken noodles", 3.5)
    ],
    "Japanese": [
        ("sushi", 3.5), ("ramen", 3.0), ("japanese", 3.0), ("teriyaki", 2.5), ("hibachi", 3.0),
        ("poke", 2.5), ("sashimi", 3.5), ("yakitori", 3.5), ("udon", 3.0), ("izakaya", 3.5), ("tonkotsu", 3.5)
    ],
    "Chinese": [
        ("chinese", 3.0), ("dim sum", 4.0), ("dumpling", 3.0), ("dumplings", 3.0), ("szechuan", 3.5),
        ("cantonese", 3.5), ("shanghai", 3.0), ("mandarin", 3.0), ("chow mein", 3.0), ("lo mein", 3.0), ("wok", 2.0)
    ],
    "Asian": [
        ("asian", 2.5), ("pan-asian", 3.0), ("boba", 2.5), ("bubble tea", 2.5)
    ],
    "Pizza": [
        ("pizzeria", 4.0), ("pizza", 3.0), ("pizzas", 3.0), ("calzone", 3.5), ("calzones", 3.5),
        ("wood-fired", 2.5), ("deep-dish", 3.0)
    ],
    "Italian": [
        ("trattoria", 4.0), ("ristorante", 3.5), ("italian", 3.0), ("italiano", 3.0), ("pasta", 2.5),
        ("lasagna", 3.0), ("spaghetti", 3.0), ("risotto", 3.5)
    ],
    "Barbecue": [
        ("smokehouse", 3.5), ("pitmaster", 3.5), ("smoked meats", 3.5), ("rib shack", 3.5),
        ("brisket", 2.5), ("pulled pork", 3.0), ("barbecue", 2.5), ("barbeque", 2.5), ("bbq", 2.5)
    ],
    "Seafood": [
        ("seafood", 3.5), ("fish market", 3.5), ("oyster bar", 3.5), ("crab shack", 3.5),
        ("lobster pot", 3.5), ("crawfish boil", 3.5), ("fried catfish", 3.5), ("fish and chips", 3.0),
        ("fish & chicken", 3.5), ("fish and chicken", 3.5), ("fish & grill", 3.5), ("fish and grill", 3.5)
    ],
    "Steak": [
        ("steakhouse", 4.0), ("chophouse", 4.0), ("prime rib house", 4.0), ("prime rib", 2.5)
    ],
    "Breakfast": [
        ("pancake house", 4.0), ("waffle house", 4.0), ("pancakes", 3.0), ("waffles", 3.0),
        ("breakfast club", 4.0), ("brunch pub", 4.0), ("first watch", 4.0), ("bagel", 2.5), ("bagels", 2.5)
    ],
    "Cafe": [
        ("cafe", 1.5), ("coffee", 2.5), ("roasters", 2.5), ("espresso", 2.5), ("bakery", 2.5),
        ("patisserie", 3.5), ("pastries", 2.5)
    ],
    "Sandwiches": [
        ("deli", 2.5), ("sandwiches", 2.5), ("sandwich", 2.5), ("sub shop", 3.5), ("subs", 2.0),
        ("hoagies", 3.0), ("panini", 2.5), ("cheesesteak", 3.0)
    ],
    "Health-Conscious": [
        ("salad", 2.0), ("salads", 2.0), ("smoothie", 2.5), ("smoothies", 2.5), ("acai", 3.5),
        ("grain bowl", 3.0), ("clean eatz", 4.0), ("organic", 2.0), ("juice bar", 3.0)
    ],
    "American": [
        ("tavern", 3.0), ("pub", 2.0), ("taphouse", 3.0), ("tap house", 3.0), ("alehouse", 3.0),
        ("ale house", 3.0), ("brewhouse", 3.0), ("brewery", 2.5), ("saloon", 3.0), ("bar and grill", 2.5),
        ("bar & grill", 2.5), ("sports bar", 2.5), ("draft house", 3.0), ("grille", 2.0), ("gastropub", 2.5),
        ("wings", 3.0), ("wing", 2.5), ("tenders", 3.0), ("fried chicken", 2.5), ("burger", 3.0),
        ("burgers", 3.0), ("slider", 3.0), ("sliders", 3.0), ("smashburger", 3.5)
    ]
}


def score_text(text, field_multiplier):
    scores = Counter()
    if not text:
        return scores
    clean_text = f" {text.lower()} "
    for cuisine, term_list in CUISINE_LEXICON.items():
        for term, specificity in term_list:
            matches = len(re.findall(r"\b" + re.escape(term) + r"\b", clean_text))
            if matches > 0:
                scores[cuisine] += matches * specificity * field_multiplier
    return scores


def apply_deterministic_rules(name, primary_type, types):
    """
    Checks explicit, unambiguous rules (brand lookups, name-inclusion,
    and monoculture Google categories) before running probabilistic checks.
    """
    clean_name = name.lower().strip()

    # Rule A: Canonical National / Global Brand Dictionary
    for brand, (b_cuis, b_meals) in CANONICAL_BRAND_CUISINES.items():
        if brand in clean_name:
            return b_cuis, b_meals

    # Rule B: Explicit Cuisine Literal in Restaurant Name
    for pattern, cuisine_label in NAME_LITERAL_CUISINES.items():
        if re.search(pattern, clean_name):
            return cuisine_label, None

    # Rule C: Monoculture Primary Google Types
    if primary_type == "bakery" or primary_type == "coffee_shop":
        return "Cafe", ["Coffee & Smoothies", "Dessert & Bakery"]

    return None, None


def classify_restaurant(
    name,
    primary_type,
    types,
    editorial_summary="",
    reviews_text="",
    query_intent=None,
    serves_breakfast=False,
    serves_brunch=False,
    serves_dinner=True,
    serves_beer=False
):
    """
    Multi-Tiered Classification Engine:
    Tier 1: Deterministic Brand & Name-Inclusion Rules
    Tier 2: ML Model Probability Score (Weight: up to 12.0)
    Tier 3: Name Matches (Weight: 10.0)
    Tier 4: Google Primary & Secondary Types (Weight: 8.0 & 4.0)
    Tier 5: Search Intent Provenance (Weight: 6.0)
    Tier 6: Editorial Summaries & Customer Reviews
    """
    # Tier 1: Check Deterministic Rules First
    det_cuisine, det_meals = apply_deterministic_rules(name, primary_type, types)
    if det_cuisine:
        cuisine = det_cuisine
    else:
        # Tier 2 - 6: Cascading Evidence Scoring
        evidence = Counter()

        # ML Model Prediction
        ml_cuisine, ml_conf = predict_from_learned_rules(
            name,
            primary_type,
            types,
            summary=editorial_summary,
            reviews_text=reviews_text,
        )
        if ml_cuisine:
            evidence[ml_cuisine] += ml_conf * 12.0

        # Score Restaurant Name
        evidence.update(score_text(name, field_multiplier=10.0))

        # Score Google Types
        primary_clean = (primary_type or "").lower()
        if primary_clean in GOOGLE_TYPE_TO_CUISINE:
            evidence[GOOGLE_TYPE_TO_CUISINE[primary_clean]] += 8.0

        for t in (types or []):
            t_clean = t.lower()
            if t_clean in GOOGLE_TYPE_TO_CUISINE:
                evidence[GOOGLE_TYPE_TO_CUISINE[t_clean]] += 4.0

        # Search Query Provenance Boost
        if query_intent:
            evidence[query_intent] += 6.0

        # Score Google Editorial Summary
        if editorial_summary and editorial_summary.lower() != "nan":
            evidence.update(score_text(editorial_summary, field_multiplier=4.0))

        # Score Customer Reviews
        if reviews_text:
            evidence.update(score_text(reviews_text, field_multiplier=1.0))

        if evidence:
            top_cuisine, top_score = evidence.most_common(1)[0]
            cuisine = top_cuisine if top_score >= 4.0 else "American"
        else:
            cuisine = "American"

    # -------------------------------------------------------------
    # MULTI-TAG DISH EXTRACTION (Independent of Cuisine)
    # -------------------------------------------------------------
    full_text = f" {name.lower()} {(editorial_summary or '').lower()} {(reviews_text or '').lower()} "
    meals = set(det_meals) if det_meals else set()

    # Seafood & Fish
    if re.search(r"\b(fish|seafood|catfish|shrimp|crab|lobster|oysters|oyster|clam|whiting|perch|cod|salmon|calamari|fish and chips)\b", full_text) or cuisine == "Seafood":
        meals.add("Seafood & Fish")

    # Pizza & Calzones
    if re.search(r"\b(pizza|pizzas|calzone|calzones)\b", full_text) or cuisine == "Pizza":
        meals.add("Pizza & Calzones")

    # Pasta & Italian
    if re.search(r"\b(pasta|spaghetti|lasagna|fettuccine|ravioli|gnocchi|penne|ziti|tortellini)\b", full_text) or (cuisine == "Italian" and cuisine != "Pizza"):
        meals.add("Pasta & Italian")

    # Wings & Tenders
    if re.search(r"\b(wing|wings|buffalo wings)\b", full_text):
        meals.add("Wings & Chicken")
    if re.search(r"\b(tender|tenders|fried chicken|chicken tenders)\b", full_text):
        meals.add("Tenders & Fried Chicken")

    # Subs / Sandwiches
    if re.search(r"\b(sub|subs|hoagie|hoagies|cheesesteak|panini|sandwich|sandwiches)\b", full_text):
        meals.add("Subs & Sandwiches")

    # Burgers & Sliders
    if re.search(r"\b(burger|burgers|slider|sliders|cheeseburger)\b", full_text):
        meals.add("Burgers & Sliders")

    # Steak & Chops
    if re.search(r"\b(steak|steaks|ribeye|prime rib|sirloin|filet mignon|chops|pork chops)\b", full_text):
        meals.add("Steak & Chops")

    # Tacos & Burritos
    if re.search(r"\b(taco|tacos|burrito|burritos|carnitas|fajitas)\b", full_text):
        meals.add("Tacos & Burritos")

    # Korean BBQ & Bowls
    if re.search(r"\b(bulgogi|kbbq|k-bbq|korean bbq|bibimbap|dolsot|galbi)\b", full_text) or cuisine == "Korean":
        meals.add("K-BBQ & Bulgogi")
        meals.add("Bowls & Salads")

    # Mediterranean Gyros, Shawarma & Falafel
    if re.search(r"\b(gyro|gyros|shawarma|kebab|kabobs|skewer|skewers|plov|shashlik)\b", full_text) or cuisine in ["Mediterranean", "Middle Eastern"]:
        meals.add("Gyros & Shawarma")
    if re.search(r"\b(falafel|hummus|tzatziki|baba ganoush|tabbouleh)\b", full_text):
        meals.add("Falafel & Hummus Bowls")

    # Barbecue Smoked Meats
    if (re.search(r"\b(brisket|pulled pork|smoked ribs|rib rack|pork ribs|burnt ends|smokehouse)\b", full_text) or cuisine == "Barbecue") and cuisine not in ["Mediterranean", "Middle Eastern"]:
        meals.add("BBQ & Smoked")

    # Asian Noodles & Sushi
    if re.search(r"\b(sushi|poke|sashimi|nigiri)\b", full_text):
        meals.add("Sushi & Poke")
    if re.search(r"\b(ramen|pho|noodle|noodles|pad thai|lo mein)\b", full_text):
        meals.add("Noodles & Ramen")

    # Latin / African / Caribbean
    if re.search(r"\b(empanada|empanadas|arepa|arepas)\b", full_text):
        meals.add("Empanadas & Arepas")
    if re.search(r"\b(jerk|jamaican)\b", full_text):
        meals.add("Jerk & Caribbean Stews")
    if re.search(r"\b(jollof|injera)\b", full_text):
        meals.add("Jollof & African Plates")

    # German Sausages
    if re.search(r"\b(bratwurst|brats|schnitzel|kielbasa|weisswurst|currywurst)\b", full_text):
        meals.add("Sausages, Brats & Schnitzel")

    # Breakfast
    breakfast_words_count = len(re.findall(r"\b(pancake|pancakes|waffle|waffles|omelet|omelets|eggs benedict|french toast)\b", full_text))
    if cuisine == "Breakfast" or breakfast_words_count >= 2 or (re.search(r"\b(brunch pub|breakfast club|pancake house)\b", name.lower())):
        meals.add("Breakfast & Brunch")

    # Fallbacks if no specific dishes parsed
    if not meals:
        defaults = {
            "Korean": ["K-BBQ & Bulgogi", "Bowls & Salads"],
            "Mediterranean": ["Gyros & Shawarma", "Falafel & Hummus Bowls"],
            "Middle Eastern": ["Gyros & Shawarma", "Falafel & Hummus Bowls"],
            "Barbecue": ["BBQ & Smoked", "Burgers & Sliders"],
            "Seafood": ["Seafood & Fish"],
            "Pizza": ["Pizza & Calzones"],
            "Italian": ["Pasta & Italian"],
            "Latin American": ["Empanadas & Arepas", "Steak & Chops"],
            "African": ["Jollof & African Plates", "Curry & Rice"],
            "Caribbean": ["Jerk & Caribbean Stews", "Wings & Chicken"],
            "German/European": ["Sausages, Brats & Schnitzel", "Subs & Sandwiches"],
            "Mexican": ["Tacos & Burritos"],
            "Japanese": ["Sushi & Poke", "Noodles & Ramen"],
            "Chinese": ["Noodles & Ramen", "Curry & Rice"],
            "Thai": ["Noodles & Ramen", "Curry & Rice"],
            "Vietnamese": ["Noodles & Ramen", "Subs & Sandwiches"],
            "Asian": ["Noodles & Ramen", "Curry & Rice"],
            "Sandwiches": ["Subs & Sandwiches"],
            "Health-Conscious": ["Bowls & Salads", "Coffee & Smoothies"],
            "Steak": ["Steak & Chops"],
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
        "Korean": "famous for sizzling table barbecue, authentic dolsot stone-pot bowls, and rich kimchi specialties.",
        "Mediterranean": "offering rotisserie shawarma, crisp falafel, gyro platters, and warm pita.",
        "Middle Eastern": "serving tender rotisserie shawarma, freshly fried falafel, and savory regional plates.",
        "Latin American": "serving authentic regional cuts, savory empanadas, and vibrant South American specialties.",
        "African": "serving fragrant stews, rich jollof rice, and traditional spiced entrees.",
        "Caribbean": "cooking up authentic jerk spices, tender slow-cooked curries, and tropical island flavors.",
        "German/European": "serving traditional hearty specialties, artisan sausages, and comforting European classics.",
        "Indian": "featuring aromatic curries, clay-oven tandoori classics, and freshly baked naan.",
        "Asian": "serving up bold wok specialties, traditional noodle dishes, and fresh regional plates.",
        "Chinese": "known for comforting wok-fired favorites, dumplings, and savory chef specials.",
        "Japanese": "specializing in fresh sushi, rich brothy ramen, and grilled teppanyaki dishes.",
        "Thai": "turning out vibrant stir-fries, coconut curries, and authentic pad Thai.",
        "Vietnamese": "famous for fragrant pho noodle soups, crispy spring rolls, and banh mi.",
        "Mexican": "serving sizzled fajitas, street-style tacos, and house-made salsas.",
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


def _fetch_single_query(api_key, query_text, lat, lng, query_intent=None):
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.id,places.displayName,places.formattedAddress,places.rating,"
            "places.userRatingCount,places.primaryType,places.types,places.editorialSummary,"
            "places.location,places.dineIn,places.takeout,places.delivery,places.businessStatus,"
            "places.priceLevel,places.reviews,places.servesBreakfast,places.servesBrunch,"
            "places.servesDinner,places.servesBeer,nextPageToken"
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
            for place in places:
                place["_query_intent"] = query_intent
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
        ("restaurant", None),
        ("dining tavern pub", None),
        ("breakfast brunch cafe diner", "Breakfast"),
        ("fast food takeout", None),
        ("pizza pizzeria", "Pizza"),
        ("mexican tacos cantina", "Mexican"),
        ("asian sushi ramen thai chinese vietnamese", "Asian"),
        ("korean bbq bulgogi bibimbap dolsot", "Korean"),
        ("mediterranean gyro greek falafel shawarma", "Mediterranean"),
        ("middle eastern halal shawarma kebab", "Middle Eastern"),
        ("latin american empanadas arepas", "Latin American"),
        ("african jollof ethiopian", "African"),
        ("caribbean jerk jamaican", "Caribbean"),
        ("german european schnitzel", "German/European"),
        ("indian curry tandoori", "Indian"),
        ("bbq barbecue smokehouse", "Barbecue"),
        ("seafood crab oysters", "Seafood"),
        ("steakhouse steak chophouse", "Steak"),
        ("sub deli sandwiches", "Sandwiches"),
        ("smoothies bowls salads healthy", "Health-Conscious"),
    ]

    raw_places = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [
            executor.submit(_fetch_single_query, api_key, q[0], lat, lng, q[1])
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
        raw_display_name = p.get("displayName", {}).get("text", "Unknown")
        primary_type = p.get("primaryType", "")
        types = p.get("types", [])
        editorial_summary = p.get("editorialSummary", {}).get("text", "")
        price_lvl = p.get("priceLevel", "")
        query_intent = p.get("_query_intent")

        serves_breakfast = p.get("servesBreakfast", False)
        serves_brunch = p.get("servesBrunch", False)
        serves_dinner = p.get("servesDinner", True)
        serves_beer = p.get("servesBeer", False)

        raw_reviews = p.get("reviews", [])
        reviews_snippets = []
        for r in raw_reviews:
            r_text = r.get("text", {}).get("text", "")
            if r_text:
                reviews_snippets.append(r_text)
        reviews_text = " ".join(reviews_snippets)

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
                reviews_text=reviews_text,
                query_intent=query_intent,
                serves_breakfast=serves_breakfast,
                serves_brunch=serves_brunch,
                serves_dinner=serves_dinner,
                serves_beer=serves_beer,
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
            "reviews_list": reviews_snippets,
            "address": addr,
            "phone": "",
            "lat": p_lat if p_lat is not None else lat,
            "lng": p_lng if p_lng is not None else lng,
            "open_now": True,
            "dine_in": "Dine-in" in service_type,
            "verified": is_verified,
        })

    return all_restaurants
