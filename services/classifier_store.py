"""
Dual Persistence & Scikit-Learn Active Learning Engine.
Integrates balanced multi-class logistic regression, TF-IDF feature weighting,
prediction attribution diagnostics, synthetic data augmentation, and instant retraining.
"""

import json
import os
import pickle
import re
from config import ALL_CUISINES, ALL_MEAL_TYPES
from services.routing import extract_core_brand_name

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

# Pre-seeded training baseline covering all 24 cuisines
GLOBAL_SEED_SAMPLES = [
    # Middle Eastern & Central Asian
    {"name": "Restaurant Tashkent", "cuisine": "Middle Eastern", "text": "tashkent uzbek samarkand plov shashlik samsa lagman halal central asian middle eastern"},
    {"name": "Beirut Halal Grill", "cuisine": "Middle Eastern", "text": "beirut shawarma gyro falafel hummus kebab kabob halal lebanese arabic pita middle eastern"},
    {"name": "Istanbul Kebab House", "cuisine": "Middle Eastern", "text": "istanbul turkish doner kebab baklava middle eastern mediterranean halal"},
    # Mediterranean
    {"name": "Santorini Greek Taverna", "cuisine": "Mediterranean", "text": "greek taverna gyros souvlaki tzatziki pita spanakopita mediterranean kalamata"},
    {"name": "Pita Olive Grill", "cuisine": "Mediterranean", "text": "mediterranean falafel hummus gyro platter greek salad olive oil shawarma"},
    # Latin American
    {"name": "Buenos Aires Artisan Grill", "cuisine": "Latin American", "text": "buenos aires argentinean argentinian empanadas asado chimichurri churrasco steak pampa latin"},
    {"name": "El Rincon Arepas", "cuisine": "Latin American", "text": "arepas empanadas tequenos venezuelan colombian ceviche peruvian latin american"},
    {"name": "Fogo Churrascaria", "cuisine": "Latin American", "text": "brazilian rodizio churrasco picanha steakhouse latin american"},
    # African
    {"name": "Addis Ababa Ethiopian", "cuisine": "African", "text": "ethiopian injera tibs doro wat african stew lentils berbere"},
    {"name": "Lagos Jollof Spot", "cuisine": "African", "text": "jollof rice suya egusi fufu nigerian ghanaian west african"},
    {"name": "Marrakech Moroccan Tagine", "cuisine": "African", "text": "moroccan tagine couscous harira lamb north african"},
    # Caribbean
    {"name": "Kingston Jerk Island", "cuisine": "Caribbean", "text": "jamaican jerk chicken oxtail curry goat plantains caribbean roti"},
    {"name": "San Juan Mofongo", "cuisine": "Caribbean", "text": "puerto rican mofongo tostones pernil caribbean cuban"},
    # Korean
    {"name": "Seoul KBBQ House", "cuisine": "Korean", "text": "korean bbq kbbq bulgogi bibimbap kimchi soondubu galbi seoul dolsot"},
    {"name": "K-Town Crispy Chicken", "cuisine": "Korean", "text": "korean fried chicken tteokbokki kimchi spicy gochujang"},
    # German / European
    {"name": "Bavarian Beer Hall", "cuisine": "German/European", "text": "bavarian schnitzel bratwurst pretzel sauerkraut biergarten german european"},
    {"name": "Warsaw Pierogi Kitchen", "cuisine": "German/European", "text": "polish pierogi kielbasa cabbage roll european strudel"},
    # Asian
    {"name": "Golden Dragon Pan-Asian", "cuisine": "Asian", "text": "asian wok stir fry lo mein fried rice pan asian noodle bowl"},
    {"name": "Boba Tea & Street Bites", "cuisine": "Asian", "text": "boba bubble tea milk tea asian street food dumplings"},
    # Japanese
    {"name": "Tokyo Sushi & Ramen", "cuisine": "Japanese", "text": "japanese sushi ramen tonkotsu sashimi poke tempura udon tokyo nigiri"},
    {"name": "Kyoto Hibachi Steakhouse", "cuisine": "Japanese", "text": "hibachi teppanyaki teriyaki japanese steakhouse miso"},
    # Thai
    {"name": "Bangkok Thai Kitchen", "cuisine": "Thai", "text": "thai pad thai green curry tom yum bangkok drunken noodles panang"},
    {"name": "Siam Orchid Thai", "cuisine": "Thai", "text": "thai curry pad see ew massaman spring roll satay bangkok"},
    # Vietnamese
    {"name": "Saigon Pho Noodle House", "cuisine": "Vietnamese", "text": "vietnamese pho banh mi spring rolls saigon hanoi broth vermicelli"},
    # Chinese
    {"name": "Shanghai Dim Sum & Dumpling", "cuisine": "Chinese", "text": "chinese dim sum dumplings szechuan kung pao wonton shanghai cantonese"},
    {"name": "Szechuan Gourmet", "cuisine": "Chinese", "text": "szechuan chinese mapo tofu dan dan noodles wok fiery spicy"},
    # Indian
    {"name": "Taj Mahal Curry House", "cuisine": "Indian", "text": "indian curry tikka masala tandoori naan biryani samosa paneer vindaloo"},
    # Mexican
    {"name": "Taqueria El Sol", "cuisine": "Mexican", "text": "taqueria tacos burrito carnitas enchiladas fajitas cantina mexican birria"},
    # Italian
    {"name": "Trattoria Roma", "cuisine": "Italian", "text": "italian pasta lasagna spaghetti risotto parmigiana trattoria bolognese fettuccine"},
    # Pizza
    {"name": "Neapolitan Wood-Fired Pizzeria", "cuisine": "Pizza", "text": "pizza pizzeria calzone crust wood fired slice pie marinara mozzarella"},
    # Barbecue
    {"name": "Smoked Pitmaster BBQ", "cuisine": "Barbecue", "text": "bbq barbecue smokehouse brisket pulled pork smoked ribs pitmaster burnt ends"},
    # Seafood
    {"name": "Harbor Seafood & Crab Shack", "cuisine": "Seafood", "text": "seafood fresh fish crab lobster oysters shrimp clam chowder boil catfish"},
    # Steak
    {"name": "Prime Cut Chophouse", "cuisine": "Steak", "text": "steakhouse steak chophouse prime rib ribeye filet mignon butcher sirloin"},
    # Sandwiches
    {"name": "Metro Deli & Subs", "cuisine": "Sandwiches", "text": "deli sandwiches subs hoagies paninis pastrami reuben cheesesteak club"},
    # Breakfast
    {"name": "Sunny Day Pancake Diner", "cuisine": "Breakfast", "text": "breakfast pancakes waffles omelet brunch diner french toast eggs benedict"},
    # Cafe
    {"name": "Roastery Coffee & Pastry Lab", "cuisine": "Cafe", "text": "cafe coffee roasters espresso bakery pastries latte croissant cappuccino"},
    # Health-Conscious
    {"name": "Green Vitality Bowls & Salads", "cuisine": "Health-Conscious", "text": "salad grain bowl acai smoothie clean organic healthy cold pressed protein"},
    # American
    {"name": "Tavern Burger & Taphouse", "cuisine": "American", "text": "american burgers sliders craft draft wings comfort bar grill pub gastropub"},
]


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
    """
    Synthesizes training text giving highest token weight to brand name and primary types,
    followed by editorial summaries and cleaned customer reviews.
    """
    name_tokens = [w for w in re.findall(r"\b[a-zA-Z]{2,}\b", (name or "").lower()) if w not in STOP_WORDS]
    name_rep = (" " + " ".join(name_tokens)) * 3

    primary_clean = primary_type.replace("_", " ").lower() if primary_type else ""
    primary_rep = (" " + primary_clean) * 3

    cleaned_types = " ".join([t.replace("_", " ").lower() for t in (types or []) if t])
    summary_clean = summary.lower() if summary and str(summary).lower() != "nan" else ""
    reviews_clean = re.sub(r"\s+", " ", (reviews_text or "").lower()).strip()

    return f"{name_rep} {primary_rep} {cleaned_types} {summary_clean} {reviews_clean}".strip()


