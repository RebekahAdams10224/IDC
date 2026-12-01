"""Interactive 1-Tap Tri-State Cuisine Grid Component.

0 = Neutral, 1 = Green (Craving), -1 = Red (Veto)
"""

from config import ALL_CUISINES
import streamlit as st


def render_cuisine_grid():
  """Renders the sleek, equal-sized 3-column tri-state grid with working colors."""
  if "cuisine_states" not in st.session_state:
    st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

  # Build CSS rules using Streamlit's official button containers
  active_styles = []

  # Clean base tile styling
  active_styles.append("""
        .stButton>button {
            border-radius: 12px;
            height: 2.85rem;
            font-size: 0.95rem;
            font-weight: 500;
            transition: all 0.12s ease;
        }
    """)

  for c in ALL_CUISINES:
    val = st.session_state.cuisine_states.get(c, 0)
    safe_c = c.lower().replace(" ", "_")

    if val == 1:
      # ORIGINAL CRAVING GREEN
      active_styles.append(f"""
                div:has(> button[key="cuis_btn_{safe_c}"]) button,
                button[data-testid*="cuis_btn_{safe_c}"] {{
                    background-color: #16a34a !important;
                    background: #16a34a !important;
                    border: 1.5px solid #22c55e !important;
                    color: #ffffff !important;
                    box-shadow: 0 4px 12px rgba(22, 163, 74, 0.35) !important;
                }}
                div:has(> button[key="cuis_btn_{safe_c}"]) button p,
                button[data-testid*="cuis_btn_{safe_c}"] p {{
                    color: #ffffff !important;
                    font-weight: 600 !important;
                }}
            """)
    elif val == -1:
      # ORIGINAL VETO RED
      active_styles.append(f"""
                div:has(> button[key="cuis_btn_{safe_c}"]) button,
                button[data-testid*="cuis_btn_{safe_c}"] {{
                    background-color: #dc2626 !important;
                    background: #dc2626 !important;
                    border: 1.5px solid #ef4444 !important;
                    color: #ffffff !important;
                    box-shadow: 0 4px 12px rgba(220, 38, 38, 0.35) !important;
                }}
                div:has(> button[key="cuis_btn_{safe_c}"]) button p,
                button[data-testid*="cuis_btn_{safe_c}"] p {{
                    color: #ffffff !important;
                    font-weight: 600 !important;
                }}
            """)

  st.markdown(
      f"<style>{''.join(active_styles)}</style>", unsafe_allow_html=True
  )

  # Render 3 equal columns with instant state toggle
  cols = st.columns(3)
  for i, cuisine in enumerate(ALL_CUISINES):
    col = cols[i % 3]
    safe_c = cuisine.lower().replace(" ", "_")
    btn_key = f"cuis_btn_{safe_c}"

    with col:
      if st.button(cuisine, key=btn_key, use_container_width=True):
        # 1-Tap Toggle Cycle: 0 -> 1 -> -1 -> 0
        curr = st.session_state.cuisine_states.get(cuisine, 0)
        if curr == 0:
          st.session_state.cuisine_states[cuisine] = 1
        elif curr == 1:
          st.session_state.cuisine_states[cuisine] = -1
        else:
          st.session_state.cuisine_states[cuisine] = 0
        st.rerun()
