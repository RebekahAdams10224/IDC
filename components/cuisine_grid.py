"""
Interactive 1-Tap Tri-State Cuisine Grid Component.
0 = Neutral (Slate Blue), 1 = Green (Craving), -1 = Red (Veto)
"""

import streamlit as st
from config import ALL_CUISINES


def render_cuisine_grid():
    """Renders the sleek 3-column tri-state grid with the rich Blue, Green, and Red palette."""
    if "cuisine_states" not in st.session_state:
        st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

    # Rich, beautiful CSS matching img_2 and img_3
    st.markdown("""
    <style>
        /* 1. NEUTRAL STATE: Muted Slate-Blue Tiles */
        .grid-tile button {
            background-color: #1e293b !important;
            background: #1e293b !important;
            border: 1px solid #334155 !important;
            border-radius: 12px !important;
            height: 2.85rem !important;
            min-height: 2.85rem !important;
            color: #f1f5f9 !important;
            font-size: 0.94rem !important;
            font-weight: 500 !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.2) !important;
            transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1) !important;
            width: 100% !important;
            margin-bottom: 4px !important;
        }
        .grid-tile button:hover {
            background-color: #273549 !important;
            background: #273549 !important;
            border-color: #475569 !important;
            color: #ffffff !important;
            transform: translateY(-1px) !important;
        }
        .grid-tile button p {
            color: #f1f5f9 !important;
            font-weight: 500 !important;
        }

        /* 2. GREEN CRAVING STATE: Glowing Emerald */
        .tile-green button {
            background: linear-gradient(135deg, #16a34a, #15803d) !important;
            background-color: #16a34a !important;
            border: 1.5px solid #4ade80 !important;
            color: #ffffff !important;
            box-shadow: 0 4px 16px rgba(34, 197, 94, 0.45) !important;
            transform: translateY(-1px) !important;
        }
        .tile-green button:hover {
            background: linear-gradient(135deg, #15803d, #166534) !important;
            border-color: #86efac !important;
        }
        .tile-green button p {
            color: #ffffff !important;
            font-weight: 700 !important;
            text-shadow: 0 1px 2px rgba(0, 0, 0, 0.25) !important;
        }

        /* 3. RED VETO STATE: Glowing Crimson */
        .tile-red button {
            background: linear-gradient(135deg, #dc2626, #b91c1c) !important;
            background-color: #dc2626 !important;
            border: 1.5px solid #f87171 !important;
            color: #ffffff !important;
            box-shadow: 0 4px 16px rgba(220, 38, 38, 0.45) !important;
            transform: translateY(-1px) !important;
        }
        .tile-red button:hover {
            background: linear-gradient(135deg, #b91c1c, #991b1b) !important;
            border-color: #fca5a5 !important;
        }
        .tile-red button p {
            color: #ffffff !important;
            font-weight: 700 !important;
            text-shadow: 0 1px 2px rgba(0, 0, 0, 0.25) !important;
        }
    </style>
    """, unsafe_allow_html=True)

    # 3-column equal grid
    cols = st.columns(3)
    for i, cuisine in enumerate(ALL_CUISINES):
        col = cols[i % 3]
        val = st.session_state.cuisine_states.get(cuisine, 0)

        if val == 1:
            wrapper_class = "grid-tile tile-green"
        elif val == -1:
            wrapper_class = "grid-tile tile-red"
        else:
            wrapper_class = "grid-tile"

        with col:
            st.markdown(f'<div class="{wrapper_class}">', unsafe_allow_html=True)
            if st.button(cuisine, key=f"grid_tile_{i}", use_container_width=True):
                # Deterministic Tri-State Toggle
                if val == 0:
                    st.session_state.cuisine_states[cuisine] = 1
                elif val == 1:
                    st.session_state.cuisine_states[cuisine] = -1
                else:
                    st.session_state.cuisine_states[cuisine] = 0
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
