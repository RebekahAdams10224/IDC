"""External APIs, distance calculations, and restaurant filtering services."""

import math
import re
import googlemaps
import requests
import streamlit as st
from config import API_KEY, BRAND_CUISINE_MAP


def estimate_drive_mins(lat1, lon1, lat2, lon2):
  """Calculates driving minutes using geodesic distance with a suburban road winding factor."""
  r = 3958.8  # Earth radius in miles
  dlat = math.radians(lat2 - lat1)
  dlon = math.radians(lon2 - lon1)
  a = (
      math.sin(dlat / 2) ** 2
      + math.cos(math.radians(lat1))
      * math.cos(math.radians(lat2))
      * math.sin(dlon / 2) ** 2
  )
  c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
  miles = r * c * 1.3  # Road detour factor
  mins = round((miles / 32.0) * 60.0)
  return max(3, mins)


def normalize_brand_name(name):
  clean = re.sub(
      r"\s*-\s*(Centerville|Dayton|Kettering|Miamisburg|Springboro|Beavercreek|Cornerstone|Wilmington|Lebanon|Bellbrook|Washington Township|Fairborn).*",
      "",
      name,
      flags=re.IGNORECASE,
  )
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
      "top dinner restaurants",
      "popular lunch restaurants",
      "casual dining spots",
      "mediterranean greek gyro falafel",
      "indian restaurant curry tikka",
      "asian restaurant sushi thai ramen chinese",
      "pizza italian pasta",
      "mexican tacos burritos",
      "bbq burgers wings smokehouse",
      "breakfast brunch cafe diner",
      "steakhouse seafood",
      "healthy bowls smoothies salads",
  ]
  seen = set()
  restaurants = []

  for q in queries:
    payload = {
        "textQuery": f"{q} near Centerville, OH",
        "locationBias": {
            "circle": {
                "center": {"latitude": lat, "longitude": lng},
                "radius": 32000.0,
            }
        },
        "maxResultCount": 20,
    }
    resp = requests.post(url, headers=headers, json=payload)
    if resp.status_code != 200:
      continue
    for p in resp.json().get("places", []):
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
      desc = p.get("editorialSummary", {}).get(
          "text", "Local neighborhood favorite."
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
          "rating": p.get("rating", 0.0),
          "reviews": p.get("userRatingCount", 0),
          "price": parse_price(p.get("priceLevel")),
          "cuisine": extract_cuisine(raw_name, ptype, types),
          "meal_type": extract_meal_type(raw_name, desc, types),
          "desc": desc,
          "dine_in": p.get("dineIn", True),
          "address": p.get("formattedAddress", ""),
          "phone": p.get("nationalPhoneNumber", ""),
          "website": p.get("websiteUri", ""),
          "open_now": open_now,
      })
  return restaurants


def compute_routes(api_key, origin_coords, destinations):
  url = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
  headers = {
      "Content-Type": "application/json",
      "X-Goog-Api-Key": api_key,
      "X-Goog-FieldMask": "originIndex,destinationIndex,status,duration",
  }
  payload = {
      "origins": [{
          "waypoint": {
              "location": {
                  "latLng": {
                      "latitude": origin_coords[0],
                      "longitude": origin_coords[1],
                  }
              }
          }
      }],
      "destinations": [{
          "waypoint": {
              "location": {
                  "latLng": {"latitude": d["lat"], "longitude": d["lng"]}
              }
          }
      } for d in destinations[:50]],
      "travelMode": "DRIVE",
      "routingPreference": "TRAFFIC_AWARE",
  }
  results = {}
  try:
    resp = requests.post(url, headers=headers, json=payload, timeout=4)
    if resp.status_code == 200:
      for item in resp.json():
        if item.get("status", {}).get("code", 0) == 0:
          idx = item.get("destinationIndex", 0)
          sec = int(item.get("duration", "0s").replace("s", ""))
          results[idx] = round(sec / 60)
  except Exception:
    pass
  return results


