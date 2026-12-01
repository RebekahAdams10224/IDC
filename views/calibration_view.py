"""
Interactive Classifier Trainer Screen.
Review model predictions for your local spots, agree or modify them,
and persist them into overrides.json.
"""

import streamlit as st
from config import API_KEY, ALL_CUISINES, ALL_MEAL_TYPES
from components.nav import render_header_nav
from services.places import fetch_places_cached
from services.routing import get_active_origin, consolidate_chains
from services.classifier_store import save_override, load_overrides


def render_calibration_screen():
    render_header_nav(key="nav_home_trainer")

    st.markdown(
        "<div style='text-align: center; margin-bottom: 12px;'>"
        "<h2>🎯 Model Calibration Trainer</h2>"
        "<p style='color: #6b7280; font-size: 0.9rem; margin-top: -6px;'>"
        "Review restaurant classifications. Agree or adjust until the app gets it right every time."
        "</p></div>",
        unsafe_allow_html=True,
    )

    lat, lng = get_active_origin()
    addr_name = st.session_state.get("single_location_input", "")
    restaurants = fetch_places_cached(API_KEY, round(lat, 3), round(lng, 3), location_name=addr_name)
    unique_spots = consolidate_chains(restaurants)

    if not unique_spots:
        st.warning("No local restaurants found. Check your location settings.")
        return

    # Filter selector: Unverified vs All vs Verified
    filter_mode = st.radio(
        "Show:",
        ["Pending Review", "All Spots", "Verified Only"],
        horizontal=True,
        label_visibility="collapsed"
    )

    if filter_mode == "Pending Review":
        queue = [r for r in unique_spots if not r.get("verified", False)]
    elif filter_mode == "Verified Only":
        queue = [r for r in unique_spots if r.get("verified", False)]
    else:
        queue = unique_spots

    st.caption(f"Total spots in current filter: **{len(queue)}**")

    if not queue:
        st.success("🎉 All spots in this view have been verified!")
        if st.button("Back to Setup", use_container_width=True):
            st.session_state.screen = "setup"
            st.rerun()
        return

    # Selection index in session state
    if "trainer_idx" not in st.session_state:
        st.session_state.trainer_idx = 0

    idx = min(st.session_state.trainer_idx, len(queue) - 1)
    spot = queue[idx]

    # Progress bar across the queue
    st.progress((idx + 1) / len(queue), text=f"Spot {idx + 1} of {len(queue)}")

    # Display restaurant card for calibration
    verified_badge = "✅ Verified" if spot.get("verified") else "⏳ Unreviewed"
    badge_color = "#15803d" if spot.get("verified") else "#b45309"

    st.markdown(
        f"""
        <div class="food-card" style="border: 2px solid #2563eb; margin-top: 10px; margin-bottom: 12px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <h3 style="margin: 0; color: #1e3a8a;">{spot['name']}</h3>
                <span style="font-size: 0.8rem; font-weight: 700; color: {badge_color}; background: #f8fafc; padding: 2px 8px; border-radius: 6px;">{verified_badge}</span>
            </div>
            <p style="color: #6b7280; font-size: 0.85rem; margin-top: 4px; margin-bottom: 8px;">
                ⭐ {spot['rating']} ({spot['reviews']} reviews) • 📍 {spot['address']}
            </p>
            <p style="font-size: 0.88rem; color: #4b5563; font-style: italic; margin-bottom: 4px;">
                Google Types: {spot.get('primary_type', '')} {', '.join(spot.get('types', [])[:3])}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Form to agree or modify
    with st.form("trainer_form"):
        col1, col2 = st.columns(2)
        with col1:
            curr_c = spot.get("cuisine", "American")
            c_idx = ALL_CUISINES.index(curr_c) if curr_c in ALL_CUISINES else 0
            selected_cuisine = st.selectbox("Cuisine Style", ALL_CUISINES, index=c_idx)

        with col2:
            curr_m = spot.get("meal_type", "Burgers")
            m_idx = ALL_MEAL_TYPES.index(curr_m) if curr_m in ALL_MEAL_TYPES else 0
            selected_meal = st.selectbox("Meal Category", ALL_MEAL_TYPES, index=m_idx)

        c_btn1, c_btn2 = st.columns(2)
        with c_btn1:
            btn_agree = st.form_submit_button("✅ Agree (Save & Next)", type="primary", use_container_width=True)
        with c_btn2:
            btn_modify = st.form_submit_button("💾 Save Changes & Next", use_container_width=True)

        if btn_agree or btn_modify:
            save_override(
                spot["place_id"],
                spot["name"],
                selected_cuisine,
                selected_meal
            )
            fetch_places_cached.clear()
            st.session_state.trainer_idx = (idx + 1) % len(queue)
            st.rerun()

    # Navigation buttons
    c_prev, c_skip = st.columns(2)
    with c_prev:
        if st.button("⬅️ Previous", use_container_width=True, disabled=idx == 0):
            st.session_state.trainer_idx = max(0, idx - 1)
            st.rerun()
    with c_skip:
        if st.button("Skip Spot ➡️", use_container_width=True):
            st.session_state.trainer_idx = (idx + 1) % len(queue)
            st.rerun()
