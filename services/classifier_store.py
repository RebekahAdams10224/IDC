"""
Local persistence and override engine for user-calibrated classifications.
Saves verified classifications to 'overrides.json' in the working directory.
"""

import json
import os

OVERRIDES_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "overrides.json")


def load_overrides():
    if not os.path.exists(OVERRIDES_FILE):
        return {}
    try:
        with open(OVERRIDES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_override(place_id, name, cuisine, meal_type):
    data = load_overrides()
    clean_name = name.split("-")[0].split("#")[0].strip().lower()
    
    entry = {
        "name": name,
        "clean_name": clean_name,
        "cuisine": cuisine,
        "meal_type": meal_type,
        "verified": True,
    }
    
    # Key by place_id and clean brand name
    data[place_id] = entry
    data[f"brand::{clean_name}"] = entry

    with open(OVERRIDES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_override(place_id, name):
    overrides = load_overrides()
    if place_id in overrides:
        return overrides[place_id]
    
    clean_name = name.split("-")[0].split("#")[0].strip().lower()
    brand_key = f"brand::{clean_name}"
    if brand_key in overrides:
        return overrides[brand_key]

    return None