def consolidate_chains(restaurant_list):
  groups = {}
  for r in restaurant_list:
    b = r["brand_name"].lower()
    if b not in groups:
      groups[b] = []
    groups[b].append(r)

  consolidated = []
  for b, locs in groups.items():
    locs.sort(key=lambda x: x["drive_time"])
    primary = locs[0].copy()
    primary["alt_locations"] = locs[1:]
    consolidated.append(primary)

  return consolidated


def get_active_origin():
  if (
      st.session_state.location_mode == "📍 Current Device Location"
      and st.session_state.device_gps_coords
  ):
    return st.session_state.device_gps_coords
  else:
    try:
      gmaps = googlemaps.Client(key=API_KEY)
      g = gmaps.geocode(st.session_state.typed_address)
      if g:
        return (
            g[0]["geometry"]["location"]["lat"],
            g[0]["geometry"]["location"]["lng"],
        )
    except Exception:
      pass
    return (39.6284, -84.1594)


def get_filtered_pool_for_duel():
  lat, lng = get_active_origin()
  pool = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3))
  dests = [{"lat": p["lat"], "lng": p["lng"]} for p in pool]
  times = compute_routes(API_KEY, (lat, lng), dests)

  for i, p in enumerate(pool):
    if i in times:
      p["drive_time"] = times[i]
    else:
      p["drive_time"] = estimate_drive_mins(lat, lng, p["lat"], p["lng"])

  filtered = [
      p
      for p in pool
      if p["drive_time"] <= st.session_state.max_drive
      and p["place_id"] not in st.session_state.rejected_ids
  ]

  if st.session_state.open_now_only:
    filtered = [p for p in filtered if p.get("open_now", True)]

  if st.session_state.only_dine_in and not st.session_state.only_fast_food:
    filtered = [p for p in filtered if p.get("dine_in", True)]
  elif st.session_state.only_fast_food and not st.session_state.only_dine_in:
    filtered = [
        p
        for p in filtered
        if not p.get("dine_in", True)
        or p.get("price") == "$"
        or "fast" in p["name"].lower()
        or "express" in p["name"].lower()
    ]

  if st.session_state.budget:
    filtered = [p for p in filtered if p.get("price") in st.session_state.budget]

  if st.session_state.selected_meals:
    filtered = [
        p for p in filtered if p["meal_type"] in st.session_state.selected_meals
    ]

  green_cuisines = [
      c for c, state in st.session_state.cuisine_states.items() if state == 1
  ]
  red_cuisines = [
      c for c, state in st.session_state.cuisine_states.items() if state == -1
  ]

  if green_cuisines:
    filtered = [
        p
        for p in filtered
        if any(
            g.lower() in p["cuisine"].lower()
            or g.lower() in p["meal_type"].lower()
            for g in green_cuisines
        )
    ]

  if red_cuisines:
    filtered = [
        p
        for p in filtered
        if not any(
            r.lower() in p["cuisine"].lower()
            or r.lower() in p["meal_type"].lower()
            for r in red_cuisines
        )
    ]

  unique_brands = consolidate_chains(filtered)
  unique_brands.sort(
      key=lambda x: (-x["rating"], x["drive_time"], -x["reviews"])
  )
  return unique_brands


def start_duel_from_pool():
  unique_brands = get_filtered_pool_for_duel()
  if len(unique_brands) < 2:
    return False
  else:
    st.session_state.pool = unique_brands
    t_pool = unique_brands[:6]
    random.shuffle(t_pool)
    st.session_state.duel_champion = t_pool[0]
    st.session_state.duel_challenger = t_pool[1]
    st.session_state.duel_queue = t_pool[2:]
    st.session_state.round_num = 1
    st.session_state.total_rounds = len(st.session_state.duel_queue) + 1
    st.session_state.screen = "duel"
    return True
