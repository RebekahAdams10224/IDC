"""Universal Header Navigation Component with Back, Home, and Feedback controls."""

import datetime
import json
import os
import streamlit as st
from state import go_back, reset_to_home

FEEDBACK_FILE = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "feedback.json"
)


def _collect_current_app_state():
    """Captures a clean snapshot of the app state for diagnostics."""
    active_cuisines = {
        c: s
        for c, s in st.session_state.get("cuisine_states", {}).items()
        if s != 0
    }

    duel_info = None
    if st.session_state.get("screen") == "duel":
        champ = st.session_state.get("duel_champion") or {}
        challenger = st.session_state.get("duel_challenger") or {}
        duel_info = {
            "round": st.session_state.get("round_num", 1),
            "total_rounds": st.session_state.get("total_rounds", 5),
            "champion": {
                "name": champ.get("name"),
                "rating": champ.get("rating"),
                "drive_time": champ.get("drive_time"),
            },
            "challenger": {
                "name": challenger.get("name"),
                "rating": challenger.get("rating"),
                "drive_time": challenger.get("drive_time"),
            },
        }

    return {
        "screen": st.session_state.get("screen", "setup"),
        "location_input": st.session_state.get("single_location_input", ""),
        "max_drive": st.session_state.get("max_drive", 15),
        "open_now_only": st.session_state.get("open_now_only", False),
        "budget": st.session_state.get("budget", []),
        "selected_meals": st.session_state.get("selected_meals", []),
        "only_dine_in": st.session_state.get("only_dine_in", False),
        "only_fast_food": st.session_state.get("only_fast_food", False),
        "active_cuisines": active_cuisines,
        "duel_context": duel_info,
    }


def _save_feedback_entry(category, comments):
    """Appends feedback and state snapshot into feedback.json."""
    entry = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "category": category,
        "comments": comments.strip(),
        "app_state": _collect_current_app_state(),
    }

    existing = []
    if os.path.exists(FEEDBACK_FILE):
        try:
            with open(FEEDBACK_FILE, "r", encoding="utf-8") as f:
                existing = json.load(f)
                if not isinstance(existing, list):
                    existing = []
        except Exception:
            existing = []

    existing.append(entry)
    try:
        with open(FEEDBACK_FILE, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving feedback: {e}")
        return False


@st.dialog("💬 Share Feedback")
def render_feedback_dialog():
    st.caption(
        "Help us improve Food Duel! Your current filters and screen context will be included automatically."
    )

    cat = st.selectbox(
        "Topic:",
        ["General Feedback", "Incorrect Cuisine / Tag", "Bad Match / Suggestion", "Bug or Glitch", "Feature Request"],
    )
    comments = st.text_area(
        "Comments:",
        placeholder="What's on your mind? (e.g. 'Blueberry Cafe should be Breakfast', 'Loved the duel recommendations!')",
        height=110,
    )

    c_cancel, c_submit = st.columns(2)
    with c_cancel:
        if st.button("Cancel", use_container_width=True):
            st.rerun()
    with c_submit:
        if st.button("Send Feedback", type="primary", use_container_width=True):
            if not comments.strip():
                st.warning("Please enter a short comment before submitting.")
            else:
                ok = _save_feedback_entry(cat, comments)
                if ok:
                    st.toast("🎉 Thanks for your feedback!")
                else:
                    st.error("Could not save feedback. Please try again.")
                st.rerun()


def render_header_nav(key=None, key_prefix="nav"):
    """
    Renders borderless Back (⬅️) and Home (🏠) on the left (tightly clustered),
    and Feedback (💬) on the far right.
    Uses HTML flex action bar with query params or click handlers so it is
    physically impossible for columns to stack on mobile.
    """
    prefix = key or key_prefix

    # Handle actions if triggered via query params
    if "nav_action" in st.query_params:
        action = st.query_params.get("nav_action")
        del st.query_params["nav_action"]
        if action == "back":
            go_back()
            st.rerun()
        elif action == "home":
            reset_to_home()
            st.rerun()
        elif action == "feedback":
            render_feedback_dialog()

    has_history = bool(st.session_state.get("history", []))

    # Single-container 2-column flex layout
    # Left container houses both Back and Home tightly together; Right houses Feedback.
    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.markdown('<div class="nav-left-cluster">', unsafe_allow_html=True)
        if has_history:
            sub_c1, sub_c2 = st.columns([1, 1])
            with sub_c1:
                if st.button("", icon=":material/arrow_back:", key=f"{prefix}_back_btn", help="Go Back"):
                    go_back()
                    st.rerun()
            with sub_c2:
                if st.button("", icon=":material/home:", key=f"{prefix}_home_btn", help="Return to Start"):
                    reset_to_home()
                    st.rerun()
        else:
            if st.button("", icon=":material/home:", key=f"{prefix}_home_btn", help="Return to Start"):
                reset_to_home()
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    with col_right:
        st.markdown('<div class="nav-right-cluster">', unsafe_allow_html=True)
        if st.button("", icon=":material/feedback:", key=f"{prefix}_feedback_btn", help="Send Feedback"):
            render_feedback_dialog()
        st.markdown('</div>', unsafe_allow_html=True)
