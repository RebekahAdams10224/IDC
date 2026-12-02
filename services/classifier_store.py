"""
Dual Persistence & Active Learning Engine:
1. Exact Overrides (place_id and normalized brand name stored in overrides.json).
2. Generalized Pattern Weights (learned keyword tokens and Google Place Types
   stored in learned_rules.json so training applies across all cities).
"""

import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
OVERRIDES_FILE = os.path.join(BASE_DIR, "overrides.json")
LEARNED_RULES_FILE = os.path.join(BASE_DIR, "learned_rules.json")

STOP_WORDS = {
    "the", "and", "restaurant", "grill", "bar", "kitchen", "cafe",
    "house", "food", "co", "company", "llc", "inc", "of", "in", "at",
    "a", "an", "to", "for", "on", "with", "by", "from", "up", "about",
    "into", "over", "after", "is", "are", "was", "were", "be", "been"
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


def save_override(
    place_id,
    name,
    cuisine,
    meal_types,
    primary_type="",
    types=None,
    summary=""
):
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
        rules["keywords"][tok]["cuisines"][cuisine] = (
            rules["keywords"][tok]["cuisines"].get(cuisine, 0) + 1
        )
        for m in meal_types:
            rules["keywords"][tok]["meals"][m] = (
                rules["keywords"][tok]["meals"].get(m, 0) + 1
            )

    all_types = [primary_type] + (types or [])
    for t in all_types:
        if t and t not in ["restaurant", "food", "point_of_interest", "establishment"]:
            if t not in rules["types"]:
                rules["types"][t] = {"cuisines": {}, "meals": {}}
            rules["types"][t]["cuisines"][cuisine] = (
                rules["types"][t]["cuisines"].get(cuisine, 0) + 2
            )
            for m in meal_types:
                rules["types"][t]["meals"][m] = (
                    rules["types"][t]["meals"].get(m, 0) + 2
                )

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
    Evaluates global learned associations from previous training sessions.
    Returns (cuisine, meal_types) if pattern confidence is established.
    """
    rules = load_learned_rules()
    if not rules.get("keywords") and not rules.get("types"):
        return None, []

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

    # Score based on learned Google types (weighted double)
    for t in all_types:
        if t in rules.get("types", {}):
            for c, score in rules["types"][t]["cuisines"].items():
                cuisine_scores[c] = cuisine_scores.get(c, 0) + score
            for m, score in rules["types"][t]["meals"].items():
                meal_scores[m] = meal_scores.get(m, 0) + score

    predicted_cuisine = None
    if cuisine_scores:
        top_c, top_score = max(cuisine_scores.items(), key=lambda x: x[1])
        if top_score >= 2:
            predicted_cuisine = top_c

    predicted_meals = []
    if meal_scores:
        top_meals = sorted(meal_scores.items(), key=lambda x: -x[1])
        predicted_meals = [m for m, sc in top_meals if sc >= 2][:4]

    return predicted_cuisine, predicted_meals
