"""
Local persistence and override engine for user-calibrated classifications.
Supports multiple meal types per restaurant.
"""

import json
import os

OVERRIDES_FILE = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "overrides.json"
)


def load_overrides():
  if not os.path.exists(OVERRIDES_FILE):
    return {}
  try:
    with open(OVERRIDES_FILE, "r", encoding="utf-8") as f:
      return json.load(f)
  except Exception:
    return {}


def save_override(place_id, name, cuisine, meal_types):
  data = load_overrides()
  clean_name = name.split("-")[0].split("#")[0].strip().lower()

  # Normalize meal_types to a list
  if isinstance(meal_types, str):
    meal_types = [meal_types]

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


def get_override(place_id, name):
  overrides = load_overrides()
  if place_id in overrides:
    entry = overrides[place_id]
    # Backward compatibility with single-value strings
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
