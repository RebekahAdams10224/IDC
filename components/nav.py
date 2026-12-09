"""Universal Header Navigation Component with Back, Home, and Feedback controls."""

import datetime
import json
import os
import streamlit as st
import streamlit.components.v1 as components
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
    Renders borderless Back (⬅️) and Home (🏠) grouped tightly on the left,
    and Feedback (💬) on the far right as a single flex navbar.
    Guaranteed zero mobile stacking.
    """
    # 1. Action listener from query parameter dispatches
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

    back_button_html = ""
    if has_history:
        back_button_html = """
            <button class="nav-icon-btn" onclick="triggerNav('back')" title="Go Back">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                    <line x1="19" y1="12" x2="5" y2="12"></line>
                    <polyline points="12 19 5 12 12 5"></polyline>
                </svg>
            </button>
        """

    navbar_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8"/>
        <style>
            * {{
                box-sizing: border-box;
                margin: 0;
                padding: 0;
                user-select: none;
                -webkit-user-select: none;
            }}
            body {{
                background: transparent;
                overflow: hidden;
            }}
            .navbar-container {{
                display: flex;
                flex-direction: row;
                justify-content: space-between;
                align-items: center;
                width: 100%;
                height: 40px;
                padding: 0 2px;
            }}
            .left-group {{
                display: flex;
                flex-direction: row;
                align-items: center;
                gap: 6px;
            }}
            .right-group {{
                display: flex;
                flex-direction: row;
                align-items: center;
            }}
            .nav-icon-btn {{
                background: transparent;
                border: none;
                cursor: pointer;
                width: 36px;
                height: 36px;
                border-radius: 10px;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                color: #9ca3af;
                transition: all 0.15s ease;
                outline: none;
            }}
            .nav-icon-btn:hover {{
                color: #2563eb;
                background: rgba(37, 99, 235, 0.08);
                transform: scale(1.08);
            }}
            .nav-icon-btn:active {{
                transform: scale(0.95);
            }}
        </style>
    </head>
    <body>
        <div class="navbar-container">
            <div class="left-group">
                {back_button_html}
                <button class="nav-icon-btn" onclick="triggerNav('home')" title="Return to Start">
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path>
                        <polyline points="9 22 9 12 15 12 15 22"></polyline>
                    </svg>
                </button>
            </div>
            <div class="right-group">
                <button class="nav-icon-btn" onclick="triggerNav('feedback')" title="Send Feedback">
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
                    </svg>
                </button>
            </div>
        </div>

        <script>
            function triggerNav(action) {{
                const url = new URL(window.parent.location.href);
                url.searchParams.set("nav_action", action);
                window.parent.location.assign(url.toString());
            }}
        </script>
    </body>
    </html>
    """

    components.html(navbar_html, height=42)
