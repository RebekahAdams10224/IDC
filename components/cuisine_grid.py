"""
Interactive 1-tap Tri-State Cuisine Matrix.
0 = Neutral, 1 = Green Craving (✓), -1 = Red Veto (✕)
Native reactive Streamlit implementation for instant state synchronization.
"""

import streamlit as st
from config import ALL_CUISINES


def render_cuisine_grid():
    if "cuisine_states" not in st.session_state:
        st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

    # Custom styling for native tri-state cuisine buttons
    st.markdown(
        """
        <style>
        div[data-testid="column"] button[key^="c_btn_"] {
            border-radius: 12px !important;
            height: 44px !important;
            min-height: 44px !important;
            font-size: 0.86rem !important;
            font-weight: 600 !important;
            padding: 0 4px !important;
            margin-top: 2px !important;
            margin-bottom: 2px !important;
            box-shadow: 0 2px 5px rgba(0,0,0,0.06) !important;
            transition: all 0.12s ease !important;
        }
        
        /* 1. Neutral (State 0) */
        div[data-testid="column"] button[key^="c_btn_"][data-state="0"] {
            background-color: #f8fafc !important;
            border: 1.5px solid #cbd5e1 !important;
            color: #334155 !important;
        }
        div[data-testid="column"] button[key^="c_btn_"][data-state="0"]:hover {
            background-color: #f1f5f9 !important;
            border-color: #94a3b8 !important;
            color: #0f172a !important;
        }

        /* 2. Craving (State 1: Green) */
        div[data-testid="column"] button[key^="c_btn_"][data-state="1"] {
            background: linear-gradient(135deg, #16a34a, #15803d) !important;
            border: 1.5px solid #16a34a !important;
            color: #ffffff !important;
            box-shadow: 0 3px 10px rgba(22, 163, 74, 0.35) !important;
        }

        /* 3. Veto (State -1: Red) */
        div[data-testid="column"] button[key^="c_btn_"][data-state="-1"] {
            background: linear-gradient(135deg, #dc2626, #b91c1c) !important;
            border: 1.5px solid #dc2626 !important;
            color: #ffffff !important;
            box-shadow: 0 3px 10px rgba(220, 38, 38, 0.35) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # 3-Column Grid for the 24 Cuisines
    cols = st.columns(3)
    for i, cuis in enumerate(ALL_CUISINES):
        curr_state = st.session_state.cuisine_states.get(cuis, 0)
        col = cols[i % 3]

        if curr_state == 1:
            label = f"✓ {cuis}"
        elif curr_state == -1:
            label = f"✕ {cuis}"
        else:
            label = cuis

        with col:
            # Inject data-state attribute into DOM so CSS styles it cleanly
            st.markdown(
                f"""
                <script>
                const btn = window.parent.document.querySelector('button[key="c_btn_{i}"]');
                if (btn) btn.setAttribute('data-state', '{curr_state}');
                </script>
                """,
                unsafe_allow_html=True,
            )

            if st.button(
                label,
                key=f"c_btn_{i}",
                use_container_width=True,
            ):
                # Cycle: 0 (Neutral) -> 1 (Craving) -> -1 (Veto) -> 0 (Neutral)
                if curr_state == 0:
                    st.session_state.cuisine_states[cuis] = 1
                elif curr_state == 1:
                    st.session_state.cuisine_states[cuis] = -1
                else:
                    st.session_state.cuisine_states[cuis] = 0
                st.rerun()