def retrain_model_from_samples():
    """
    Trains a balanced Logistic Regression pipeline with sublinear TF-IDF scaling.
    Recalibrates probability outputs across all active cuisines.
    """
    samples = load_samples()
    if len(samples) < 5:
        return None

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline

        texts = [s["text"] for s in samples]
        y = [s["cuisine"] for s in samples]

        if len(set(y)) < 2:
            return None

        pipeline = Pipeline([
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    min_df=1,
                    sublinear_tf=True,
                    stop_words="english",
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    C=2.0,
                    max_iter=1000,
                    class_weight="balanced",
                    solver="liblinear",
                    random_state=42,
                ),
            ),
        ])

        pipeline.fit(texts, y)

        with open(MODEL_FILE, "wb") as f:
            pickle.dump(pipeline, f)
        return pipeline
    except Exception as e:
        print(f"Error training cuisine model: {e}")
        return None


def get_model():
    if not os.path.exists(MODEL_FILE):
        return retrain_model_from_samples()
    try:
        with open(MODEL_FILE, "rb") as f:
            return pickle.load(f)
    except Exception:
        return retrain_model_from_samples()


def predict_from_learned_rules(name, primary_type, types, summary="", reviews_text="", confidence_threshold=0.35):
    """
    Returns (predicted_cuisine, confidence_score) if confidence exceeds threshold,
    or (None, 0.0) if uncertain.
    """
    model = get_model()
    if not model:
        return None, 0.0

    feature_text = build_feature_text(name, primary_type, types, summary, reviews_text)
    if not feature_text.strip():
        return None, 0.0

    try:
        probs = model.predict_proba([feature_text])[0]
        classes = model.classes_
        max_idx = probs.argmax()
        top_prob = float(probs[max_idx])
        predicted_cuisine = classes[max_idx]

        if top_prob >= confidence_threshold:
            return predicted_cuisine, top_prob
        return None, top_prob
    except Exception as e:
        print(f"Prediction error: {e}")
        return None, 0.0


