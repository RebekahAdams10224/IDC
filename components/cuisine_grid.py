"""
Interactive 1-Tap Tri-State Cuisine Grid Component.
0 = Neutral, 1 = Green (Craving), -1 = Red (Veto)
"""

import streamlit as st
from config import ALL_CUISINES


def toggle_cuisine(c):
    """Clean deterministic tri-state cycle: 0 -> 1 -> -1 -> 0."""
    current = st.session_state.cuisine_states.get(c, 0)
    if current == 0:
        st.session_state.cuisine_states[c] = 1
    elif current == 1:
        st.session_state.cuisine_states[c] = -1
    else:
        st.session_state.cuisine_states[c] = 0


def render_cuisine_grid():
    """Renders the 3-column tri-state interactive grid."""
    if "cuisine_states" not in st.session_state:
        st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

    # Custom CSS for Green (1) and Red (-1) Button States
    css_rules = []
    for c in ALL_CUISINES:
        val = st.session_state.cuisine_states.get(c, 0)
        # Create safe DOM key for CSS
        safe_key = f"cuis_btn_{c.lower().replace(' ', '_')}"
        if val == 1:
            # VIBRANT GREEN (CRAVING)
            css_rules.append(f"""
                button[key="{safe_key}"] {{
                    background-color: #22c55e !important;
                    background: #22c55e !important;
                    border: 2px solid #16a34a !important;
                    color: #ffffff !important;
                    box-shadow: 0 4px 12px rgba(34, 197, 94, 0.35) !important;
                }}
                button[key="{safe_key}"] p {{
                    color: #ffffff !important;
                    font-weight: 700 !important;
                }}
            """)
        elif val == -1:
            # VIBRANT RED (VETO)
            css_rules.append(f"""
                button[key="{safe_key}"] {{
                    background-color: #ef4444 !important;
                    background: #ef4444 !important;
                    border: 2px solid #dc2626 !important;
                    color: #ffffff !important;
                    box-shadow: 0 4px 12px rgba(239, 68, 68, 0.35) !important;
                }}
                button[key="{safe_key}"] p {{
                    color: #ffffff !important;
                    font-weight: 700 !important;
                }}
            """)

    if css_rules:
        st.markdown(f"<style>{''.join(css_rules)}</style>", unsafe_allow_html=True)

    # Render 3-column grid
    cols = st.columns(3)
    for i, cuisine in enumerate(ALL_CUISINES):
        col = cols[i % 3]
        safe_key = f"cuis_btn_{cuisine.lower().replace(' ', '_')}"
        val = st.session_state.cuisine_states.get(cuisine, 0)

        # Label indicators for visual clarity
        prefix = ""
        if val == 1:
            prefix = "💚 "
        elif val == -1:
            prefix = "🚫 "

        with col:
            st.button(
                f"{prefix}{cuisine}",
                key=safe_key,
                on_click=toggle_cuisine,
                args=(cuisine,),
                use_container_width=True
            )
