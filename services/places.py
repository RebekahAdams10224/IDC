"""Google Places API interaction and category tagging."""

import re
from config import BRAND_CUISINE_MAP
import requests
import streamlit as st


def normalize_brand_name(name):
  clean = re.sub(r"\s*-\s*[A-Z][a-zA-Z\s]+.*", "", name)
  clean = re.sub(r"\s*#\d+.*", "", clean)
  clean = re.sub(r"\s*\(.*?\)", "", clean)
  return clean.strip()


def extract_meal_type(name, desc, types):
  text = f"{name} {desc} {' '.join(types or [])}".lower()
  if any(w in text for w in ["sushi", "poke", "nigiri", "raw fish"]):
    return "Sushi & Poke"
  if any(w in text for w in ["ramen", "noodle", "pho ", "pad thai", "lo mein"]):
    return "Noodles & Ramen"
  if any(w in text for w in ["pizza", "calzone", "pizzeria"]):
    return "Pizza & Calzones"
  if any(w in text for w in ["pasta", "spaghetti", "lasagna", "italian"]):
    return "Pasta & Italian"
  if any(w in text for w in ["burger", "burgers", "cheeseburger"]):
    return "Burgers"
  if any(w in text for w in ["wing", "wings", "tenders", "chicken fingers"]):
    return "Wings & Chicken"
  if any(w in text for w in ["taco", "tacos", "burrito", "enchilada"]):
    return "Tacos & Burritos"
  if any(w in text for w in ["gyro", "gyros", "shawarma", "falafel"]):
    return "Gyros & Shawarma"
  if any(w in text for w in ["sub", "sandwich", "deli"]):
    return "Subs & Sandwiches"
  if any(w in text for w in ["bowl", "smoothie", "salad"]):
    return "Bowls & Salads"
  if any(w in text for w in ["bbq", "barbeque", "ribs", "brisket"]):
    return "BBQ & Smoked"
  if any(w in text for w in ["steak", "prime rib", "chophouse"]):
    return "Steakhouse"
  if any(w in text for w in ["seafood", "fish", "shrimp"]):
    return "Seafood"
  return "Comfort Food"


def extract_cuisine(name, ptype, types):
  name_lower = name.lower()
  for pattern, cuisine in BRAND_CUISINE_MAP.items():
    if re.search(pattern, name_lower):
      return cuisine

  if any(
      w in name_lower
      for w in [
          "gyro",
          "gyros",
          "shawarma",
          "mediterranean",
          "pita",
          "falafel",
          "kebab",
          "greek",
          "turkish",
          "jerusalem",
          "anatolian",
      ]
  ):
    return "Mediterranean"
  if any(
      w in name_lower
      for w in [
          "blend",
          "smoothie",
          "juice",
          "salad bowl",
          "clean eatz",
          "currito",
          "playa bowls",
      ]
  ):
    return "Health Bowls"
  if any(w in name_lower for w in ["thai", "pad thai"]):
    return "Thai"
  if any(w in name_lower for w in ["japanese", "sushi", "ramen"]):
    return "Japanese"
  if any(w in name_lower for w in ["chinese", "szechuan", "mandarin", "wok"]):
    return "Chinese"
  if any(
      w in name_lower
      for w in [
          "indian",
          "curry",
          "tikka",
          "tandoori",
          "masala",
          "pasha",
          "amar",
      ]
  ):
    return "Indian"
  if any(w in name_lower for w in ["asian", "kpot", "noodle"]):
    return "Asian"
  if any(
      w in name_lower
      for w in [
          "taco",
          "cantina",
          "mexican",
          "burrito",
          "taqueria",
          "agave & rye",
      ]
  ):
    return "Mexican"
  if any(
      w in name_lower
      for w in ["pizza", "pizzeria", "marion's", "cassano's", "donatos"]
  ):
    return "Pizza"
  if any(w in name_lower for w in ["italian", "trattoria", "pasta"]):
    return "Italian"
  if any(
      w in name_lower
      for w in [
          "subway",
          "jersey mike",
          "jimmy john",
          "arby",
          "deli",
          "panera",
      ]
  ):
    return "Sandwiches"
  if any(
      w in name_lower
      for w in ["bbq", "barbeque", "smokehouse", "city barbecue"]
  ):
    return "Barbecue"
  if any(w in name_lower for w in ["pancake", "waffle", "brunch", "breakfast"]):
    return "Breakfast"
  if any(w in name_lower for w in ["brewery", "brewing", "brewpub"]):
    return "Brewery"
  if any(w in name_lower for w in ["steakhouse", "chophouse", "steak"]):
    return "Steak"
  if any(w in name_lower for w in ["seafood", "fish"]):
    return "Seafood"

  return "American"


