"""
Screen 1: Location & Initial Launch Parameters.
Defaults to GPS browser detection with reverse geocoding and fallback address entry.
"""

import streamlit as st
from streamlit_js_eval import get_geolocation
from config import API_KEY
from services.places import fetch_places_cached
from services.routing import reverse_geocode_coords
from state import navigate_to


def render_setup_screen():
    st.markdown(
        "<div style='text-align: center; margin-bottom: 20px;'>"
        "<h1>🍽️ Food Duel</h1>"
        "<p style='color: #6b7280; margin-top: -8px;'>Cure food indecision in under 60 seconds.</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # Defaults to Current Device Location (index 0)
    current_mode = st.session_state.get("location_mode", "📍 Current Device Location")
    default_idx = 0 if current_mode == "📍 Current Device Location" else 1

    loc_mode = st.radio(
        "Location Mode",
        ["📍 Current Device Location", "✏️ Type Address"],
        index=default_idx,
        key="loc_selector_radio",
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state.location_mode = loc_mode

    # -------------------------------------------------------------
    # Location Resolution
    # -------------------------------------------------------------
    if loc_mode == "📍 Current Device Location":
        if "device_coords" not in st.session_state:
            geo_data = get_geolocation()
            if geo_data and "coords" in geo_data:
                lat = geo_data["coords"]["latitude"]
                lng = geo_data["coords"]["longitude"]
                st.session_state.device_coords = (lat, lng)
                real_addr = reverse_geocode_coords(API_KEY, lat, lng)
                st.session_state.device_gps_address = real_addr
                st.session_state.single_location_input = real_addr
                fetch_places_cached.clear()
                st.rerun()

        display_addr = (
            st.session_state.get("device_gps_address")
            or st.session_state.get("single_location_input")
            or "📍 Detecting your current location..."
        )

        st.text_input(
            "Address",
            value=display_addr,
            disabled=True,
            label_visibility="collapsed",
            help="Browser location requested automatically via GPS.",
        )

    else:
        typed_val = st.text_input(
            "Address",
            value=st.session_state.get("typed_address", ""),
            placeholder="Enter city, state or address (e.g. Austin, TX or Chicago, IL)",
            key="manual_address_box",
            label_visibility="collapsed",
        )
        if typed_val != st.session_state.get("typed_address", ""):
            st.session_state.typed_address = typed_val
            st.session_state.single_location_input = typed_val
            fetch_places_cached.clear()

    st.write("")
    st.session_state.max_drive = st.select_slider(
        "🚗 Maximum Drive Tolerance",
        options=[5, 10, 15, 20, 25, 30],
        value=st.session_state.max_drive,
        format_func=lambda x: f"{x} mins",
    )

    st.session_state.open_now_only = st.toggle(
        "🕒 Open Right Now Only", value=st.session_state.open_now_only
    )

    st.write("")

    # -------------------------------------------------------------
    # Navigation Action Buttons
    # -------------------------------------------------------------
    if st.button("⚔️ Start Food Duel!", type="primary", use_container_width=True):
        loc_final = st.session_state.get("single_location_input", "").strip()
        if not loc_final or "Detecting" in loc_final or loc_final == "Finding location...":
            st.error("Please allow location access in your browser or switch to 'Type Address'.")
        else:
            navigate_to("cuisine_grid")
            st.rerun()

    c_dir, c_train = st.columns(2)
    with c_dir:
        if st.button("👀 Browse Directory", use_container_width=True):
            loc_final = st.session_state.get("single_location_input", "").strip()
            if not loc_final or "Detecting" in loc_final or loc_final == "Finding location...":
                st.error("Please allow location access in your browser or switch to 'Type Address'.")
            else:
                navigate_to("list")
                st.rerun()

    with c_train:
        if st.button("🎯 Train Classifications", use_container_width=True):
            loc_final = st.session_state.get("single_location_input", "").strip()
            if not loc_final or "Detecting" in loc_final or loc_final == "Finding location...":
                st.error("Please allow location access in your browser or switch to 'Type Address'.")
            else:
                navigate_to("calibration")
                st.rerun()
