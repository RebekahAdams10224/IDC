"""Interactive 1-tap Tri-State Cuisine Matrix.

0 = Neutral, 1 = Green Craving (✓), -1 = Red Veto (✕)
Preserves 100% of the original visual aesthetic with seamless live Streamlit reactivity.
"""

import json
from config import ALL_CUISINES
import streamlit as st
import streamlit.components.v1 as components


def render_cuisine_grid():
    if "cuisine_states" not in st.session_state:
        st.session_state.cuisine_states = {c: 0 for c in ALL_CUISINES}

    cuisines_init = [
        {"name": c, "state": st.session_state.cuisine_states.get(c, 0)}
        for c in ALL_CUISINES
    ]
    cuisines_json_str = json.dumps(cuisines_init)

    # 1. Hidden Streamlit input for instantaneous two-way bridge
    st.markdown(
        """
        <div style="display: none;">
        """,
        unsafe_allow_html=True,
    )
    bridge_val = st.text_input(
        "__cuisine_bridge__",
        value="",
        key="cuisine_sync_bridge",
        label_visibility="collapsed",
    )
    st.markdown("</div>", unsafe_allow_html=True)

    if bridge_val:
        try:
            parsed = json.loads(bridge_val)
            changed = False
            for k, v in parsed.items():
                if k in ALL_CUISINES and st.session_state.cuisine_states.get(k) != int(v):
                    st.session_state.cuisine_states[k] = int(v)
                    changed = True
            if changed:
                st.rerun()
        except Exception:
            pass

    # 2. Original pixel-perfect dark UI with reactive event dispatch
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
            font-size: 0.88rem;
            font-weight: 500;
            cursor: pointer;
            text-align: center;
            padding: 0 4px;
            transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1);
            box-shadow: 0 2px 5px rgba(0,0,0,0.25);
        }}
        .tile:active {{
            transform: scale(0.96);
        }}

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

        .state-1 {{
            background: linear-gradient(135deg, #16a34a, #15803d);
            border: 1.5px solid #4ade80;
            color: #ffffff;
            font-weight: 700;
            box-shadow: 0 4px 14px rgba(22, 163, 74, 0.45);
        }}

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

        function syncWithStreamlit() {{
            const stateMap = {{}};
            items.forEach(i => stateMap[i.name] = i.state);
            const jsonStr = JSON.stringify(stateMap);

            try {{
                // Update parent Streamlit state immediately
                const inputs = window.parent.document.querySelectorAll('input[aria-label="__cuisine_bridge__"]');
                if (inputs && inputs.length > 0) {{
                    const targetInput = inputs[inputs.length - 1];
                    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                    nativeSetter.call(targetInput, jsonStr);
                    targetInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    targetInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
            }} catch(e) {{
                // Fallback URL query param sync
                try {{
                    const encoded = encodeURIComponent(jsonStr);
                    window.parent.history.replaceState(null, '', '?grid_data=' + encoded);
                }} catch(err) {{}}
            }}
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
                    syncWithStreamlit();
                }};
                container.appendChild(el);
            }});
        }}
        render();
    </script>
</body>
</html>
"""

    components.html(grid_component_html, height=480)
