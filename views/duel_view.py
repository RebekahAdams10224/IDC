"""Screen 2: Head-to-Head Elimination Showdowns."""

import streamlit as st
from components.cards import render_restaurant_card
from components.nav import render_header_nav
from services.duel_engine import start_duel_from_pool


def render_duel_screen():
  render_header_nav()
  champ = st.session_state.duel_champion
  challenger = st.session_state.duel_challenger

  progress_val = st.session_state.round_num / st.session_state.total_rounds
  st.progress(
      progress_val,
      text=(
          f"Restaurant Showdown {st.session_state.round_num} of"
          f" {st.session_state.total_rounds}"
      ),
  )

  st.markdown(
      "<div style='text-align: center; font-size: 1.15rem; font-weight: 700;"
      " margin-bottom: 12px;'>Which spot sounds better?</div>",
      unsafe_allow_html=True,
  )

  # Contender A (Champ compared against Challenger)
  with st.container():
    render_restaurant_card(champ, opponent=challenger)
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

  st.markdown(
      "<div style='text-align: center; font-weight: 800; color: #9ca3af;"
      " margin: 8px 0;'>— OR —</div>",
      unsafe_allow_html=True,
  )

  # Contender B (Challenger compared against Champ)
  with st.container():
    render_restaurant_card(challenger, opponent=champ)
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
            "You've passed on the available spots! Try expanding your drive"
            " time."
        )
        st.session_state.screen = "setup"
      st.rerun()
