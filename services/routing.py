"""
Routing & High-Precision Geocoding service.
Universal dynamic brand normalization, traffic-aware matrix routing,
and chain consolidation working globally across all cities and countries.
"""

import math
import re
import requests
import streamlit as st
from config import API_KEY

# Universal generic directionals and retail descriptors that appear after brand names
GLOBAL_GENERIC_DESCRIPTORS = {
    "downtown", "uptown", "midtown", "metro", "north", "south", "east", "west",
    "central", "express", "to-go", "togo", "drive-thru", "mall", "plaza", "square",
    "station", "airport", "terminal", "market", "commons", "center", "centre"
}


def extract_core_brand_name(raw_name, formatted_address=""):
    """
    Dynamically strips location tokens, city names, states, street names,
    and branch indicators using the place's real address metadata.
    Works universally in any city worldwide without hardcoding city lists.
    """
    if not raw_name:
        return ""

    # 1. Strip content inside parentheses, brackets, or braces: e.g. "Chipotle (Downtown)" -> "Chipotle"
    clean = re.sub(r"[\(\[\{].*?[\)\]\}]", "", raw_name.lower())

    # 2. Split on standard branch delimiters: -, –, —, :, |, /, comma
    clean = re.split(r"[-–—:|/,]", clean)[0].strip()

    # 3. Strip branch and unit counters: #12, No. 5, Store 43, Unit B
    clean = re.sub(r"\b(#|no\.?|store|unit|suite)\s*[\w\d\-]+", "", clean).strip()

    # 4. Dynamically extract geographic words from the actual Google formatted address
    geo_tokens = set(GLOBAL_GENERIC_DESCRIPTORS)
    if formatted_address:
        # Extract all words from address components (city, neighborhood, state, street)
        addr_clean = re.sub(r"[^\w\s]", " ", formatted_address.lower())
        for token in addr_clean.split():
            # Only consider meaningful geographic tokens (exclude numbers and short strings)
            if len(token) >= 3 and not token.isdigit():
                geo_tokens.add(token)

    # 5. Clean punctuation (preserve internal apostrophes like Fricker's, McDonald's)
    clean = re.sub(r"[^\w\s']", " ", clean)
    words = clean.split()

    # 6. Dynamically strip trailing geographic tokens if they match the location's address
    while len(words) > 1 and words[-1] in geo_tokens:
        words.pop()

    result = " ".join(words).strip()
    return result if result else raw_name.lower().strip()


@st.cache_data(ttl=86400, show_spinner=False)
def geocode_address(api_key, address_str):
    if not api_key or not address_str:
        return (39.6284, -84.1594)

    url = "https://maps.googleapis.com/maps/api/geocode/json"
    params = {"address": address_str, "key": api_key}

    try:
        resp = requests.get(url, params=params, timeout=8)
        data = resp.json()
        if data.get("status") == "OK" and data.get("results"):
            loc = data["results"][0]["geometry"]["location"]
            return (loc["lat"], loc["lng"])
    except Exception as e:
        print(f"Geocoding error: {e}")

    return (39.6284, -84.1594)


def reverse_geocode_coords(api_key, lat, lng):
    if not api_key:
        return f"{lat:.4f}, {lng:.4f}"
    url = "https://maps.googleapis.com/maps/api/geocode/json"
    params = {"latlng": f"{lat},{lng}", "key": api_key}
    try:
        resp = requests.get(url, params=params, timeout=6)
        data = resp.json()
        if data.get("status") == "OK" and data.get("results"):
            return data["results"][0].get(
                "formatted_address", f"{lat:.4f}, {lng:.4f}"
            )
    except Exception:
        pass
    return f"{lat:.4f}, {lng:.4f}"


def get_active_origin():
    mode = st.session_state.get("location_mode", "📍 Current Device Location")
    if mode == "📍 Current Device Location" and "device_coords" in st.session_state:
        return st.session_state.device_coords

    addr = st.session_state.get("single_location_input", "Centerville, OH")
    return geocode_address(API_KEY, addr)


def estimate_drive_mins(lat1, lon1, lat2, lon2):
    R = 3958.8
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    miles = R * c
    return max(2, round((miles / 30.0) * 60) + 2)


@st.cache_data(ttl=1800, show_spinner=False)
def compute_routes_cached(api_key, origin_coords, destinations_tuple):
    if not api_key or not destinations_tuple:
        return {}

    url = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "originIndex,destinationIndex,status,duration",
    }

    results = {}
    batch_size = 50

    for i in range(0, min(len(destinations_tuple), 100), batch_size):
        batch = destinations_tuple[i : i + batch_size]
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
                    "location": {"latLng": {"latitude": d[0], "longitude": d[1]}}
                }
            } for d in batch],
            "travelMode": "DRIVE",
            "routingPreference": "TRAFFIC_AWARE",
        }

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=8)
            if resp.status_code == 200:
                for item in resp.json():
                    if item.get("status", {}).get("code", 0) == 0:
                        dest_idx = i + item.get("destinationIndex", 0)
                        seconds = int(item.get("duration", "0s").replace("s", ""))
                        results[dest_idx] = round(seconds / 60)
        except Exception as e:
            print(f"Matrix routing exception: {e}")

    return results


def compute_routes(api_key, origin_coords, destinations):
    d_tuple = tuple((d["lat"], d["lng"]) for d in destinations)
    return compute_routes_cached(api_key, origin_coords, d_tuple)


def consolidate_chains(restaurants):
    """
    Consolidates multiple branches of the same brand anywhere in the world,
    keeping only the single closest location to the user.
    """
    seen_brands = {}
    for r in restaurants:
        clean_brand = extract_core_brand_name(
            r.get("name", ""),
            formatted_address=r.get("address", "")
        )
        if clean_brand not in seen_brands:
            seen_brands[clean_brand] = r
        else:
            if r.get("drive_time", 999) < seen_brands[clean_brand].get("drive_time", 999):
                seen_brands[clean_brand] = r
    return list(seen_brands.values())
