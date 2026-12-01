"""Application constants, style definitions, and categories."""

import os
import streamlit as st

# 1. API Key
API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get(
    "GOOGLE_MAPS_API_KEY"
)

# 2. Supported Cuisines & Dish Types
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

# 3. Brand Regex Classifiers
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

# 4. Global CSS Styling
GLOBAL_CSS = """
<style>
    /* Generous top padding so content sits below Streamlit's header */
    .block-container {
        padding-top: 3.5rem !important;
        padding-bottom: 2rem !important;
        max-width: 480px;
        margin: auto;
    }

    h1, h2, h3 {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        font-weight: 700;
        letter-spacing: -0.5px;
    }

    /* Standard Action Buttons (Excluding the home button!) */
    .stButton>button:not([key*="nav_home_"]),
    div[data-testid="stFormSubmitButton"]>button {
        border-radius: 14px !important;
        height: 3.2rem !important;
        min-height: 3.2rem !important;
        font-size: 1.02rem !important;
        font-weight: 600 !important;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06) !important;
        transition: all 0.12s ease !important;
        width: 100% !important;
        margin-top: 6px !important;
    }
    .stButton>button:not([key*="nav_home_"]):active,
    div[data-testid="stFormSubmitButton"]>button:active {
        transform: scale(0.97) !important;
    }

    /* EXACT BORDERLESS HOME SILHOUETTE (img_7) */
    button[key*="nav_home_"] {
        height: 32px !important;
        width: 32px !important;
        min-height: 32px !important;
        min-width: 32px !important;
        padding: 0 !important;
        margin: 0 !important;
        margin-bottom: 8px !important;
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
        cursor: pointer !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
    }
    button[key*="nav_home_"]:hover {
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        transform: scale(1.1) !important;
    }
    button[key*="nav_home_"] span[data-testid="stIconMaterial"] {
        font-size: 28px !important;
        color: #9ca3af !important; /* Muted grey matching img_7 */
        line-height: 1 !important;
    }
    button[key*="nav_home_"]:hover span[data-testid="stIconMaterial"] {
        color: #d1d5db !important; /* Brightens on hover */
    }

    /* 1. LEFT BUTTON: CRIMSON RED RE-ROLL DICE */
    .btn-reroll-wrap button {
        background-color: #dc2626 !important;
        background: #dc2626 !important;
        border: none !important;
        border-color: #dc2626 !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(220, 38, 38, 0.25) !important;
    }
    .btn-reroll-wrap button:hover {
        background-color: #b91c1c !important;
        background: #b91c1c !important;
        border: none !important;
        color: #ffffff !important;
    }
    .btn-reroll-wrap button p {
        color: #ffffff !important;
        font-weight: 600 !important;
    }

    /* 2. RIGHT BUTTON: ROYAL BLUE DUEL INSTEAD */
    .btn-duel-wrap button {
        background-color: #2563eb !important;
        background: #2563eb !important;
        border: none !important;
        border-color: #2563eb !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25) !important;
    }
    .btn-duel-wrap button:hover {
        background-color: #1d4ed8 !important;
        background: #1d4ed8 !important;
        border: none !important;
        color: #ffffff !important;
    }
    .btn-duel-wrap button p {
        color: #ffffff !important;
        font-weight: 600 !important;
    }

    /* Clean inputs without extra divider lines */
    div[data-testid="stRadio"], 
    div[data-testid="stSlider"],
    hr {
        border: none !important;
        box-shadow: none !important;
    }

    /* Result Food Cards */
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
