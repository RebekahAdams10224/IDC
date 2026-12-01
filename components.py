"""UI Components: Header navigation and 1-tap interactive cuisine grid."""

import json
import streamlit as st
import streamlit.components.v1 as components
from config import ALL_CUISINES


def render_header_nav():
  """Renders the clean minimalist home button in the top left."""
  col1, _ = st.columns([1, 6])
  with col1:
    if st.button("⌂ Home", key="header_home_btn", help="Return to Home"):
      st.session_state.screen = "setup"
      st.session_state.duel_champion = None
      st.session_state.duel_challenger = None
      st.session_state.duel_queue = []
      st.session_state.rejected_ids.clear()
      st.rerun()


def render_cuisine_grid():
  """Renders the 1-tap responsive cuisine tile matrix."""
  cuisines_init = [
      {"name": c, "state": st.session_state.cuisine_states[c]}
      for c in ALL_CUISINES
  ]
  cuisines_json_str = json.dumps(cuisines_init)

  grid_component_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            user-select: none;
            touch-action: manipulation;
            -webkit-tap-highlight-color: transparent;
        }}
        body {{
            background: transparent;
            padding: 0px 2px;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 8px;
            width: 100%;
        }}
        .tile {{
            display: flex;
            align-items: center;
            justify-content: center;
            text-align: center;
            height: 56px;
            border-radius: 15px;
            font-weight: 700;
            font-size: 13.5px;
            padding: 4px;
            cursor: pointer;
            color: #ffffff;
            border: 2px solid rgba(255, 255, 255, 0.85);
            box-shadow: 0 4px 10px rgba(0,0,0,0.15);
            transition: transform 0.05s ease;
        }}
        .tile:active {{
            transform: scale(0.93);
        }}
        .state-0 {{
            background-color: #0284c7 !important;
        }}
        .state-1 {{
            background-color: #10b981 !important;
            border-color: #ffffff !important;
            box-shadow: 0 0 12px rgba(16, 185, 129, 0.7) !important;
        }}
        .state-neg1 {{
            background-color: #ef4444 !important;
            border-color: #ffffff !important;
            box-shadow: 0 0 12px rgba(239, 68, 68, 0.7) !important;
        }}
    </style>
    </head>
    <body>
        <div class="grid" id="cuisine-grid"></div>

        <script>
            let items = {cuisines_json_str};

            function syncWithParent() {{
                const stateMap = {{}};
                items.forEach(i => stateMap[i.name] = i.state);
                const jsonStr = encodeURIComponent(JSON.stringify(stateMap));
                window.parent.history.replaceState(null, '', '?grid_data=' + jsonStr);
            }}

            function render() {{
                const container = document.getElementById('cuisine-grid');
                container.innerHTML = '';
                items.forEach((item, idx) => {{
                    const el = document.createElement('div');
                    const cssClass = item.state === 1 ? 'state-1' : (item.state === -1 ? 'state-neg1' : 'state-0');
                    el.className = 'tile ' + cssClass;
                    
                    let prefix = '';
                    if (item.state === 1) prefix = '✓ ';
                    if (item.state === -1) prefix = '✕ ';
                    el.innerText = prefix + item.name;

                    el.onpointerdown = (e) => {{
                        e.preventDefault();
                        if (item.state === 0) item.state = 1;
                        else if (item.state === 1) item.state = -1;
                        else item.state = 0;
                        
                        const nextClass = item.state === 1 ? 'state-1' : (item.state === -1 ? 'state-neg1' : 'state-0');
                        el.className = 'tile ' + nextClass;
                        let p = '';
                        if (item.state === 1) p = '✓ ';
                        if (item.state === -1) p = '✕ ';
                        el.innerText = p + item.name;
                        syncWithParent();
                    }};
                    container.appendChild(el);
                }});
            }}
            render();
        </script>
    </body>
    </html>
    """
  components.html(grid_component_html, height=395)