def parse_price(price_level_str):
  mapping = {
      "PRICE_LEVEL_INEXPENSIVE": "$",
      "PRICE_LEVEL_MODERATE": "$$",
      "PRICE_LEVEL_EXPENSIVE": "$$$",
      "PRICE_LEVEL_VERY_EXPENSIVE": "$$$$",
  }
  return mapping.get(price_level_str, "$$")


def generate_smart_description(name, cuisine, meal_type, rating, reviews, price, dine_in):
  """Synthesizes a rich, personalized description when Google omits editorial summaries."""
  # 1. Atmosphere / Format
  if price in ["$$$", "$$$$"]:
    atmosphere = "Upscale dining experience"
  elif dine_in:
    atmosphere = "Casual sit-down eatery"
  else:
    atmosphere = "Fast-casual spot"

  # 2. Food focus
  if meal_type != "Comfort Food" and meal_type.lower() not in cuisine.lower():
    food_highlight = f"known for {cuisine.lower()} specialties and {meal_type.lower()}"
  else:
    food_highlight = f"specializing in freshly prepared {cuisine.lower()} cuisine"

  # 3. Community standing
  if rating >= 4.5 and reviews >= 100:
    reputation = f"A community favorite with a stellar {rating}★ rating."
  elif reviews >= 300:
    reputation = f"Highly popular destination with over {reviews} local reviews."
  elif rating >= 4.0:
    reputation = f"Great spot holding a {rating}★ rating."
  else:
    reputation = "Popular neighborhood dining option."

  return f"{atmosphere} {food_highlight}. {reputation}"


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_places_cached(api_key, lat, lng):
  url = "https://places.googleapis.com/v1/places:searchText"
  headers = {
      "Content-Type": "application/json",
      "X-Goog-Api-Key": api_key,
      "X-Goog-FieldMask": (
          "places.id,places.displayName,places.formattedAddress,places.rating,"
          "places.userRatingCount,places.primaryType,places.types,places.editorialSummary,"
          "places.location,places.priceLevel,places.dineIn,places.takeout,places.businessStatus,"
          "places.nationalPhoneNumber,places.websiteUri,places.currentOpeningHours"
      ),
  }
  queries = [
      "restaurants",
      "popular dinner restaurants",
      "lunch casual dining",
      "pizza and italian food",
      "mexican food tacos",
      "burgers and wings",
      "asian restaurant sushi chinese",
      "cafe breakfast brunch",
      "bbq smokehouse",
      "seafood steakhouse",
  ]
  seen = set()
  restaurants = []

  for q in queries:
    payload = {
        "textQuery": q,
        "locationBias": {
            "circle": {
                "center": {"latitude": lat, "longitude": lng},
                "radius": 35000.0,
            }
        },
        "maxResultCount": 20,
    }
    try:
      resp = requests.post(url, headers=headers, json=payload, timeout=5)
      if resp.status_code != 200:
        continue
      data = resp.json()
      for p in data.get("places", []):
        pid = p.get("id")
        if (
            not pid
            or pid in seen
            or p.get("businessStatus")
            in ["CLOSED_PERMANENTLY", "CLOSED_TEMPORARILY"]
        ):
          continue
        seen.add(pid)
        loc = p.get("location", {})
        raw_name = p.get("displayName", {}).get("text", "Unknown")
        ptype = p.get("primaryType", "")
        types = p.get("types", [])
        
        rating = p.get("rating", 0.0)
        reviews = p.get("userRatingCount", 0)
        price = parse_price(p.get("priceLevel"))
        dine_in = p.get("dineIn", True)
        
        cuisine = extract_cuisine(raw_name, ptype, types)
        meal_type = extract_meal_type(raw_name, "", types)

        # Use editorialSummary if Google provides it; otherwise generate a smart description
        google_summary = p.get("editorialSummary", {}).get("text", "").strip()
        if google_summary:
          desc = google_summary
        else:
          desc = generate_smart_description(
              raw_name, cuisine, meal_type, rating, reviews, price, dine_in
          )

        open_now = (
            p.get("currentOpeningHours", {}).get("openNow", True)
            if p.get("currentOpeningHours")
            else True
        )

        restaurants.append({
            "place_id": pid,
            "name": raw_name,
            "brand_name": normalize_brand_name(raw_name),
            "lat": loc.get("latitude"),
            "lng": loc.get("longitude"),
            "rating": rating,
            "reviews": reviews,
            "price": price,
            "cuisine": cuisine,
            "meal_type": meal_type,
            "desc": desc,
            "dine_in": dine_in,
            "address": p.get("formattedAddress", ""),
            "phone": p.get("nationalPhoneNumber", ""),
            "website": p.get("websiteUri", ""),
            "open_now": open_now,
        })
    except Exception:
      continue

  return restaurants
