"""
Dual Persistence & Scikit-Learn Machine Learning Engine.
Pre-seeds global culinary knowledge so the model is accurate worldwide
out-of-the-box without requiring per-city calibration.
"""

import json
import os
import re
import pickle
from config import ALL_CUISINES, ALL_MEAL_TYPES

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
OVERRIDES_FILE = os.path.join(BASE_DIR, "overrides.json")
SAMPLES_FILE = os.path.join(BASE_DIR, "verified_samples.json")
MODEL_FILE = os.path.join(BASE_DIR, "cuisine_model.pkl")

STOP_WORDS = {
    "the", "and", "restaurant", "grill", "bar", "kitchen", "cafe", "house",
    "food", "co", "company", "llc", "inc", "of", "in", "at", "a", "an", "to",
    "for", "on", "with", "by", "from", "is", "are", "dine", "local", "place",
    "good", "great", "ordered", "service", "friendly", "went", "always"
}

GENERIC_NAMES = {"corner", "main", "village", "market", "pub", "bar", "table", "eats"}

# Baseline pre-seeded global training data across all 24 cuisines
GLOBAL_SEED_SAMPLES = [
    # Middle Eastern & Central Asian / Silk Road
    {"name": "Restaurant Tashkent", "cuisine": "Middle Eastern", "text": "tashkent uzbek samarkand plov shashlik samsa lagman halal central asian middle eastern"},
    {"name": "Beirut Halal Grill", "cuisine": "Middle Eastern", "text": "beirut shawarma gyro falafel hummus kebab kabob halal lebanese arabic pita"},
    {"name": "Istanbul Kebab House", "cuisine": "Middle Eastern", "text": "istanbul turkish doner kebab baklava middle eastern"},
    # Latin American
    {"name": "Buenos Aires Artisan Grill", "cuisine": "Latin American", "text": "buenos aires argentinean argentinian empanadas asado chimichurri churrasco steak pampa"},
    {"name": "El Rincon Arepas", "cuisine": "Latin American", "text": "arepas empanadas tequenos venezuelan colombian ceviche peruvian latin"},
    {"name": "Fogo Churrascaria", "cuisine": "Latin American", "text": "brazilian rodizio churrasco picanha latin american"},
    # African
    {"name": "Addis Ababa Ethiopian", "cuisine": "African", "text": "ethiopian injera tibs doro wat african stew lentils"},
    {"name": "Lagos Jollof Spot", "cuisine": "African", "text": "jollof rice suya egusi fufu nigerian ghanaian west african"},
    {"name": "Marrakech Moroccan", "cuisine": "African", "text": "moroccan tagine couscous harira north african"},
    # Caribbean
    {"name": "Kingston Jerk Island", "cuisine": "Caribbean", "text": "jamaican jerk chicken oxtail curry goat plantains caribbean roti"},
    {"name": "San Juan Mofongo", "cuisine": "Caribbean", "text": "puerto rican mofongo tostones pernil caribbean"},
    # Korean
    {"name": "Seoul KBBQ House", "cuisine": "Korean", "text": "korean bbq kbbq bulgogi bibimbap kimchi soondubu galbi seoul"},
    {"name": "K-Town Chicken", "cuisine": "Korean", "text": "korean fried chicken tteokbokki kimchi"},
    # German / European
    {"name": "Bavarian Beer Hall", "cuisine": "German/European", "text": "bavarian schnitzel bratwurst pretzel sauerkraut biergarten german european"},
    {"name": "Warsaw Pierogi Kitchen", "cuisine": "German/European", "text": "polish pierogi kielbasa cabbage roll european"},
    # Asian General / East Asian
    {"name": "Golden Wok", "cuisine": "Asian", "text": "asian wok stir fry lo mein fried rice pan asian"},
    {"name": "Boba Tea & Bites", "cuisine": "Asian", "text": "boba bubble tea milk tea asian street food"},
    # Japanese
    {"name": "Tokyo Sushi & Ramen", "cuisine": "Japanese", "text": "japanese sushi ramen tonkotsu sashimi poke tempura udon tokyo"},
    {"name": "Kyoto Hibachi", "cuisine": "Japanese", "text": "hibachi teppanyaki teriyaki japanese steakhouse"},
    # Thai
    {"name": "Bangkok Thai Kitchen", "cuisine": "Thai", "text": "thai pad thai green curry tom yum bangkok drunken noodles"},
    # Vietnamese
    {"name": "Saigon Pho Noodle", "cuisine": "Vietnamese", "text": "vietnamese pho banh mi spring rolls saigon hanoi broth"},
    # Chinese
    {"name": "Shanghai Dim Sum", "cuisine": "Chinese", "text": "chinese dim sum dumplings szechuan kung pao wonton shanghai"},
    # Indian
    {"name": "Taj Mahal Curry House", "cuisine": "Indian", "text": "indian curry tikka masala tandoori naan biryani samosa paneer"},
    # Mexican
    {"name": "Taqueria El Sol", "cuisine": "Mexican", "text": "taqueria tacos burrito carnitas enchiladas fajitas cantina mexican"},
    # Italian
    {"name": "Trattoria Roma", "cuisine": "Italian", "text": "italian pasta lasagna spaghetti risotto parmigiana trattoria"},
    # Pizza
    {"name": "Neapolitan Pizzeria", "cuisine": "Pizza", "text": "pizza pizzeria calzone crust wood fired slice pie"},
    # Barbecue
    {"name": "Smoked Rib Shack", "cuisine": "Barbecue", "text": "bbq barbecue smokehouse brisket pulled pork smoked ribs pitmaster"},
    # Seafood
    {"name": "Harbor Seafood Boil", "cuisine": "Seafood", "text": "seafood fresh fish crab lobster oysters shrimp clam chowder boil"},
    # Steak
    {"name": "Prime Cut Steakhouse", "cuisine": "Steak", "text": "steakhouse steak chophouse prime rib ribeye filet mignon butcher"},
    # Sandwiches
    {"name": "Metro Deli & Subs", "cuisine": "Sandwiches", "text": "deli sandwiches subs hoagies paninis pastrami reuben"},
    # Breakfast
    {"name": "Sunny Day Pancake Diner", "cuisine": "Breakfast", "text": "breakfast pancakes waffles omelet brunch diner french toast eggs"},
    # Cafe
    {"name": "Roastery Coffee & Pastry", "cuisine": "Cafe", "text": "cafe coffee roasters espresso bakery pastries latte croissant"},
    # Health-Conscious
    {"name": "Green Vitality Bowls", "cuisine": "Health-Conscious", "text": "salad grain bowl acai smoothie clean organic healthy cold pressed"},
    # American
    {"name": "Tavern Burger & Tap", "cuisine": "American", "text": "american burgers sliders craft draft wings comfort bar grill"},
]


