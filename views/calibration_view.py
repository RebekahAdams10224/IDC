"""
Global Model Calibration & Active Learning Trainer.
Prioritizes uncertain spots, displays prediction attribution tokens,
tracks dataset distribution health, and feeds augmented data into the classifier.
"""

import streamlit as st
from components.nav import render_header_nav
from config import ALL_CUISINES, ALL_MEAL_TYPES, API_KEY
from services.classifier_store import (
    load_samples,
    save_override,
    get_prediction_breakdown,
)
from services.places import fetch_places_cached
from services.routing import consolidate_chains, get_active_origin, extract_core_brand_name


def render_calibration_screen():
    render_header_nav(key="nav_trainer")

    st.markdown(
        "<div style='text-align: center; margin-bottom: 8px;'>"
        "<h2>🎯 Smart Model Trainer</h2>"
        "<p style='color: #6b7280; font-size: 0.9rem; margin-top: -6px;'>"
        "Active learning sorts the most uncertain restaurants first so your labels maximize model improvement.</p></div>",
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

    # 1. Dataset Health Summary Bar
    samples = load_samples()
    with st.expander(f"📊 Training Corpus Health ({len(samples)} total training samples)", expanded=False):
        cuisine_counts = {}
        for s in samples:
            c = s.get("cuisine", "Unknown")
            cuisine_counts[c] = cuisine_counts.get(c, 0) + 1

        st.caption("Sample counts per cuisine (target at least 3-5 per category for balanced predictions):")
        cols = st.columns(4)
        for i, c in enumerate(ALL_CUISINES):
            cnt = cuisine_counts.get(c, 0)
            col_target = cols[i % 4]
            badge_color = "#15803d" if cnt >= 4 else ("#b45309" if cnt >= 1 else "#dc2626")
            col_target.markdown(
                f"<div style='font-size: 0.82rem; margin-bottom: 4px;'>"
                f"<b>{c}:</b> <span style='color: {badge_color}; font-weight: 700;'>{cnt}</span>"
                f"</div>",
                unsafe_allow_html=True
            )

    # 2. Mode Selector with Uncertainty Option
    c_mode, c_sort = st.columns([1.2, 1])
    with c_mode:
        filter_mode = st.radio(
            "Show:",
            ["Pending Review", "Verified Only", "All Spots"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with c_sort:
        sort_mode = st.selectbox(
            "Sort Queue:",
            ["⚠️ Lowest Confidence (Needs Help)", "⭐ Highest Rating", "🚗 Closest Drive Time"],
            label_visibility="collapsed"
        )

    if filter_mode == "Pending Review":
        queue = [r for r in unique_spots if not r.get("verified", False)]
    elif filter_mode == "Verified Only":
        queue = [r for r in unique_spots if r.get("verified", False)]
    else:
        queue = unique_spots

    if not queue:
        st.success("🎉 All spots in this view have been reviewed!")
        if st.button("Back to Setup", use_container_width=True):
            st.session_state.screen = "setup"
            st.rerun()
        return

    # Calculate active uncertainty & breakdown for the queue
    for spot in queue:
        preds, tokens = get_prediction_breakdown(
            spot["name"],
            spot.get("primary_type", ""),
            spot.get("types", []),
            summary=spot.get("editorial_summary", ""),
            reviews_text=spot.get("reviews_text", "")
        )
        spot["_preds"] = preds
        spot["_tokens"] = tokens
        spot["_top_conf"] = preds[0][1] if preds else 0.0

    if "Lowest Confidence" in sort_mode:
        queue.sort(key=lambda x: x.get("_top_conf", 0.0))
    elif "Highest Rating" in sort_mode:
        queue.sort(key=lambda x: (-x["rating"], x["drive_time"]))
    else:
        queue.sort(key=lambda x: (x["drive_time"], -x["rating"]))

    if "trainer_idx" not in st.session_state:
        st.session_state.trainer_idx = 0

    idx = min(st.session_state.trainer_idx, len(queue) - 1)
    spot = queue[idx]

    st.progress((idx + 1) / len(queue), text=f"Spot {idx + 1} of {len(queue)}")

    # 3. Model Prediction Transparency Card
    preds = spot.get("_preds", [])
    tokens = spot.get("_tokens", [])
    top_conf = spot.get("_top_conf", 0.0)

    conf_pct = int(top_conf * 100)
    conf_color = "#16a34a" if conf_pct >= 60 else ("#d97706" if conf_pct >= 40 else "#dc2626")

    curr_meals = spot.get("meal_types", [spot.get("meal_type", "")])
    rendered_badges = "".join([f'<span class="badge badge-meal">{m}</span>' for m in curr_meals if m])

    st.markdown(
        f'<div class="food-card" style="border: 2px solid #2563eb; margin-top: 6px; margin-bottom: 8px;">'
        f'<div style="display: flex; justify-content: space-between; align-items: center;">'
        f'<h3 style="margin: 0; color: #0f172a; font-weight: 800; font-size: 1.25rem;">{spot["name"]}</h3>'
        f'<span style="font-size: 0.8rem; font-weight: 700; color: {conf_color}; background: #f8fafc; padding: 3px 8px; border-radius: 6px; border: 1px solid #e2e8f0;">'
        f'Model Confidence: {conf_pct}%</span>'
        f'</div>'
        f'<p style="color: #64748b; font-size: 0.85rem; font-weight: 500; margin-top: 4px; margin-bottom: 8px;">'
        f'⭐ {spot["rating"]} ({spot["reviews"]} reviews) • 📍 {spot["address"]}'
        f'</p>'
        f'<div style="margin-bottom: 6px;">'
        f'<span class="badge badge-primary">{spot.get("cuisine", "")}</span>'
        f'{rendered_badges}'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True
    )

    # 4. Model Decision Explanations
    c_prob, c_attr = st.columns([1, 1.2])
    with c_prob:
        st.markdown("<p style='font-size: 0.82rem; font-weight: 700; color: #475569; margin-bottom: 4px;'>🤖 Prediction Distribution:</p>", unsafe_allow_html=True)
        if preds:
            for p_c, p_val in preds:
                st.caption(f"• **{p_c}**: {int(p_val * 100)}%")
        else:
            st.caption("Heuristic fallback active (no ML probabilities).")

    with c_attr:
        st.markdown("<p style='font-size: 0.82rem; font-weight: 700; color: #475569; margin-bottom: 4px;'>🔍 Triggered Word Tokens:</p>", unsafe_allow_html=True)
        if tokens:
            token_badges = " ".join([f"<code style='background: #f1f5f9; color: #1e293b; padding: 2px 5px;'>{t[0]}</code>" for t in tokens])
            st.markdown(f"<div style='font-size: 0.82rem; line-height: 1.6;'>{token_badges}</div>", unsafe_allow_html=True)
        else:
            st.caption("No strong individual n-gram triggers found.")

    # 5. Customer Reviews Expander
    reviews = spot.get("reviews_list", [])
    if not reviews and spot.get("reviews_text"):
        reviews = [spot.get("reviews_text")]

    with st.expander(f"💬 Customer Reviews ({len(reviews)} found)", expanded=False):
        if reviews:
            for i, r in enumerate(reviews, 1):
                clean_r = r.strip().replace('"', "'")
                st.markdown(
                    f'<div style="background: #f8fafc; border-left: 3px solid #3b82f6; padding: 6px 10px; border-radius: 6px; margin-bottom: 6px;">'
                    f'<p style="font-size: 0.82rem; color: #334155; margin: 0;"><b>#{i}:</b> "{clean_r}"</p>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption("No text reviews returned by Google API for this location.")

    # 6. Interactive Active Learning Verification Form
    with st.form(f"trainer_form_{spot['place_id']}"):
        curr_c = spot.get("cuisine", "American")
        c_idx = ALL_CUISINES.index(curr_c) if curr_c in ALL_CUISINES else 0
        selected_cuisine = st.selectbox("Assign Correct Cuisine:", ALL_CUISINES, index=c_idx)

        default_meals = [m for m in curr_meals if m in ALL_MEAL_TYPES]
        selected_meals = st.multiselect(
            "Select Dish / Meal Categories:",
            ALL_MEAL_TYPES,
            default=default_meals,
            placeholder="Select dishes (e.g. Burgers, Wings, Salads...)",
        )

        c_btn1, c_btn2 = st.columns(2)
        with c_btn1:
            btn_agree = st.form_submit_button("✅ Confirm Correct", type="primary", use_container_width=True)
        with c_btn2:
            btn_modify = st.form_submit_button("💾 Save & Retrain", use_container_width=True)

        if btn_agree or btn_modify:
            final_meals = selected_meals if selected_meals else ["Burgers & Sliders"]

            save_override(
                spot["place_id"],
                spot["name"],
                selected_cuisine,
                final_meals,
                primary_type=spot.get("primary_type", ""),
                types=spot.get("types", []),
                summary=spot.get("editorial_summary", ""),
                reviews_text=spot.get("reviews_text", ""),
                address=spot.get("address", ""),
            )

            # Update cache in memory immediately
            spot_brand = extract_core_brand_name(spot["name"], formatted_address=spot.get("address", ""))
            for r in restaurants:
                r_brand = extract_core_brand_name(r["name"], formatted_address=r.get("address", ""))
                if r["place_id"] == spot["place_id"] or r_brand == spot_brand:
                    r["cuisine"] = selected_cuisine
                    r["meal_types"] = final_meals
                    r["meal_type"] = ", ".join(final_meals[:2])
                    r["verified"] = True

            st.session_state.trainer_idx = (idx + 1) % max(1, len(queue))
            st.rerun()

    c_prev, c_skip = st.columns(2)
    with c_prev:
        if st.button("⬅️ Previous Spot", use_container_width=True, disabled=idx == 0):
            st.session_state.trainer_idx = max(0, idx - 1)
            st.rerun()
    with c_skip:
        if st.button("Skip Spot ➡️", use_container_width=True):
            st.session_state.trainer_idx = (idx + 1) % len(queue)
            st.rerun()
