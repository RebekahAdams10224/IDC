"""Food Card display components."""

import streamlit as st


def compute_comparison_badges(r, opponent):
    """
    Compares `r` against `opponent` and returns highlight pills for advantages.
    Accounts for review count credibility before awarding rating advantages.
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

    # 2. Credibility-Weighted Rating Advantage
    # Bayesian smoothed rating: R_adj = (v / (v + m)) * R + (m / (v + m)) * C
    # m = minimum review weight threshold (30), C = assumed baseline rating (4.2)
    m = 30.0
    c_prior = 4.2
    r_bayes = ((r_revs / (r_revs + m)) * r_rating) + ((m / (r_revs + m)) * c_prior) if (r_revs + m) > 0 else r_rating
    opp_bayes = ((opp_revs / (opp_revs + m)) * opp_rating) + ((m / (opp_revs + m)) * c_prior) if (opp_revs + m) > 0 else opp_rating

    rating_diff = round(r_rating - opp_rating, 1)

    # Both credible enough (or r has higher bayesian rating with adequate sample)
    if r_bayes - opp_bayes >= 0.18 and r_revs >= 20:
        if opp_revs < 20 and r_revs >= 100:
            badges.append(f"⭐ Proven {r_rating:.1f} ({r_revs:,} reviews)")
        else:
            badges.append(f"⭐ Higher rated (+{rating_diff})")
    elif r_rating >= opp_rating and r_revs >= 300 and opp_revs < 50:
        # High confidence vs unvetted spot with similar star rating
        badges.append(f"⭐ Proven {r_rating:.1f} ({r_revs:,} reviews)")

    # 3. Popularity / Review Volume Advantage
    # Only award if r has significantly more social proof (at least 2.5x more reviews and 200+ total)
    if r_revs >= 200 and r_revs >= (opp_revs * 2.5):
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
