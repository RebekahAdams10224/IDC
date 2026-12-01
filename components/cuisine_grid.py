"""Interactive 1-Tap Tri-State Cuisine Grid Component.

0 = Neutral, 1 = Green (Craving), -1 = Red (Veto)
"""

from config import ALL_CUISINES
import streamlit as st


def toggle_cuisine(c):
  """Deterministic tri-state cycle: 0 -> 1 -> -1 -> 0."""
  current = st.session_state.cuisine_states.get(c, 0)
  if current == 0:
    st.session_state.cuisine_states[c] = 1
  elif current == 1:
    st.session_state.cuisine_states[c] = -1
  else:
    st.session_state.cuisine_states[c] = 0


def render_cuisine_grid():
  """Renders the sleek, equal-sized 3-column tri-state grid."""
  if "cuisine_states" not in st.session_state:
    st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

  # Clean, sleek styling for Neutral, Green, and Red states
  css_rules = [
      """
        /* Base Grid Tile Styling - Equal Sized, Clean Pill Shapes */
        div[data-testid="stHorizontalBlock"]:has(button[key^="cuis_btn_"]) button {
            border-radius: 12px !important;
            height: 2.75rem !important;
            min-height: 2.75rem !important;
            font-size: 0.92rem !important;
            font-weight: 500 !important;
            margin-bottom: 6px !important;
            border: 1px solid rgba(255, 255, 255, 0.12) !important;
            transition: all 0.12s ease !important;
        }
    """
  ]

  for c in ALL_CUISINES:
    val = st.session_state.cuisine_states.get(c, 0)
    safe_key = f"cuis_btn_{c.lower().replace(' ', '_')}"

    if val == 1:
      # SLEEK GREEN (CRAVING) - Smooth, modern emerald
      css_rules.append(f"""
                button[key="{safe_key}"] {{
                    background-color: #16a34a !important;
                    background: #16a34a !important;
                    border: 1.5px solid #22c55e !important;
                    color: #ffffff !important;
                    box-shadow: 0 4px 14px rgba(22, 163, 74, 0.3) !important;
                }}
                button[key="{safe_key}"] p {{
                    color: #ffffff !important;
                    font-weight: 600 !important;
                }}
            """)
    elif val == -1:
      # SLEEK RED (VETO) - Smooth, modern crimson
      css_rules.append(f"""
                button[key="{safe_key}"] {{
                    background-color: #dc2626 !important;
                    background: #dc2626 !important;
                    border: 1.5px solid #ef4444 !important;
                    color: #ffffff !important;
                    box-shadow: 0 4px 14px rgba(220, 38, 38, 0.3) !important;
                }}
                button[key="{safe_key}"] p {{
                    color: #ffffff !important;
                    font-weight: 600 !important;
                }}
            """)

  st.markdown(f"<style>{''.join(css_rules)}</style>", unsafe_allow_html=True)

  # Render 3 equal columns with clean text labels (NO EMOJIS)
  cols = st.columns(3)
  for i, cuisine in enumerate(ALL_CUISINES):
    col = cols[i % 3]
    safe_key = f"cuis_btn_{cuisine.lower().replace(' ', '_')}"

    with col:
      st.button(
          cuisine,  # Clean plain name
          key=safe_key,
          on_click=toggle_cuisine,
          args=(cuisine,),
          use_container_width=True,
      )
