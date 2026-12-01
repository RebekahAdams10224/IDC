"""
Routing service using Google Routes API v2 computeRouteMatrix.
"""

import math
import requests
import streamlit as st


def get_active_origin():
    # Centerville, OH coordinates
    return (39.6284, -84.1594)


def estimate_drive_mins(lat1, lon1, lat2, lon2):
    R = 3958.8  # Earth radius in miles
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
    # Realistic suburban speed ~30 mph + 2 min buffer
    return max(2, round((miles / 30.0) * 60) + 2)


def compute_routes(api_key, origin_coords, destinations):
    """Your exact compute_drive_matrix from Routes API v2."""
    if not api_key or not destinations:
        return {}

    url = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "originIndex,destinationIndex,status,duration",
    }

    results = {}
    batch_size = 50

    for i in range(0, min(len(destinations), 150), batch_size):
        batch = destinations[i : i + batch_size]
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
                        "latLng": {
                            "latitude": d["lat"],
                            "longitude": d["lng"],
                        }
                    }
                }
            } for d in batch],
            "travelMode": "DRIVE",
            "routingPreference": "TRAFFIC_AWARE",
        }

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=12)
            if resp.status_code == 200:
                for item in resp.json():
                    if item.get("status", {}).get("code", 0) == 0:
                        dest_idx = i + item.get("destinationIndex", 0)
                        seconds = int(item.get("duration", "0s").replace("s", ""))
                        mins = round(seconds / 60)
                        results[dest_idx] = mins
        except Exception as e:
            print(f"Matrix routing exception: {e}")

    return results


def consolidate_chains(restaurants):
    """Ensures chains don't dominate results by keeping the nearest location."""
    seen_brands = {}
    for r in restaurants:
        clean_name = r["name"].split("-")[0].split("#")[0].strip().lower()
        if clean_name not in seen_brands:
            seen_brands[clean_name] = r
        else:
            if r.get("drive_time", 999) < seen_brands[clean_name].get("drive_time", 999):
                seen_brands[clean_name] = r
    return list(seen_brands.values())
