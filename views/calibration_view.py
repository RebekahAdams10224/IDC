"""
Interactive Classifier Trainer Screen.
Provides a clear human-in-the-loop validation flow, uses genuine Google API
editorial summaries and verified customer reviews for ML retraining.
"""

import streamlit as st
from components.nav import render_header_nav
from config import ALL_CUISINES, ALL_MEAL_TYPES, API_KEY
from services.classifier_store import save_override
from services.places import fetch_places_cached
from services.routing import consolidate_chains, get_active_origin


def render_calibration_screen():
    render_header_nav(key="nav_trainer")

    st.markdown(
        "<div style='text-align: center; margin-bottom: 12px;'>"
        "<h2>🎯 Model Calibration Trainer</h2>"
        "<p style='color: #6b7280; font-size: 0.9rem; margin-top: -6px;'>"
        "Label and calibrate restaurants. Verified entries immediately retrain the underlying machine learning model using authentic reviews and API metadata.</p></div>",
        unsafe_allow_html=True,
    )

    lat, lng = get_active_origin()
    addr_name = st.session_state.get("single_location_input", "")

    restaurants = fetch_places_cached(
        API_KEY, round(lat, 3), round(lng, 3), location_name=addr_name
    )
    unique_spots = consolidate_chains(restaurants)

    if not unique_spots:
        st.warning("No local restaurants found. Check your location settings.")
        return

    filter_mode = st.radio(
        "Show:",
        ["Pending Review", "All Spots", "Verified Only"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if filter_mode == "Pending Review":
        queue = [r for r in unique_spots if not r.get("verified", False)]
    elif filter_mode == "Verified Only":
        queue = [r for r in unique_spots if r.get("verified", False)]
    else:
        queue = unique_spots

    st.caption(f"Total spots in current filter: **{len(queue)}**")

    if not queue:
        st.success("🎉 All spots in this view have been reviewed!")
        if st.button("Back to Setup", use_container_width=True):
            st.session_state.screen = "setup"
            st.rerun()
        return

    if "trainer_idx" not in st.session_state:
        st.session_state.trainer_idx = 0

    idx = min(st.session_state.trainer_idx, len(queue) - 1)
    spot = queue[idx]

    st.progress((idx + 1) / len(queue), text=f"Spot {idx + 1} of {len(queue)}")

    verified_badge = "✅ Verified" if spot.get("verified") else "⏳ Unreviewed"
    badge_color = "#15803d" if spot.get("verified") else "#b45309"

    curr_meals = spot.get("meal_types", [spot.get("meal_type", "")])
    rendered_badges = "".join(
        [f'<span class="badge badge-meal">{m}</span>' for m in curr_meals if m]
    )

    review_snippet = spot.get("reviews_text", "")
    review_preview = f"<p style='font-size: 0.80rem; color: #64748b; font-style: italic; margin-top: 6px; margin-bottom: 0;'>💬 Review snippet: \"{review_snippet[:140]}...\"</p>" if review_snippet else ""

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
            <div style="margin-bottom: 6px;">
                <span class="badge badge-primary">{spot.get('cuisine')}</span>
                {rendered_badges}
            </div>
            <p style="font-size: 0.82rem; color: #6b7280; font-style: italic; margin-bottom: 0px;">
                Google Types: {spot.get('primary_type', '')} {', '.join(spot.get('types', [])[:3])}
            </p>
            {review_preview}
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form(f"trainer_form_{spot['place_id']}"):
        curr_c = spot.get("cuisine", "American")
        c_idx = ALL_CUISINES.index(curr_c) if curr_c in ALL_CUISINES else 0
        selected_cuisine = st.selectbox("Cuisine Style", ALL_CUISINES, index=c_idx)

        default_meals = [m for m in curr_meals if m in ALL_MEAL_TYPES]
        selected_meals = st.multiselect(
            "Meal Categories (Select all that apply)",
            ALL_MEAL_TYPES,
            default=default_meals,
            placeholder="Select dishes (e.g. Burgers, Wings, Salads...)",
        )

        c_btn1, c_btn2 = st.columns(2)
        with c_btn1:
            btn_agree = st.form_submit_button("✅ Confirm Correct", type="primary", use_container_width=True)
        with c_btn2:
            btn_modify = st.form_submit_button("💾 Save Updates", use_container_width=True)

        if btn_agree or btn_modify:
            final_meals = selected_meals if selected_meals else ["Burgers & Sliders"]

            # Save with genuine Google API summary AND customer review text
            save_override(
                spot["place_id"],
                spot["name"],
                selected_cuisine,
                final_meals,
                primary_type=spot.get("primary_type", ""),
                types=spot.get("types", []),
                summary=spot.get("editorial_summary", ""),
                reviews_text=spot.get("reviews_text", ""),
            )

            # Update cache entry in place
            clean_name = spot["name"].split("-")[0].split("#")[0].strip().lower()
            for r in restaurants:
                r_clean = r["name"].split("-")[0].split("#")[0].strip().lower()
                if r["place_id"] == spot["place_id"] or r_clean == clean_name:
                    r["cuisine"] = selected_cuisine
                    r["meal_types"] = final_meals
                    r["meal_type"] = ", ".join(final_meals[:2])
                    r["verified"] = True

            st.session_state.trainer_idx = (idx + 1) % max(1, len(queue))
            st.rerun()

    c_prev, c_skip = st.columns(2)
    with c_prev:
        if st.button("⬅️ Previous", use_container_width=True, disabled=idx == 0):
            st.session_state.trainer_idx = max(0, idx - 1)
            st.rerun()
    with c_skip:
        if st.button("Skip Spot ➡️", use_container_width=True):
            st.session_state.trainer_idx = (idx + 1) % len(queue)
            st.rerun()
