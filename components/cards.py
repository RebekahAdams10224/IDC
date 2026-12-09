"""Food Card display components."""

import streamlit as st


def compute_comparison_badges(r, opponent):
    """
    Compares `r` against `opponent` and returns highlight pills for advantages.
    Only computes and displays when actively on the 'duel' screen.
    """
    if st.session_state.get("screen") != "duel" or not opponent:
        return []

    badges = []

    r_time = r.get("drive_time", 0)
    opp_time = opponent.get("drive_time", 0)

    r_rating = float(r.get("rating", 0) or 0)
    opp_rating = float(opponent.get("rating", 0) or 0)

    r_revs = int(r.get("reviews", 0) or 0)
    opp_revs = int(opponent.get("reviews", 0) or 0)

    # 1. Drive Time advantage (at least 2 mins closer)
    time_diff = opp_time - r_time
    if time_diff >= 2:
        badges.append(f"🚗 {time_diff}m closer")

    # 2. Rating & Credibility Evaluation
    # Strictly require raw r_rating > opp_rating to say "Higher rated"
    # Never claim "Higher rated" if the raw star value is lower or equal.
    rating_diff = round(r_rating - opp_rating, 1)

    if rating_diff >= 0.2:
        # Candidate has higher raw stars.
        # Only grant "Higher rated" if candidate has a credible baseline of reviews (>= 15)
        # OR if both are low sample size.
        if r_revs >= 15 or (r_revs >= opp_revs and opp_revs < 15):
            badges.append(f"⭐ Higher rated (+{rating_diff})")
    elif rating_diff < 0:
        # Candidate has lower raw stars, so NEVER call it "Higher rated".
        # However, if candidate is well-established (e.g. 4.8 with 30+ reviews)
        # while the opponent is unverified noise (e.g. 5.0 with only 1-5 reviews),
        # recognize candidate's proven track record:
        if r_revs >= 25 and opp_revs < 10 and r_rating >= 4.5:
            badges.append(f"⭐ Proven {r_rating:.1f} ({r_revs} reviews)")

    # 3. Popularity / Review Volume Advantage
    # Awarded when candidate has substantial social proof advantage (at least 2.5x more reviews)
    if r_revs >= 100 and r_revs >= (opp_revs * 2.5):
        if r_revs >= 1000:
            badges.append(f"🔥 {r_revs:,}+ reviews")
        else:
            badges.append(f"🔥 +{r_revs - opp_revs:,} reviews")

    # 4. Price advantage
    price_ranks = {"$": 1, "$$": 2, "$$$": 3, "$$$$": 4}
    r_price_rank = price_ranks.get(r.get("price", "$$"), 2)
    opp_price_rank = price_ranks.get(opponent.get("price", "$$"), 2)
    if opp_price_rank > r_price_rank:
        badges.append("💲 Cheaper")

    return badges


def render_restaurant_card(r, opponent=None):
    meal_badges = "".join(
        [
            f'<span class="badge badge-meal">{m}</span>'
            for m in r.get("meal_types", [r.get("meal_type", "")])
            if m
        ]
    )

    # Compute comparison badges strictly when in duel view and opponent is supplied
    adv_badges_list = compute_comparison_badges(r, opponent)
    comparison_row_html = ""
    if adv_badges_list:
        badges_spans = "".join(
            [f'<span class="badge badge-advantage">{badge}</span>' for badge in adv_badges_list]
        )
        comparison_row_html = f'<div style="margin-top: 2px; margin-bottom: 6px;">{badges_spans}</div>'

    card_html = (
        f'<div class="food-card">'
        f'<div style="margin-bottom: 8px;">'
        f'<span class="badge badge-primary">{r.get("cuisine", "")}</span>'
        f'{meal_badges}'
        f'<span class="badge">{r.get("price", "$$")}</span>'
        f'</div>'
        f'<h3 style="margin-top: 4px; margin-bottom: 4px; color: #0f172a; font-weight: 700; font-size: 1.25rem;">{r.get("name", "")}</h3>'
        f'{comparison_row_html}'
        f'<p style="color: #475569; font-size: 0.86rem; font-weight: 500; margin-bottom: 8px;">🚗 {r.get("drive_time", 10)} mins away • ⭐ {r.get("rating", 4.3)} ({r.get("reviews", 100)})</p>'
        f'<p style="font-size: 0.92rem; color: #334155; line-height: 1.4; margin-bottom: 0;">{r.get("desc", "")}</p>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def render_directory_card(r):
    nav_url = f"https://www.google.com/maps/dir/?api=1&destination={r.get('lat', 0)},{r.get('lng', 0)}"
    meal_badges = "".join(
        [
            f'<span class="badge badge-meal">{m}</span>'
            for m in r.get("meal_types", [r.get("meal_type", "")])
            if m
        ]
    )

    card_html = (
        f'<div class="food-card">'
        f'<div style="display: flex; justify-content: space-between; align-items: flex-start;">'
        f'<div style="flex-wrap: wrap;">'
        f'<span class="badge badge-primary">{r.get("cuisine", "")}</span>'
        f'{meal_badges}'
        f'<span class="badge">{r.get("price", "$$")}</span>'
        f'</div>'
        f'<span style="font-weight: 700; color: #2563eb; font-size: 0.88rem; white-space: nowrap; margin-left: 8px;">🚗 {r.get("drive_time", 10)} mins</span>'
        f'</div>'
        f'<h3 style="margin-top: 8px; margin-bottom: 4px; color: #0f172a; font-weight: 700; font-size: 1.25rem;">{r.get("name", "")}</h3>'
        f'<p style="color: #475569; font-size: 0.86rem; font-weight: 500; margin-bottom: 6px;">⭐ {r.get("rating", 4.3)} ({r.get("reviews", 100)} reviews)</p>'
        f'<p style="font-size: 0.90rem; color: #334155; line-height: 1.4; margin-bottom: 10px;">{r.get("desc", "")}</p>'
        f'<div style="display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #f1f5f9; padding-top: 8px; margin-top: 4px;">'
        f'<span style="font-size: 0.80rem; color: #64748b; max-width: 70%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">📍 {r.get("address", "")}</span>'
        f'<a href="{nav_url}" target="_blank" style="text-decoration: none; font-size: 0.85rem; font-weight: 600; color: #2563eb;">Directions ➡️</a>'
        f'</div>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)
