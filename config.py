"""
Application constants, style definitions, and categories.
"""

import os
import streamlit as st

API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get(
    "GOOGLE_MAPS_API_KEY"
)

ALL_CUISINES = [
    "American",
    "Asian",
    "Barbecue",
    "Breakfast",
    "Brewery",
    "Cafe",
    "Chinese",
    "Health Bowls",
    "Indian",
    "Italian",
    "Japanese",
    "Mediterranean",
    "Mexican",
    "Pizza",
    "Sandwiches",
    "Seafood",
    "Steak",
    "Thai",
]

ALL_MEAL_TYPES = [
    "Burgers",
    "Wings & Chicken",
    "Pizza & Calzones",
    "Pasta & Italian",
    "Sushi & Poke",
    "Noodles & Ramen",
    "Tacos & Burritos",
    "Gyros & Shawarma",
    "Subs & Sandwiches",
    "Bowls & Salads",
    "BBQ & Smoked",
    "Steakhouse",
    "Seafood",
    "Breakfast",
]

PRICE_HIERARCHY = ["$", "$$", "$$$", "$$$$"]

BRAND_CUISINE_MAP = {
    r"\b(better blend|currito|clean eatz|corelife|bibibop|tropical smoothie|smoothie king|pulp juice|playa bowls)\b": (
        "Health Bowls"
    ),
    r"\b(taste of jerusalem|anatolian grill|al-madina|cedar land|cedarland|taziki'?s|pita pit|naf naf|halal guys|gyro palace)\b": (
        "Mediterranean"
    ),
    r"\b(taco bell|chipotle|qdoba|del taco|moe's|agave & rye|victor'?s taco|el toro|chiapas|sueño|taqueria)\b": (
        "Mexican"
    ),
    r"\b(mcdonald'?s|burger king|wendy'?s|culver'?s|five guys|sonic|white castle|smashburger)\b": (
        "American"
    ),
    r"\b(chick-fil-a|kfc|popeyes|raising cane'?s|church'?s|wingstop|roosters)\b": (
        "American"
    ),
    r"\b(arby'?s|subway|jersey mike'?s|jimmy john'?s|firehouse subs|penn station|mcalister'?s)\b": (
        "Sandwiches"
    ),
    r"\b(domino'?s|pizza hut|papa john'?s|little caesars|marion'?s|cassano'?s|marco'?s|donatos|old scratch)\b": (
        "Pizza"
    ),
    r"\b(first watch|legacy pancake|original pancake|waffle house)\b": (
        "Breakfast"
    ),
    r"\b(city barbecue|city bbq)\b": "Barbecue",
}

GLOBAL_CSS = """
<style>
    .block-container {
        padding-top: 0.8rem;
        padding-bottom: 2rem;
        max-width: 480px;
        margin: auto;
    }
    h1, h2, h3 {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        font-weight: 700;
        letter-spacing: -0.5px;
    }
    
    /* Standard Big Action Buttons (Start, Duel, Navigate) */
    .stButton>button {
        border-radius: 14px;
        height: 3.2rem;
        font-size: 1.05rem;
        font-weight: 600;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06);
        transition: all 0.12s ease;
    }
    .stButton>button:active {
        transform: scale(0.97);
    }

    /* SPECIFIC UNBREAKABLE TOP HOME BUTTON */
    div[data-testid="stVerticalBlock"] > div:has(button[key="list_top_home_btn"]) button,
    button[key="list_top_home_btn"],
    button[key="header_home_btn"] {
        height: auto !important;
        min-height: 36px !important;
        width: auto !important;
        padding: 4px 12px !important;
        margin-bottom: 8px !important;
        background-color: transparent !important;
        background: transparent !important;
        border: 1px solid #374151 !important;
        border-radius: 10px !important;
        font-size: 0.95rem !important;
        font-weight: 600 !important;
        color: #9ca3af !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        cursor: pointer !important;
        box-shadow: none !important;
    }
    button[key="list_top_home_btn"]:hover,
    button[key="header_home_btn"]:hover {
        color: #ffffff !important;
        border-color: #6b7280 !important;
        background: rgba(255, 255, 255, 0.05) !important;
    }

    div[data-testid="stRadio"], 
    div[data-testid="stSlider"],
    hr {
        border: none !important;
        box-shadow: none !important;
    }
    .food-card {
        background: #ffffff;
        border-radius: 18px;
        padding: 16px;
        border: 1px solid #edeef0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.04);
        margin-bottom: 12px;
    }
    .badge {
        display: inline-block;
        padding: 3px 9px;
        border-radius: 8px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 4px;
        background-color: #f0f2f5;
        color: #4b5563;
    }
    .badge-primary {
        background-color: #eff6ff;
        color: #2563eb;
    }
</style>
"""
