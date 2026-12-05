"""
Dual Persistence & Scikit-Learn Machine Learning Engine.
1. Exact Overrides: place_id and brand-normalized lookups.
2. Machine Learning: TF-IDF + Logistic/SGD Online Model trained strictly on verified data,
   including Google Editorial Summaries and authentic Google Customer Reviews.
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
        return []
    try:
        with open(SAMPLES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def build_feature_text(name, primary_type, types, summary="", reviews_text=""):
    """
    Constructs clean feature text combining:
    - Name tokens
    - Google Place Types
    - Google Editorial Summary
    - Google Customer Reviews snippet (high-signal dish and cuisine cues)
    """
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
    Saves verified ground truth and updates the machine learning model with real review context.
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

        if top_prob >= 0.45:
            return predicted_cuisine, []
    except Exception:
        pass

    return None, []
