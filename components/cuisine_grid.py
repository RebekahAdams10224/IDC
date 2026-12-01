"""Interactive 1-tap Tri-State Cuisine Matrix.

0 = Neutral, 1 = Green Craving (✓), -1 = Red Veto (✕)
"""

import json
from config import ALL_CUISINES
import streamlit as st
import streamlit.components.v1 as components


def render_cuisine_grid():
  # 1. Sync incoming grid_data from JavaScript URL state into session_state
  if "grid_data" in st.query_params:
    try:
      raw_param = st.query_params.get("grid_data", "{}")
      parsed = json.loads(raw_param)
      for k, v in parsed.items():
        if k in ALL_CUISINES:
          st.session_state.cuisine_states[k] = int(v)
    except Exception:
      pass

  # Ensure session state dict exists
  if "cuisine_states" not in st.session_state:
    st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

  # 2. Serialize initial data for the JavaScript component
  cuisines_init = [
      {"name": c, "state": st.session_state.cuisine_states.get(c, 0)}
      for c in ALL_CUISINES
  ]
  cuisines_json_str = json.dumps(cuisines_init)

  # 3. Complete Component with exact Dark Mode, Blue/Green/Red CSS
  grid_component_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"/>
    <style>
        * {{
            box-sizing: border-box;
            user-select: none;
            -webkit-user-select: none;
            margin: 0;
            padding: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        }}
        body {{
            background: transparent;
            padding: 4px;
        }}
        #cuisine-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 8px;
            width: 100%;
        }}
        .tile {{
            border-radius: 12px;
            height: 48px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.92rem;
            font-weight: 500;
            cursor: pointer;
            text-align: center;
            padding: 0 6px;
            transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1);
            box-shadow: 0 2px 5px rgba(0,0,0,0.25);
        }}
        .tile:active {{
            transform: scale(0.96);
        }}

        /* 0 = Neutral State (Muted Dark Slate) */
        .state-0 {{
            background-color: #1e293b;
            border: 1px solid #334155;
            color: #f1f5f9;
        }}
        .tile.state-0:hover {{
            background-color: #273549;
            border-color: #475569;
            color: #ffffff;
        }}

        /* 1 = Green Craving (✓) */
        .state-1 {{
            background: linear-gradient(135deg, #16a34a, #15803d);
            border: 1.5px solid #4ade80;
            color: #ffffff;
            font-weight: 700;
            box-shadow: 0 4px 14px rgba(22, 163, 74, 0.45);
        }}

        /* -1 = Red Veto (✕) */
        .state-neg1 {{
            background: linear-gradient(135deg, #dc2626, #b91c1c);
            border: 1.5px solid #f87171;
            color: #ffffff;
            font-weight: 700;
            box-shadow: 0 4px 14px rgba(220, 38, 38, 0.45);
        }}
    </style>
</head>
<body>
    <div id="cuisine-grid"></div>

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

  components.html(grid_component_html, height=360)
