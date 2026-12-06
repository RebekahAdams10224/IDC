"""
Universal Restaurant Classifier & Google Places Search.
Features:
- Strict Breakfast Guard (taverns/pubs ignore generic Google servesBrunch booleans)
- Clean Brand Name Display (strips location suffixes from card titles)
- Disambiguation of Middle Eastern Grills (e.g., QBarbeQ -> Mediterranean/Halal)
- Brand Anchor Priority (Fish & Chicken / Seafood / Burgers / Taverns / Wings)
- Multi-field review frequency analysis with side-item disambiguation
- Complete dish-to-cuisine probabilistic binding
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import math
import re
from collections import Counter
import requests
import streamlit as st
from services.classifier_store import get_override, predict_from_learned_rules
from services.routing import extract_core_brand_name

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

CULINARY_LEXICON = {
    "Mediterranean": [
        "gyro", "gyros", "mediterranean", "greek", "souvlaki", "tzatziki", "pita",
        "falafel", "hummus", "shawarma", "kebab", "kabob", "qbarbeq", "qbarbeque", "q-barbe-q"
    ],
    "Middle Eastern": [
        "tashkent", "samarkand", "bukhara", "uzbek", "silk road", "middle eastern",
        "halal", "shawarma", "falafel", "kebab", "kabob", "hummus", "lebanese",
        "turkish", "persian", "iranian", "afghan", "plov", "shashlik", "manti", "samsa"
    ],
    "Latin American": [
        "argentin", "argentinean", "argentinian", "buenos aires", "patagonia", "empanada",
        "empanadas", "arepa", "arepas", "churrasco", "asado", "chimichurri", "peruvian",
        "ceviche", "colombian", "venezuelan", "cuban", "latin american", "brazilian", "rodizio"
    ],
    "African": [
        "african", "ethiopian", "injera", "suya", "jollof", "moroccan", "tagine",
        "somali", "senegalese", "west african", "east african", "nigerian", "doro wat"
    ],
    "Caribbean": [
        "caribbean", "jamaican", "kingston", "jerk chicken", "jerk", "haitian",
        "puerto rican", "mofongo", "trinidadian", "cubano", "plantain"
    ],
    "Korean": [
        "korean", "seoul", "kbbq", "k-bbq", "k bbq", "korean bbq", "bulgogi",
        "bibimbap", "kimchi", "soondubu", "galbi", "samgyeopsal", "kpot"
    ],
    "German/European": [
        "biergarten", "beer hall", "bavarian", "schnitzel", "bratwurst", "brats",
        "german", "irish pub", "british pub", "celtic pub", "creperie", "bistro", "pierogi"
    ],
    "Mexican": [
        "taqueria", "taco", "tacos", "burrito", "burritos", "cantina", "fajita",
        "fajitas", "enchilada", "enchiladas", "mexican", "carnitas", "tortilleria", "birria"
    ],
    "Indian": [
        "india", "indian", "curry", "masala", "tandoori", "tikka", "biryani",
        "naan", "dosa", "samosa", "paneer", "chaat"
    ],
    "Vietnamese": [
        "pho", "viet", "vietnamese", "banh mi", "saigon", "hanoi", "spring roll"
    ],
    "Thai": [
        "thai", "pad thai", "siam", "bangkok", "curry puff", "tom yum", "drunken noodles"
    ],
    "Japanese": [
        "sushi", "ramen", "japanese", "teriyaki", "hibachi", "poke", "sashimi",
        "yakitori", "udon", "izakaya", "tokyo", "tonkotsu"
    ],
    "Chinese": [
        "chinese", "dim sum", "dumpling", "dumplings", "szechuan", "cantonese",
        "shanghai", "mandarin", "chow mein", "lo mein", "wok"
    ],
    "Pizza": [
        "pizzeria", "pizza", "pizzas", "calzone", "calzones", "wood-fired", "deep-dish"
    ],
    "Italian": [
        "trattoria", "ristorante", "italian", "italiano", "pasta", "lasagna", "spaghetti", "risotto"
    ],
    "Barbecue": [
        "smokehouse", "pitmaster", "smoked meats", "rib shack",
        "brisket", "pulled pork", "barbecue", "barbeque", "bbq", "city barbecue"
    ],
    "Steak": [
        "steakhouse", "chophouse", "prime rib house", "filet mignon", "ribeye steak"
    ],
    "Seafood": [
        "seafood", "fish market", "oyster bar", "crab shack", "lobster pot", "crawfish boil", "fried catfish", "fried fish"
    ],
    "Sandwiches": [
        "deli", "sandwiches", "sandwich", "sub shop", "subs", "hoagies", "panini", "cheesesteak"
    ],
    "Breakfast": [
        "pancake house", "waffle house", "pancakes", "waffles", "breakfast club", "diner", "first watch", "bagel"
    ],
    "Cafe": [
        "cafe", "coffee", "roasters", "espresso", "bakery", "patisserie", "pastries"
    ],
    "Health-Conscious": [
        "salad", "salads", "smoothie", "smoothies", "acai", "grain bowl", "clean eatz", "organic", "juice bar"
    ],
}


def score_text_frequency(corpus, lexicon):
    corpus_clean = f" {corpus.lower()} "
    scores = Counter()
    for category, terms in lexicon.items():
        for term in terms:
            count = len(re.findall(r"\b" + re.escape(term) + r"\b", corpus_clean))
            if count > 0:
                weight = 3 if " " in term or "-" in term else 1
                scores[category] += count * weight
    return scores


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
    name_clean = name.lower()
    summary_clean = (editorial_summary or "").lower()
    reviews_clean = (reviews_text or "").lower()
    types_list = [primary_type] + (types or [])
    types_clean = [t.lower() for t in types_list if t]

    cuisine = None
    meals = set()

    # -------------------------------------------------------------
    # STAGE 0: CORE BRAND ANCHORS (Highest Priority)
    # -------------------------------------------------------------
    is_qbarbeq = bool(re.search(r"\b(qbarbeq|qbarbeque|q\s*-\s*barbe\s*-\s*q|q\s+barbe\s+q)\b", name_clean))
    is_mediterranean_brand = bool(
        re.search(r"\b(gyro|gyros|mediterranean|greek|souvlaki|pita house|falafel|shawarma)\b", name_clean)
        or is_qbarbeq
    )
    is_bbq_brand = bool(
        re.search(r"\b(barbeque|barbecue|bbq|smokehouse|pitmaster|rib shack|city barbecue)\b", name_clean)
        and not is_qbarbeq
        and not re.search(r"\b(korean|k-bbq|kbbq|k\s+bbq)\b", name_clean)
    )
    is_fish_and_chicken = bool(re.search(r"\bfish\s*(&|and|\+)\s*(chicken|grill|chips)\b", name_clean))
    is_seafood_brand = bool(re.search(r"\b(seafood|fish market|crab|lobster|oyster|crawfish|catfish|shrimp)\b", name_clean))
    is_korean_name = bool(re.search(r"\b(korean|k-bbq|kbbq|k\s+bbq|kpot|k-pot|seoul|bulgogi|bibimbap)\b", name_clean))
    
    # Dedicated Breakfast Concept in Title (e.g. The Brunch Pub, First Watch, Pancake House)
    is_explicit_breakfast_name = bool(
        re.search(r"\b(brunch pub|breakfast club|pancake house|waffle house|pancakes|waffles|crepe|creperie|bagel|bagels)\b", name_clean)
        or (re.search(r"\b(brunch|breakfast)\b", name_clean) and not re.search(r"\b(tavern|taphouse|tap house|alehouse|ale house|sports bar)\b", name_clean))
    )
    
    is_pizza_name = bool(re.search(r"\b(pizza|pizzeria|pizzas|calzone)\b", name_clean))
    is_wings_name = bool(re.search(r"\b(wings|wing|tender|tenders|fried chicken|hot chicken|wingstop|roosters|frickers|raising cane|buffalo wild)\b", name_clean))
    is_burger_name = bool(re.search(r"\b(burger|burgers|slider|sliders|smashburger)\b", name_clean))
    
    # Tavern / Pub Detection (e.g., Olde Village Tavern, Archer's Tavern, Stone House Tavern)
    is_tavern_name = bool(re.search(r"\b(tavern|pub|taphouse|tap house|alehouse|ale house|beer house|brewhouse|brewery|saloon|bar and grill|bar & grill|sports bar|draft house|beer hall|grille|gastropub)\b", name_clean))

    if is_qbarbeq or is_mediterranean_brand:
        cuisine = "Mediterranean"
        meals.add("Gyros & Shawarma")
        meals.add("Falafel & Hummus Bowls")
    elif is_bbq_brand:
        cuisine = "Barbecue"
        meals.add("BBQ & Smoked")
    elif is_fish_and_chicken:
        cuisine = "Seafood"
        meals.add("Seafood & Fish")
        meals.add("Wings & Chicken")
        meals.add("Tenders & Fried Chicken")
    elif is_seafood_brand:
        cuisine = "Seafood"
        meals.add("Seafood & Fish")
    elif is_korean_name:
        cuisine = "Korean"
        meals.add("K-BBQ & Bulgogi")
    elif is_explicit_breakfast_name:
        cuisine = "Breakfast"
        meals.add("Breakfast & Brunch")
    elif is_pizza_name:
        cuisine = "Pizza"
        meals.add("Pizza & Calzones")
    elif is_wings_name:
        cuisine = "American"
        meals.add("Wings & Chicken")
        if re.search(r"\b(tender|tenders)\b", name_clean):
            meals.add("Tenders & Fried Chicken")
    elif is_burger_name:
        cuisine = "American"
        meals.add("Burgers & Sliders")
    elif is_tavern_name:
        if re.search(r"\b(irish|celtic|dublin|british|londoner|bavarian|german)\b", name_clean):
            cuisine = "German/European"
        else:
            cuisine = "American"
            meals.add("Burgers & Sliders")

    # -------------------------------------------------------------
    # STAGE 1: Brand Lexicon Name Search
    # -------------------------------------------------------------
    if not cuisine:
        name_scores = score_text_frequency(name_clean, CULINARY_LEXICON)
        if name_scores:
            top_c, top_score = name_scores.most_common(1)[0]
            if top_score >= 1:
                cuisine = top_c

    # -------------------------------------------------------------
    # STAGE 2: Specific Google Place Types
    # -------------------------------------------------------------
    if not cuisine:
        if primary_type in SPECIFIC_GOOGLE_TYPE_TO_CUISINE:
            cuisine = SPECIFIC_GOOGLE_TYPE_TO_CUISINE[primary_type]
        else:
            for t in types_clean:
                if t in SPECIFIC_GOOGLE_TYPE_TO_CUISINE:
                    cuisine = SPECIFIC_GOOGLE_TYPE_TO_CUISINE[t]
                    break

    # -------------------------------------------------------------
    # STAGE 3: Multi-Review Term Frequency Scoring
    # -------------------------------------------------------------
    combined_text = f"{summary_clean} {reviews_clean}".strip()
    if not cuisine and combined_text:
        review_scores = score_text_frequency(combined_text, CULINARY_LEXICON)
        if review_scores:
            top_c, top_count = review_scores.most_common(1)[0]
            if top_count >= 2:
                cuisine = top_c

    # -------------------------------------------------------------
    # STAGE 4: Search Provenance
    # -------------------------------------------------------------
    if not cuisine and query_intent:
        cuisine = query_intent

    # -------------------------------------------------------------
    # STAGE 5: Machine Learning Model
    # -------------------------------------------------------------
    if not cuisine:
        pred_c, pred_m = predict_from_learned_rules(
            name, primary_type, types, editorial_summary, reviews_text
        )
        if pred_c:
            cuisine = pred_c
        if pred_m:
            meals.update(pred_m)

    # -------------------------------------------------------------
    # STAGE 6: Broad Google Place Types
    # -------------------------------------------------------------
    if not cuisine:
        if any(t in ["brewery", "pub", "bar_and_grill", "american_restaurant", "diner"] for t in types_clean):
            cuisine = "American"
            meals.add("Burgers & Sliders")

    for t in types_clean:
        if t in GOOGLE_TYPE_TO_MEAL:
            # Prevent generic types from polluting taverns with breakfast
            if GOOGLE_TYPE_TO_MEAL[t] == "Breakfast & Brunch" and is_tavern_name:
                continue
            meals.add(GOOGLE_TYPE_TO_MEAL[t])

    # -------------------------------------------------------------
    # STAGE 7: Multi-Signal Dish Detection
    # -------------------------------------------------------------
    full_corpus = f"{name_clean} {summary_clean} {reviews_clean}"

    if re.search(r"\b(gyro|gyros|shawarma|kebab|kabobs|kebab|skewer|skewers|plov|shashlik)\b", full_corpus) or cuisine in ["Mediterranean", "Middle Eastern"]:
        meals.add("Gyros & Shawarma")
    if re.search(r"\b(falafel|hummus|tzatziki|baba ganoush|tabbouleh)\b", full_corpus):
        meals.add("Falafel & Hummus Bowls")

    if (re.search(r"\b(brisket|pulled pork|smoked ribs|rib rack|pork ribs|burnt ends|smokehouse)\b", full_corpus) or cuisine == "Barbecue") and cuisine not in ["Mediterranean", "Middle Eastern"]:
        meals.add("BBQ & Smoked")

    if re.search(r"\b(fish|seafood|catfish|shrimp|crab|lobster|oysters|oyster|clam|whiting|perch|cod|salmon|calamari|fish and chips|fish sandwich)\b", full_corpus) or cuisine == "Seafood":
        meals.add("Seafood & Fish")

    if re.search(r"\b(pizza|pizzas|calzone|calzones)\b", full_corpus) or cuisine == "Pizza":
        meals.add("Pizza & Calzones")

    if re.search(r"\b(pasta|spaghetti|lasagna|fettuccine|ravioli|gnocchi|penne|ziti|tortellini)\b", full_corpus) or cuisine == "Italian":
        meals.add("Pasta & Italian")

    if re.search(r"\b(wing|wings|buffalo wings)\b", full_corpus):
        meals.add("Wings & Chicken")
    if re.search(r"\b(tender|tenders|fried chicken|chicken tenders)\b", full_corpus):
        meals.add("Tenders & Fried Chicken")
    if re.search(r"\b(sub|subs|hoagie|hoagies|cheesesteak|panini|sandwich|sandwiches)\b", full_corpus):
        meals.add("Subs & Sandwiches")
    if re.search(r"\b(burger|burgers|slider|sliders|cheeseburger)\b", full_corpus):
        meals.add("Burgers & Sliders")
    if re.search(r"\b(steak|steaks|ribeye|prime rib|sirloin|filet mignon|chops|pork chops)\b", full_corpus):
        meals.add("Steak & Chops")
    if re.search(r"\b(taco|tacos|burrito|burritos|carnitas|fajitas)\b", full_corpus):
        meals.add("Tacos & Burritos")
    if re.search(r"\b(sushi|poke|sashimi|nigiri)\b", full_corpus):
        meals.add("Sushi & Poke")
    if re.search(r"\b(ramen|pho|noodle|noodles|pad thai|lo mein)\b", full_corpus):
        meals.add("Noodles & Ramen")
    if re.search(r"\b(bulgogi|kbbq|k-bbq|korean bbq)\b", full_corpus):
        meals.add("K-BBQ & Bulgogi")
    if re.search(r"\b(jerk|jamaican)\b", full_corpus):
        meals.add("Jerk & Caribbean Stews")
    if re.search(r"\b(jollof|injera)\b", full_corpus):
        meals.add("Jollof & African Plates")
    if re.search(r"\b(empanada|empanadas|arepa|arepas)\b", full_corpus):
        meals.add("Empanadas & Arepas")

    # -------------------------------------------------------------
    # STRICT BREAKFAST GUARD:
    # A tavern, pub, sports bar, or smokehouse NEVER gets "Breakfast & Brunch"
    # just because Google reports servesBrunch=True or someone mentions a brunch drink.
    # It requires actual morning foods (pancakes, waffles, omelets, benedict) mentioned in reviews.
    # -------------------------------------------------------------
    count_morning_items = len(re.findall(r"\b(pancake|pancakes|waffle|waffles|omelet|omelets|eggs benedict|french toast)\b", full_corpus))
    is_dedicated_breakfast_concept = cuisine in ["Breakfast", "Cafe"] or is_explicit_breakfast_name

    if is_dedicated_breakfast_concept:
        meals.add("Breakfast & Brunch")
    elif is_tavern_name or cuisine in ["Barbecue", "Steak", "Seafood"]:
        # Only add if actual morning breakfast foods are repeatedly reviewed
        if count_morning_items >= 2:
            meals.add("Breakfast & Brunch")
    else:
        if count_morning_items >= 1 or ((serves_breakfast or serves_brunch) and re.search(r"\b(breakfast|brunch)\b", full_corpus)):
            meals.add("Breakfast & Brunch")

    # German/European Sausages:
    if re.search(r"\b(bratwurst|brats|schnitzel|kielbasa|weisswurst|currywurst)\b", full_corpus):
        meals.add("Sausages, Brats & Schnitzel")

    # -------------------------------------------------------------
    # STAGE 8: Bayesian Binding (Dishes reinforce Cuisine if unassigned)
    # -------------------------------------------------------------
    if not cuisine:
        if "Gyros & Shawarma" in meals or "Falafel & Hummus Bowls" in meals:
            cuisine = "Mediterranean"
        elif "BBQ & Smoked" in meals:
            cuisine = "Barbecue"
        elif "Seafood & Fish" in meals:
            cuisine = "Seafood"
        elif "Sushi & Poke" in meals:
            cuisine = "Japanese"
        elif "Tacos & Burritos" in meals:
            cuisine = "Mexican"
        elif "K-BBQ & Bulgogi" in meals:
            cuisine = "Korean"
        elif "Jerk & Caribbean Stews" in meals:
            cuisine = "Caribbean"
        elif "Jollof & African Plates" in meals:
            cuisine = "African"
        elif "Empanadas & Arepas" in meals:
            cuisine = "Latin American"
        elif "Pasta & Italian" in meals:
            cuisine = "Italian"
        elif "Pizza & Calzones" in meals:
            cuisine = "Pizza"
        else:
            cuisine = "American"

    if not meals:
        defaults = {
            "Mediterranean": ["Gyros & Shawarma", "Falafel & Hummus Bowls"],
            "Middle Eastern": ["Gyros & Shawarma", "Falafel & Hummus Bowls"],
            "Barbecue": ["BBQ & Smoked", "Burgers & Sliders"],
            "Seafood": ["Seafood & Fish"],
            "Pizza": ["Pizza & Calzones"],
            "Italian": ["Pasta & Italian"],
            "Latin American": ["Empanadas & Arepas", "Steak & Chops"],
            "African": ["Jollof & African Plates", "Curry & Rice"],
            "Caribbean": ["Jerk & Caribbean Stews", "Wings & Chicken"],
            "Korean": ["K-BBQ & Bulgogi", "Bowls & Salads"],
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
        "Mediterranean": "offering rotisserie shawarma, crisp falafel, gyro platters, and warm pita.",
        "Middle Eastern": "serving tender rotisserie shawarma, freshly fried falafel, and savory regional plates.",
        "Latin American": "serving authentic regional cuts, savory empanadas, and vibrant South American specialties.",
        "African": "serving fragrant stews, rich jollof rice, and traditional spiced entrees.",
        "Caribbean": "cooking up authentic jerk spices, tender slow-cooked curries, and tropical island flavors.",
        "Korean": "famous for sizzling table barbecue, rich kimchi stews, and savory bibimbap bowls.",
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
        ("korean bbq bulgogi", "Korean"),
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
        clean_name = clean_display_brand_name(raw_display_name, formatted_address=addr)

        override = get_override(place_id, clean_name, address=addr)
        if override:
            cuisine = override["cuisine"]
            meal_types = override.get("meal_types", [override.get("meal_type")])
            is_verified = True
        else:
            cuisine, meal_types = classify_restaurant(
                clean_name,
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
            clean_name,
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
            clean_name,
            cuisine,
            service_type,
            rating,
            reviews_count,
            editorial_summary,
        )

        all_restaurants.append({
            "place_id": place_id,
            "name": clean_name,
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
