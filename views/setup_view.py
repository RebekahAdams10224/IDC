"""Screen 1: Location & Initial Launch Parameters."""

import streamlit as st


def render_setup_screen():
  st.markdown(
      "<div style='text-align: center; margin-bottom: 20px;'><h1>🍽️ Food"
      " Duel</h1><p style='color: #6b7280; margin-top: -8px;'>Cure food"
      " indecision in under 60 seconds.</p></div>",
      unsafe_allow_html=True,
  )

  def on_location_mode_change():
    chosen = st.session_state.loc_selector_radio
    st.session_state.location_mode = chosen
    if chosen == "📍 Current Device Location":
      st.session_state["single_location_input"] = (
          st.session_state.device_gps_address
      )
    else:
      st.session_state["single_location_input"] = st.session_state.typed_address

  def on_address_text_change():
    val = st.session_state["single_location_input"]
    if st.session_state.location_mode == "✏️ Type Address":
      st.session_state.typed_address = val

  st.radio(
      "Location Mode",
      ["📍 Current Device Location", "✏️ Type Address"],
      index=0
      if st.session_state.location_mode == "📍 Current Device Location"
      else 1,
      key="loc_selector_radio",
      on_change=on_location_mode_change,
      horizontal=True,
      label_visibility="collapsed",
  )

  st.text_input(
      "Address",
      key="single_location_input",
      on_change=on_address_text_change,
      label_visibility="collapsed",
  )

  st.write("")
  st.session_state.max_drive = st.select_slider(
      "🚗 Maximum Drive Tolerance",
      options=[5, 10, 15, 20, 25, 30],
      value=st.session_state.max_drive,
      format_func=lambda x: f"{x} mins",
  )

  st.session_state.open_now_only = st.toggle(
      "🕒 Open Right Now Only", value=st.session_state.open_now_only
  )

  st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)

  if st.button("⚔️ Start Food Duel!", type="primary", use_container_width=True):
    st.session_state.screen = "cuisine_grid"
    st.rerun()

  if st.button("👀 Browse All Local Restaurants", use_container_width=True):
    st.session_state.screen = "list"
    st.rerun()
