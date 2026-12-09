"""Screen 2: Head-to-Head Side-by-Side Elimination Showdowns with Pixel-Identical Heights."""

import streamlit as st
from components.nav import render_header_nav
from config import PRICE_HIERARCHY
from services.duel_engine import start_duel_from_pool


def compute_comparisons(r_a, r_b):
    """
    Computes comparative badges for restaurant A relative to restaurant B.
    Returns a list of formatted HTML badge strings.
    """
    badges = []

    # 1. Drive Time Delta
    t_a = r_a.get("drive_time", 10)
    t_b = r_b.get("drive_time", 10)
    diff_t = t_b - t_a
    if diff_t > 0:
        badges.append(f'<span class="badge badge-win">🚗 {diff_t}m closer</span>')

    # 2. Rating Delta
    rate_a = round(float(r_a.get("rating", 4.0)), 1)
    rate_b = round(float(r_b.get("rating", 4.0)), 1)
    if rate_a > rate_b:
        diff_r = round(rate_a - rate_b, 1)
        badges.append(f'<span class="badge badge-win">⭐ Higher rated (+{diff_r})</span>')

    # 3. Reviews Volume (social proof)
    rev_a = int(r_a.get("reviews", 0))
    rev_b = int(r_b.get("reviews", 0))
    if rev_a >= rev_b * 1.5 and rev_a > 150:
        badges.append('<span class="badge badge-diff">🔥 More popular</span>')

    # 4. Price Comparison
    p_a_str = r_a.get("price", "$$")
    p_b_str = r_b.get("price", "$$")
    idx_a = PRICE_HIERARCHY.index(p_a_str) if p_a_str in PRICE_HIERARCHY else 1
    idx_b = PRICE_HIERARCHY.index(p_b_str) if p_b_str in PRICE_HIERARCHY else 1

    if idx_a < idx_b:
        badges.append('<span class="badge badge-win">💲 Cheaper</span>')
    elif idx_a > idx_b:
        badges.append('<span class="badge badge-diff">✨ Upscale</span>')

    return badges


def render_duel_card(r, comp_badges):
    """
    Renders an exact fixed-geometry card where tags, title, stats, badges,
    and descriptions occupy fixed vertical budget slots across both columns.
    """
    meal_badges = "".join(
        [
            f'<span class="badge badge-meal">{m}</span>'
            for m in r.get("meal_types", [r.get("meal_type", "")])[:2]
            if m
        ]
    )

    diff_chips_html = "".join(comp_badges) if comp_badges else ""

    card_html = (
        f'<div class="food-duel-card">'
        # Top Tags Row: Fixed 26px height, single-line clip
        f'<div style="height: 26px; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; margin-bottom: 4px;">'
        f'<span class="badge badge-primary">{r.get("cuisine", "")}</span>'
        f'{meal_badges}'
        f'<span class="badge">{r.get("price", "$$")}</span>'
        f'</div>'
        # Restaurant Title: Fixed 48px height (2-line clamp)
        f'<h3 style="margin-top: 2px; margin-bottom: 4px; color: #0f172a; font-weight: 700; font-size: 1.15rem; '
        f'height: 48px; line-height: 1.25; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;">'
        f'{r.get("name", "")}'
        f'</h3>'
        # Stats Line: Fixed 20px height
        f'<p style="color: #475569; font-size: 0.84rem; font-weight: 500; height: 20px; margin: 0 0 6px 0; line-height: 20px; overflow: hidden;">'
        f'🚗 {r.get("drive_time", 10)} mins • ⭐ {r.get("rating", 4.3)} ({r.get("reviews", 100)})'
        f'</p>'
        # Dedicated 2-Row Comparison Badge Slot: Fixed 58px height
        f'<div style="height: 58px; overflow: hidden; display: flex; flex-wrap: wrap; align-content: flex-start; gap: 2px; margin-bottom: 6px;">'
        f'{diff_chips_html}'
        f'</div>'
        # Description: Fixed 3-line clamp height
        f'<p style="font-size: 0.86rem; color: #334155; line-height: 1.38; margin: 0; '
        f'display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;">'
        f'{r.get("desc", "")}'
        f'</p>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def render_duel_screen():
    render_header_nav()
    champ = st.session_state.duel_champion
    challenger = st.session_state.duel_challenger

    progress_val = st.session_state.round_num / st.session_state.total_rounds
    st.progress(
        progress_val,
        text=(
            f"Restaurant Showdown {st.session_state.round_num} of {st.session_state.total_rounds}"
        ),
    )

    st.markdown(
        "<div style='text-align: center; font-size: 1.15rem; font-weight: 700; margin-bottom: 12px;'>"
        "Pick your favorite to advance!"
        "</div>",
        unsafe_allow_html=True,
    )

    # Calculate comparison advantages relative to each other
    champ_badges = compute_comparisons(champ, challenger)
    challenger_badges = compute_comparisons(challenger, champ)

    # Side-by-Side Dual Columns
    col_champ, col_challenger = st.columns(2, gap="medium")

    # Contender A (Champion)
    with col_champ:
        render_duel_card(champ, champ_badges)
        if st.button(
            f"😋 Choose {champ['name']}",
            key="btn_champ",
            type="primary",
            use_container_width=True,
        ):
            if st.session_state.duel_queue:
                st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
                st.session_state.round_num += 1
                st.rerun()
            else:
                st.session_state.screen = "winner"
                st.rerun()

    # Contender B (Challenger)
    with col_challenger:
        render_duel_card(challenger, challenger_badges)
        if st.button(
            f"😋 Choose {challenger['name']}",
            key="btn_challenger",
            type="primary",
            use_container_width=True,
        ):
            st.session_state.duel_champion = challenger
            if st.session_state.duel_queue:
                st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
                st.session_state.round_num += 1
                st.rerun()
            else:
                st.session_state.screen = "winner"
                st.rerun()

    st.write("")
    if st.button("🚫 Pass on Both", use_container_width=True):
        st.session_state.rejected_ids.add(champ["place_id"])
        st.session_state.rejected_ids.add(challenger["place_id"])
        if len(st.session_state.duel_queue) >= 2:
            st.session_state.duel_champion = st.session_state.duel_queue.pop(0)
            st.session_state.duel_challenger = st.session_state.duel_queue.pop(0)
            st.session_state.round_num += 1
            st.rerun()
        else:
            refreshed = start_duel_from_pool()
            if not refreshed:
                st.warning(
                    "You've passed on the available spots! Try expanding your drive time or relaxing filters."
                )
                st.session_state.screen = "setup"
            st.rerun()