def normalize_brand(name):
    clean = re.sub(r"[#\-\d].*$", "", name).strip().lower()
    clean = re.sub(r"[^\w\s]", "", clean).strip()
    tokens = clean.split()
    if len(tokens) == 1 and tokens[0] in GENERIC_NAMES:
        return name.lower().strip()
    return clean


def load_overrides():
    if not os.path.exists(OVERRIDES_FILE):
        return {}
    try:
        with open(OVERRIDES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def load_samples():
    if not os.path.exists(SAMPLES_FILE):
        try:
            with open(SAMPLES_FILE, "w", encoding="utf-8") as f:
                json.dump(GLOBAL_SEED_SAMPLES, f, indent=2)
            return GLOBAL_SEED_SAMPLES
        except Exception:
            return GLOBAL_SEED_SAMPLES
    try:
        with open(SAMPLES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if data else GLOBAL_SEED_SAMPLES
    except Exception:
        return GLOBAL_SEED_SAMPLES


def build_feature_text(name, primary_type, types, summary="", reviews_text=""):
    name_tokens = [w for w in re.findall(r"\b[a-zA-Z]{2,}\b", (name or "").lower()) if w not in STOP_WORDS]
    cleaned_types = [t.replace("_", " ") for t in ([primary_type] + (types or [])) if t]
    summary_clean = summary.lower() if summary and summary.lower() != "nan" else ""
    reviews_clean = re.sub(r"\s+", " ", (reviews_text or "").lower()).strip()
    return f"{' '.join(name_tokens)} {' '.join(cleaned_types)} {summary_clean} {reviews_clean}".strip()


def retrain_model_from_samples():
    samples = load_samples()
    if len(samples) < 5:
        return None

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import SGDClassifier
        from sklearn.pipeline import Pipeline

        texts = [s["text"] for s in samples]
        y = [s["cuisine"] for s in samples]

        if len(set(y)) < 2:
            return None

        pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
            ("clf", SGDClassifier(loss="log_loss", penalty="l2", alpha=1e-3, random_state=42, max_iter=1000))
        ])

        pipeline.fit(texts, y)

        with open(MODEL_FILE, "wb") as f:
            pickle.dump(pipeline, f)
        return pipeline
    except Exception as e:
        print(f"Error training model: {e}")
        return None


