"""Interactive 1-tap Tri-State Cuisine Matrix.

0 = Neutral, 1 = Green Craving (✓), -1 = Red Veto (✕)
Rendered natively to guarantee immediate live-count recalculation without iframe sandbox latency.
"""

from config import ALL_CUISINES
import streamlit as st


def render_cuisine_grid():
    if "cuisine_states" not in st.session_state:
        st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

    # CSS to style Streamlit buttons into the exact 8x3 grid tiles
    st.markdown(
        """
        <style>
        div[data-testid="column"] button.grid-tile {
            border-radius: 12px !important;
            height: 48px !important;
            min-height: 48px !important;
            font-size: 0.88rem !important;
            font-weight: 500 !important;
            margin-top: 0 !important;
            margin-bottom: 0 !important;
            padding: 0 4px !important;
            transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1) !important;
            box-shadow: 0 2px 5px rgba(0,0,0,0.25) !important;
            width: 100% !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
        }
        div[data-testid="column"] button.grid-tile:active {
            transform: scale(0.96) !important;
        }

        /* State 0: Neutral */
        div[data-testid="column"] button.tile-state-0 {
            background-color: #1e293b !important;
            border: 1px solid #334155 !important;
            color: #f1f5f9 !important;
        }
        div[data-testid="column"] button.tile-state-0:hover {
            background-color: #273549 !important;
            border-color: #475569 !important;
            color: #ffffff !important;
        }

        /* State 1: Craving (Green) */
        div[data-testid="column"] button.tile-state-1 {
            background: linear-gradient(135deg, #16a34a, #15803d) !important;
            border: 1.5px solid #4ade80 !important;
            color: #ffffff !important;
            font-weight: 700 !important;
            box-shadow: 0 4px 14px rgba(22, 163, 74, 0.45) !important;
        }

        /* State -1: Veto (Red) */
        div[data-testid="column"] button.tile-state-neg1 {
            background: linear-gradient(135deg, #dc2626, #b91c1c) !important;
            border: 1.5px solid #f87171 !important;
            color: #ffffff !important;
            font-weight: 700 !important;
            box-shadow: 0 4px 14px rgba(220, 38, 38, 0.45) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # 8 rows x 3 columns
    for row_idx in range(0, len(ALL_CUISINES), 3):
        cols = st.columns(3, gap="small")
        row_cuisines = ALL_CUISINES[row_idx : row_idx + 3]
        for col, cuisine_name in zip(cols, row_cuisines):
            with col:
                curr_state = st.session_state.cuisine_states.get(cuisine_name, 0)
                if curr_state == 1:
                    label = f"✓ {cuisine_name}"
                    css_class = "grid-tile tile-state-1"
                elif curr_state == -1:
                    label = f"✕ {cuisine_name}"
                    css_class = "grid-tile tile-state-neg1"
                else:
                    label = cuisine_name
                    css_class = "grid-tile tile-state-0"

                # Tag button with its unique CSS class
                st.markdown(
                    f'<div class="{css_class}">',
                    unsafe_allow_html=True,
                )
                if st.button(
                    label,
                    key=f"cgrid_btn_{cuisine_name}",
                    use_container_width=True,
                ):
                    # Tri-state transition: 0 -> 1 -> -1 -> 0
                    if curr_state == 0:
                        st.session_state.cuisine_states[cuisine_name] = 1
                    elif curr_state == 1:
                        st.session_state.cuisine_states[cuisine_name] = -1
                    else:
                        st.session_state.cuisine_states[cuisine_name] = 0
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
