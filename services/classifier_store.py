"""
Dual Persistence Engine:
1. Exact Overrides (place_id and brand name).
2. Generalized Pattern Weights (learned keywords and Google place types
   that apply in ANY city).
"""

import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
OVERRIDES_FILE = os.path.join(BASE_DIR, "overrides.json")
LEARNED_RULES_FILE = os.path.join(BASE_DIR, "learned_rules.json")

STOP_WORDS = {
    "the", "and", "restaurant", "grill", "bar", "kitchen", "cafe",
    "house", "food", "co", "company", "llc", "inc", "of", "in", "at"
}


def load_overrides():
    if not os.path.exists(OVERRIDES_FILE):
        return {}
    try:
        with open(OVERRIDES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def load_learned_rules():
    if not os.path.exists(LEARNED_RULES_FILE):
        return {"keywords": {}, "types": {}}
    try:
        with open(LEARNED_RULES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"keywords": {}, "types": {}}


def extract_tokens(text):
    tokens = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
    return [t for t in tokens if t not in STOP_WORDS]


def save_override(place_id, name, cuisine, meal_types, primary_type="", types=None, summary=""):
    """
    Saves the exact restaurant override AND updates global learned weights
    so classifications generalize to any city.
    """
    if isinstance(meal_types, str):
        meal_types = [meal_types]

    clean_name = name.split("-")[0].split("#")[0].strip().lower()

    # 1. Save Exact / Brand Override
    data = load_overrides()
    entry = {
        "name": name,
        "clean_name": clean_name,
        "cuisine": cuisine,
        "meal_types": meal_types,
        "verified": True,
    }
    data[place_id] = entry
    data[f"brand::{clean_name}"] = entry

    with open(OVERRIDES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    # 2. Extract & Learn Universal Patterns (Applies to all cities)
    rules = load_learned_rules()
    text_corpus = f"{name} {summary}"
    tokens = extract_tokens(text_corpus)

    for tok in tokens:
        if tok not in rules["keywords"]:
            rules["keywords"][tok] = {"cuisines": {}, "meals": {}}
        rules["keywords"][tok]["cuisines"][cuisine] = rules["keywords"][tok]["cuisines"].get(cuisine, 0) + 1
        for m in meal_types:
            rules["keywords"][tok]["meals"][m] = rules["keywords"][tok]["meals"].get(m, 0) + 1

    all_types = [primary_type] + (types or [])
    for t in all_types:
        if t and t not in ["restaurant", "food", "point_of_interest", "establishment"]:
            if t not in rules["types"]:
                rules["types"][t] = {"cuisines": {}, "meals": {}}
            rules["types"][t]["cuisines"][cuisine] = rules["types"][t]["cuisines"].get(cuisine, 0) + 2
            for m in meal_types:
                rules["types"][t]["meals"][m] = rules["types"][t]["meals"].get(m, 0) + 2

    with open(LEARNED_RULES_FILE, "w", encoding="utf-8") as f:
        json.dump(rules, f, indent=2)


def get_override(place_id, name):
    overrides = load_overrides()
    if place_id in overrides:
        entry = overrides[place_id]
        if "meal_type" in entry and "meal_types" not in entry:
            entry["meal_types"] = [entry["meal_type"]]
        return entry

    clean_name = name.split("-")[0].split("#")[0].strip().lower()
    brand_key = f"brand::{clean_name}"
    if brand_key in overrides:
        entry = overrides[brand_key]
        if "meal_type" in entry and "meal_types" not in entry:
            entry["meal_types"] = [entry["meal_type"]]
        return entry

    return None


def predict_from_learned_rules(name, primary_type, types, summary=""):
    """
    Evaluates global learned associations from other cities/training sessions.
    Returns (cuisine, meal_types) if confidence threshold is met, else None.
    """
    rules = load_learned_rules()
    if not rules.get("keywords") and not rules.get("types"):
        return None, None

    text_corpus = f"{name} {summary}"
    tokens = extract_tokens(text_corpus)
    all_types = [primary_type] + (types or [])

    cuisine_scores = {}
    meal_scores = {}

    # Score based on learned keyword matches
    for tok in tokens:
        if tok in rules.get("keywords", {}):
            for c, score in rules["keywords"][tok]["cuisines"].items():
                cuisine_scores[c] = cuisine_scores.get(c, 0) + score
            for m, score in rules["keywords"][tok]["meals"].items():
                meal_scores[m] = meal_scores.get(m, 0) + score

    # Score based on learned Google types
    for t in all_types:
        if t in rules.get("types", {}):
            for c, score in rules["types"][t]["cuisines"].items():
                cuisine_scores[c] = cuisine_scores.get(c, 0) + score
            for m, score in rules["types"][t]["meals"].items():
                meal_scores[m] = meal_scores.get(m, 0) + score

    predicted_cuisine = None
    if cuisine_scores:
        predicted_cuisine = max(cuisine_scores, key=cuisine_scores.get)

    predicted_meals = []
    if meal_scores:
        # Keep any meal type with a score >= 2 or at least the top one
        top_meals = sorted(meal_scores.items(), key=lambda x: -x[1])
        predicted_meals = [m for m, sc in top_meals if sc >= 2][:3]
        if not predicted_meals and top_meals:
            predicted_meals = [top_meals[0][0]]

    return predicted_cuisine, predicted_meals
