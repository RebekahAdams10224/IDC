"""Interactive 1-Tap Tri-State Cuisine Grid Component.

Restores the exact equidistant, colored layout from img_3.
"""

from config import ALL_CUISINES
import streamlit as st


def render_cuisine_grid():
  if "cuisine_states" not in st.session_state:
    st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

  # Build specific CSS for each tile by its exact button key
  styles = [
      """
        /* 1. Base Equal-Sized Sleek Slate-Blue Tiles (img_3) */
        div[data-testid="stHorizontalBlock"] button {
            background-color: #1e293b !important;
            background: #1e293b !important;
            border: 1px solid #334155 !important;
            border-radius: 12px !important;
            height: 3rem !important;
            min-height: 3rem !important;
            color: #f1f5f9 !important;
            font-size: 0.95rem !important;
            font-weight: 500 !important;
            box-shadow: 0 2px 5px rgba(0,0,0,0.2) !important;
            transition: all 0.15s ease !important;
            width: 100% !important;
            margin: 0 !important;
        }
        div[data-testid="stHorizontalBlock"] button:hover {
            background-color: #334155 !important;
            border-color: #475569 !important;
            color: #ffffff !important;
        }
        div[data-testid="stHorizontalBlock"] button p {
            color: #f1f5f9 !important;
            font-weight: 500 !important;
        }
    """
  ]

  for i, c in enumerate(ALL_CUISINES):
    val = st.session_state.cuisine_states.get(c, 0)
    key_name = f"c_btn_{i}"

    if val == 1:
      # 2. VIBRANT GREEN (CRAVING)
      styles.append(f"""
                div[data-testid="stHorizontalBlock"] button[key="{key_name}"],
                div[data-testid="stHorizontalBlock"] div:has(button[key="{key_name}"]) button {{
                    background-color: #16a34a !important;
                    background: #16a34a !important;
                    border: 1.5px solid #22c55e !important;
                    color: #ffffff !important;
                    box-shadow: 0 4px 14px rgba(22, 163, 74, 0.4) !important;
                }}
                div[data-testid="stHorizontalBlock"] div:has(button[key="{key_name}"]) button p {{
                    color: #ffffff !important;
                    font-weight: 700 !important;
                }}
            """)
    elif val == -1:
      # 3. VIBRANT RED (VETO)
      styles.append(f"""
                div[data-testid="stHorizontalBlock"] button[key="{key_name}"],
                div[data-testid="stHorizontalBlock"] div:has(button[key="{key_name}"]) button {{
                    background-color: #dc2626 !important;
                    background: #dc2626 !important;
                    border: 1.5px solid #ef4444 !important;
                    color: #ffffff !important;
                    box-shadow: 0 4px 14px rgba(220, 38, 38, 0.4) !important;
                }}
                div[data-testid="stHorizontalBlock"] div:has(button[key="{key_name}"]) button p {{
                    color: #ffffff !important;
                    font-weight: 700 !important;
                }}
            """)

  st.markdown(f"<style>{''.join(styles)}</style>", unsafe_allow_html=True)

  # Render in clean 3-column rows (no markdown divs around buttons)
  cols = st.columns(3)
  for i, cuisine in enumerate(ALL_CUISINES):
    col = cols[i % 3]
    with col:
      if st.button(cuisine, key=f"c_btn_{i}", use_container_width=True):
        val = st.session_state.cuisine_states.get(cuisine, 0)
        if val == 0:
          st.session_state.cuisine_states[cuisine] = 1
        elif val == 1:
          st.session_state.cuisine_states[cuisine] = -1
        else:
          st.session_state.cuisine_states[cuisine] = 0
        st.rerun()