def get_model():
    if not os.path.exists(MODEL_FILE):
        return retrain_model_from_samples()
    try:
        with open(MODEL_FILE, "rb") as f:
            return pickle.load(f)
    except Exception:
        return retrain_model_from_samples()


def save_override(
    place_id,
    name,
    cuisine,
    meal_types,
    primary_type="",
    types=None,
    summary="",
    reviews_text=""
):
    """
    Saves verified ground truth and retrains the global machine learning pipeline.
    """
    if isinstance(meal_types, str):
        meal_types = [meal_types]

    clean_brand = normalize_brand(name)

    overrides = load_overrides()
    entry = {
        "name": name,
        "clean_name": clean_brand,
        "cuisine": cuisine,
        "meal_types": meal_types,
        "verified": True,
    }
    overrides[place_id] = entry
    overrides[f"brand::{clean_brand}"] = entry

    with open(OVERRIDES_FILE, "w", encoding="utf-8") as f:
        json.dump(overrides, f, indent=2)

    feature_text = build_feature_text(name, primary_type, types, summary, reviews_text)
    samples = load_samples()
    samples.append({
        "place_id": place_id,
        "name": name,
        "cuisine": cuisine,
        "meal_types": meal_types,
        "text": feature_text
    })

    with open(SAMPLES_FILE, "w", encoding="utf-8") as f:
        json.dump(samples, f, indent=2)

    retrain_model_from_samples()


def get_override(place_id, name):
    overrides = load_overrides()
    if place_id in overrides:
        entry = overrides[place_id]
        if "meal_type" in entry and "meal_types" not in entry:
            entry["meal_types"] = [entry["meal_type"]]
        return entry

    clean_brand = normalize_brand(name)
    brand_key = f"brand::{clean_brand}"
    if brand_key in overrides:
        entry = overrides[brand_key]
        if "meal_type" in entry and "meal_types" not in entry:
            entry["meal_types"] = [entry["meal_type"]]
        return entry

    return None


def predict_from_learned_rules(name, primary_type, types, summary="", reviews_text=""):
    model = get_model()
    if not model:
        return None, []

    feature_text = build_feature_text(name, primary_type, types, summary, reviews_text)
    if not feature_text.strip():
        return None, []

    try:
        probs = model.predict_proba([feature_text])[0]
        classes = model.classes_
        max_idx = probs.argmax()
        top_prob = probs[max_idx]
        predicted_cuisine = classes[max_idx]

        # 40% confidence threshold on 24 classes is strong signal
        if top_prob >= 0.40:
            return predicted_cuisine, []
    except Exception:
        pass

    return None, []
