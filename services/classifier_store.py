"""Dual Persistence & Machine Learning Classifier Engine.

Supports high-confidence fallback, verified override lookups, and dynamic
retraining.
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
    "the",
    "and",
    "restaurant",
    "grill",
    "bar",
    "kitchen",
    "cafe",
    "house",
    "food",
    "co",
    "company",
    "llc",
    "inc",
    "of",
    "in",
    "at",
    "a",
    "an",
    "to",
    "for",
    "on",
    "with",
    "by",
    "from",
    "is",
    "are",
    "dine",
    "local",
    "place",
    "good",
    "great",
    "ordered",
    "service",
    "friendly",
    "went",
    "always",
}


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
  """Synthesizes text giving highest weight to brand name and primary types."""
  name_tokens = [
      w
      for w in re.findall(r"\b[a-zA-Z]{2,}\b", (name or "").lower())
      if w not in STOP_WORDS
  ]
  name_rep = (" " + " ".join(name_tokens)) * 3

  cleaned_primary = (
      primary_type.replace("_", " ").lower() if primary_type else ""
  )
  primary_rep = (" " + cleaned_primary) * 3

  cleaned_types = " ".join(
      [t.replace("_", " ").lower() for t in (types or []) if t]
  )
  summary_clean = (
      summary.lower() if summary and str(summary).lower() != "nan" else ""
  )
  reviews_clean = re.sub(r"\s+", " ", (reviews_text or "").lower()).strip()

  return (
      f"{name_rep} {primary_rep} {cleaned_types} {summary_clean}"
      f" {reviews_clean}".strip()
  )


def retrain_model_from_samples():
  samples = load_samples()
  if len(samples) < 5:
    return None

  try:
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline

    texts = [s["text"] for s in samples]
    y = [s["cuisine"] for s in samples]

    if len(set(y)) < 2:
      return None

    # Use TF-IDF with unigrams & bigrams + balanced Logistic Regression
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
                C=1.5,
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


def predict_from_learned_rules(
    name,
    primary_type,
    types,
    summary="",
    reviews_text="",
    confidence_threshold=0.38,
):
  """Predicts cuisine if confidence exceeds the threshold; returns (cuisine, score)."""
  model = get_model()
  if not model:
    return None, 0.0

  feature_text = build_feature_text(
      name, primary_type, types, summary, reviews_text
  )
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

  feature_text = build_feature_text(
      name, primary_type, types, summary, reviews_text
  )
  samples = load_samples()

  # Replace if place_id exists, else append
  samples = [s for s in samples if s.get("place_id") != place_id]
  samples.append({
      "place_id": place_id,
      "name": name,
      "cuisine": cuisine,
      "meal_types": meal_types,
      "text": feature_text,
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