def get_prediction_breakdown(name, primary_type, types, summary="", reviews_text=""):
    """
    Returns the top-3 predicted cuisines with their probabilities
    and the most influential word tokens for transparent auditing.
    """
    model = get_model()
    feature_text = build_feature_text(name, primary_type, types, summary, reviews_text)

    if not model or not feature_text.strip():
        return [], []

    try:
        probs = model.predict_proba([feature_text])[0]
        classes = model.classes_

        top_indices = probs.argsort()[::-1][:3]
        top_predictions = [(classes[i], float(probs[i])) for i in top_indices]

        vectorizer = model.named_steps["tfidf"]
        clf = model.named_steps["clf"]

        top_class = top_predictions[0][0]
        if top_class in clf.classes_:
            class_idx = list(clf.classes_).index(top_class)
            feature_names = vectorizer.get_feature_names_out()
            feature_vector = vectorizer.transform([feature_text])

            nonzero_indices = feature_vector.indices
            coefs = clf.coef_[class_idx] if len(clf.classes_) > 2 else clf.coef_[0]

            contributions = []
            for idx in nonzero_indices:
                word = feature_names[idx]
                score = feature_vector[0, idx] * coefs[idx]
                if score > 0.04:
                    contributions.append((word, round(float(score), 2)))

            contributions.sort(key=lambda x: -x[1])
            return top_predictions, contributions[:6]
    except Exception as e:
        print(f"Attribution error: {e}")

    return [], []


def save_override(
    place_id,
    name,
    cuisine,
    meal_types,
    primary_type="",
    types=None,
    summary="",
    reviews_text="",
    address="",
):
    """
    Saves an verified override both by specific place_id and brand name,
    generates augmented training permutations, and retrains the model.
    """
    if isinstance(meal_types, str):
        meal_types = [meal_types]

    clean_brand = extract_core_brand_name(name, formatted_address=address)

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

    # 1. Update primary sample
    samples = [s for s in samples if s.get("place_id") not in [place_id, f"{place_id}_name"]]
    samples.append({
        "place_id": place_id,
        "name": name,
        "cuisine": cuisine,
        "meal_types": meal_types,
        "text": feature_text,
    })

    # 2. Add augmented sample focusing specifically on brand name tokens
    name_tokens = [w for w in re.findall(r"\b[a-zA-Z]{2,}\b", name.lower()) if w not in STOP_WORDS]
    if name_tokens:
        samples.append({
            "place_id": f"{place_id}_name",
            "name": name,
            "cuisine": cuisine,
            "meal_types": meal_types,
            "text": (" ".join(name_tokens) + " ") * 4,
        })

    with open(SAMPLES_FILE, "w", encoding="utf-8") as f:
        json.dump(samples, f, indent=2)

    retrain_model_from_samples()


def get_override(place_id, name, address=""):
    overrides = load_overrides()
    if place_id in overrides:
        entry = overrides[place_id]
        if "meal_type" in entry and "meal_types" not in entry:
            entry["meal_types"] = [entry["meal_type"]]
        return entry

    clean_brand = extract_core_brand_name(name, formatted_address=address)
    brand_key = f"brand::{clean_brand}"
    if brand_key in overrides:
        entry = overrides[brand_key]
        if "meal_type" in entry and "meal_types" not in entry:
            entry["meal_types"] = [entry["meal_type"]]
        return entry

    return None
