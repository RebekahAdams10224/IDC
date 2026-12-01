"""Distance computations, geodesic fallback math, and origin coordinate resolving."""

import math
from config import API_KEY
import googlemaps
import requests
import streamlit as st


def estimate_drive_mins(lat1, lon1, lat2, lon2):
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
  miles = r * c * 1.3
  mins = round((miles / 32.0) * 60.0)
  return max(3, mins)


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
