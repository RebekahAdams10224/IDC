"""
Screen 1: Location & Initial Launch Parameters.
Instant default location fallback (no blocking on GPS), 1-tap Fast Duel,
and quick-tap recent city pills.
"""

import streamlit as st
from streamlit_js_eval import get_geolocation
from config import API_KEY
from services.places import fetch_places_cached
from services.routing import reverse_geocode_coords
from services.duel_engine import start_duel_from_pool
from state import navigate_to


def render_setup_screen():
    st.markdown(
        "<div style='text-align: center; margin-bottom: 18px;'>"
        "<h1 style='font-size: 2.1rem; margin-bottom: 2px;'>🍽️ Food Duel</h1>"
        "<p style='color: #64748b; font-size: 0.95rem; margin-top: 0;'>Cure food indecision in under 60 seconds.</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    # 1. Location Mode Toggle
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

    # 2. Location Resolution with Non-Blocking Fallback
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

        # Provide immediate usable location if GPS still fetching
        display_addr = (
            st.session_state.get("device_gps_address")
            or st.session_state.get("single_location_input")
            or "Centerville, OH"
        )
        if not st.session_state.get("single_location_input"):
            st.session_state.single_location_input = display_addr

        st.text_input(
            "Address",
            value=display_addr,
            disabled=True,
            label_visibility="collapsed",
            help="Browser location detected automatically.",
        )

    else:
        typed_val = st.text_input(
            "Address",
            value=st.session_state.get("typed_address", ""),
            placeholder="Enter city or address (e.g. Centerville, OH or Austin, TX)",
            key="manual_address_box",
            label_visibility="collapsed",
        )
        if typed_val and typed_val != st.session_state.get("typed_address", ""):
            st.session_state.typed_address = typed_val
            st.session_state.single_location_input = typed_val
            fetch_places_cached.clear()

        # Quick-Pick City Pills
        st.markdown("<p style='font-size: 0.78rem; color: #64748b; margin-top: -6px; margin-bottom: 4px;'>Quick pick area:</p>", unsafe_allow_html=True)
        col_p1, col_p2, col_p3 = st.columns(3)
        with col_p1:
            if st.button("📍 Centerville", use_container_width=True):
                st.session_state.typed_address = "Centerville, OH"
                st.session_state.single_location_input = "Centerville, OH"
                fetch_places_cached.clear()
                st.rerun()
        with col_p2:
            if st.button("📍 Beavercreek", use_container_width=True):
                st.session_state.typed_address = "Beavercreek, OH"
                st.session_state.single_location_input = "Beavercreek, OH"
                fetch_places_cached.clear()
                st.rerun()
        with col_p3:
            if st.button("📍 Dayton", use_container_width=True):
                st.session_state.typed_address = "Dayton, OH"
                st.session_state.single_location_input = "Dayton, OH"
                fetch_places_cached.clear()
                st.rerun()

    st.write("")

    # 3. Drive Distance Slider & Open Now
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

    # 4. Primary Hero Actions
    c_hero1, c_hero2 = st.columns([1.2, 1])
    with c_hero1:
        if st.button("⚔️ Customize & Duel", type="primary", use_container_width=True):
            navigate_to("cuisine_grid")
            st.rerun()
    with c_hero2:
        if st.button("⚡ Fast Duel (Surprise Us)", use_container_width=True, help="Starts an instant tournament with top spots nearby"):
            st.session_state.is_dice_roll = False
            if start_duel_from_pool():
                navigate_to("duel")
                st.rerun()
            else:
                st.error("No spots found nearby. Try increasing drive tolerance.")

    # Secondary Navigation
    c_dir, c_train = st.columns(2)
    with c_dir:
        if st.button("👀 Browse Directory", use_container_width=True):
            navigate_to("list")
            st.rerun()
    with c_train:
        if st.button("🎯 Model Trainer", use_container_width=True):
            navigate_to("calibration")
            st.rerun()
