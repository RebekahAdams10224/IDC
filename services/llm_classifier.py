"""
High-Speed LLM Batch Classification Service.
Uses structured JSON batching to classify 20-30 restaurants in under a second.
Includes domain-specific disambiguation rules (e.g. KPOT -> Korean, BIBIBOP -> Asian).
"""

import json
import os
import requests
import streamlit as st
from config import ALL_CUISINES, ALL_MEAL_TYPES

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
LLM_CACHE_FILE = os.path.join(BASE_DIR, "llm_classifications.json")

# In-memory session cache
_LLM_CACHE = None


def load_llm_cache():
    global _LLM_CACHE
    if _LLM_CACHE is not None:
        return _LLM_CACHE
    if not os.path.exists(LLM_CACHE_FILE):
        _LLM_CACHE = {}
        return _LLM_CACHE
    try:
        with open(LLM_CACHE_FILE, "r", encoding="utf-8") as f:
            _LLM_CACHE = json.load(f)
            return _LLM_CACHE
    except Exception:
        _LLM_CACHE = {}
        return _LLM_CACHE


def save_llm_cache():
    global _LLM_CACHE
    if _LLM_CACHE is None:
        return
    try:
        with open(LLM_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_LLM_CACHE, f, indent=2)
    except Exception as e:
        print(f"Error writing LLM cache: {e}")


def batch_classify_with_llm(unclassified_spots, api_key=None):
    if not unclassified_spots:
        return {}

    key = (
        st.secrets.get("GEMINI_API_KEY")
        or st.secrets.get("GOOGLE_MAPS_API_KEY")
        or os.environ.get("GEMINI_API_KEY")
        or api_key
    )
    if not key:
        return {}

    prompt_items = []
    for s in unclassified_spots[:30]:
        prompt_items.append({
            "id": s["place_id"],
            "name": s["name"],
            "type": s.get("primary_type", ""),
            "summary": s.get("editorial_summary", "")[:120]
        })

    prompt_text = f"""
You are an expert culinary classifier. Classify each of the following restaurants into exactly ONE cuisine and 1-3 dish/meal categories.

ALLOWED CUISINES:
{json.dumps(ALL_CUISINES)}

ALLOWED MEAL CATEGORIES:
{json.dumps(ALL_MEAL_TYPES)}

CRITICAL DISAMBIGUATION RULES:
1. "BIBIBOP", "BIBIBOP Asian Grill", or bibimbap bowl concepts MUST be classified as "Asian" (or "Korean") with meal types: ["Bowls & Salads", "Noodles & Ramen"]. Never "American".
2. "KPOT", "K-Pot", or restaurants offering "Korean BBQ & Hot Pot" MUST be classified as "Korean" cuisine with meal types: ["K-BBQ & Bulgogi", "Bowls & Salads"].
3. Hand-pulled noodles, Lanzhou, or Ramen/Noodle spots: if Chinese origin (e.g. Kung Fu Noodle), use "Chinese"; if Japanese (Tonkotsu/Miso), use "Japanese".
4. Taquerias, Cantinas, and Birria spots are strictly "Mexican" with ["Tacos & Burritos"].
5. Central Asian or Silk Road spots (Uzbek, Kazakh, Halal shawarma/plov) should be "Middle Eastern" with ["Gyros & Shawarma"].

Restaurants to classify:
{json.dumps(prompt_items)}

Respond strictly with a JSON array of objects with the exact schema:
[
  {{
    "id": "place_id",
    "cuisine": "One exact string from ALLOWED CUISINES",
    "meal_types": ["1 to 3 exact strings from ALLOWED MEAL CATEGORIES"]
  }}
]
"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.0
        }
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=7)
        if resp.status_code == 200:
            raw_json = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(raw_json)

            cache = load_llm_cache()
            result_map = {}
            for item in parsed:
                p_id = item.get("id")
                cuis = item.get("cuisine")
                meals = item.get("meal_types", [])

                if cuis in ALL_CUISINES:
                    valid_meals = [m for m in meals if m in ALL_MEAL_TYPES] or ["Bowls & Salads"]
                    cache[p_id] = {
                        "cuisine": cuis,
                        "meal_types": valid_meals
                    }
                    result_map[p_id] = cache[p_id]

            save_llm_cache()
            return result_map
    except Exception as e:
        print(f"LLM Classification batch error: {e}")

    return {}
