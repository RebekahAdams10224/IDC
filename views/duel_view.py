"""Screen 2: Head-to-Head Side-by-Side Elimination Showdowns with Locked-Row Alignment."""

import streamlit as st
from components.nav import render_header_nav
from config import PRICE_HIERARCHY
from services.duel_engine import start_duel_from_pool


def compute_comparisons(r_a, r_b):
    """
    Computes comparative badges for restaurant A relative to restaurant B.
    Caps at the top 2 highest-impact advantages so comparison badges
    never wrap into multiple lines and throw off card heights.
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

    # 3. Price Comparison
    p_a_str = r_a.get("price", "$$")
    p_b_str = r_b.get("price", "$$")
    idx_a = PRICE_HIERARCHY.index(p_a_str) if p_a_str in PRICE_HIERARCHY else 1
    idx_b = PRICE_HIERARCHY.index(p_b_str) if p_b_str in PRICE_HIERARCHY else 1

    if idx_a < idx_b:
        badges.append('<span class="badge badge-win">💲 Cheaper</span>')
    elif idx_a > idx_b:
        badges.append('<span class="badge badge-diff">✨ Upscale</span>')

    # 4. Reviews Volume
    rev_a = int(r_a.get("reviews", 0))
    rev_b = int(r_b.get("reviews", 0))
    if rev_a >= rev_b * 1.5 and rev_a > 150:
        badges.append('<span class="badge badge-diff">🔥 More popular</span>')

    # Keep at most top 2 so it stays strictly on 1 clean horizontal row
    return badges[:2]


def render_duel_card(r, comp_badges, has_any_badges):
    """
    Renders a competitor card with consistent, spacious internal section heights.
    When neither card has badges, the badge slot collapses completely on both sides.
    When at least one card has badges, both cards reserve the same clean 32px slot.
    """
    # Show at most 2 category tags to ensure single-line fit
    categories = [r.get("cuisine", "")] + [
        m for m in r.get("meal_types", [r.get("meal_type", "")]) if m
    ]
    tag_htmls = [f'<span class="badge badge-primary">{categories[0]}</span>']
    if len(categories) > 1 and categories[1]:
        tag_htmls.append(f'<span class="badge badge-meal">{categories[1]}</span>')
    tag_htmls.append(f'<span class="badge">{r.get("price", "$$")}</span>')

    diff_chips_html = "".join(comp_badges) if comp_badges else ""

    # Synchronized comparison slot
    badge_slot_html = ""
    if has_any_badges:
        badge_slot_html = (
            f'<div style="height: 32px; display: flex; align-items: center; '
            f'overflow: hidden; gap: 4px; margin-top: 6px; margin-bottom: 8px;">'
            f'{diff_chips_html}'
            f'</div>'
        )

    card_html = (
        f'<div class="food-duel-card">'
        # Top Tags (Row 1)
        f'<div style="height: 28px; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; margin-bottom: 6px;">'
        f'{"".join(tag_htmls)}'
        f'</div>'
        # Restaurant Title (Row 2 - 2 lines guaranteed)
        f'<h3 style="margin: 0 0 6px 0; color: #0f172a; font-weight: 700; font-size: 1.25rem; '
        f'height: 52px; line-height: 1.3; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;">'
        f'{r.get("name", "")}'
        f'</h3>'
        # Stats Line (Row 3)
        f'<p style="color: #475569; font-size: 0.88rem; font-weight: 500; height: 20px; margin: 0 0 4px 0; line-height: 20px; overflow: hidden;">'
        f'🚗 {r.get("drive_time", 10)} mins away • ⭐ {r.get("rating", 4.3)} ({r.get("reviews", 100)})'
        f'</p>'
        # Comparison Slot (Row 4 - identical height on both sides)
        f'{badge_slot_html}'
        # Restaurant Description (Row 5 - comfortable 3 lines)
        f'<p style="font-size: 0.90rem; color: #334155; line-height: 1.45; margin: 4px 0 0 0; '
        f'height: 64px; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;">'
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
        "<div style='text-align: center; font-size: 1.2rem; font-weight: 700; margin-bottom: 14px;'>"
        "Pick your favorite to advance!"
        "</div>",
        unsafe_allow_html=True,
    )

    # 1. Calculate comparisons (capped at top 2 differentiators for clean single-line fit)
    champ_badges = compute_comparisons(champ, challenger)
    challenger_badges = compute_comparisons(challenger, champ)
    has_any_badges = bool(champ_badges or challenger_badges)

    # Side-by-Side Dual Columns
    col_champ, col_challenger = st.columns(2, gap="large")

    # Contender A (Champion)
    with col_champ:
        render_duel_card(champ, champ_badges, has_any_badges)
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
        render_duel_card(challenger, challenger_badges, has_any_badges)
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
