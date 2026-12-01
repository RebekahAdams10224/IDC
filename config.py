"""
Application constants, style definitions, and categories.
"""

import os
import streamlit as st

# 1. API Key
API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get("GOOGLE_MAPS_API_KEY")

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
    r"\b(better blend|currito|clean eatz|corelife|bibibop|tropical smoothie|smoothie king|pulp juice|playa bowls)\b": "Health Bowls",
    r"\b(taste of jerusalem|anatolian grill|al-madina|cedar land|cedarland|taziki'?s|pita pit|naf naf|halal guys|gyro palace)\b": "Mediterranean",
    r"\b(taco bell|chipotle|qdoba|del taco|moe's|agave & rye|victor'?s taco|el toro|chiapas|sueño|taqueria)\b": "Mexican",
    r"\b(mcdonald'?s|burger king|wendy'?s|culver'?s|five guys|sonic|white castle|smashburger)\b": "American",
    r"\b(chick-fil-a|kfc|popeyes|raising cane'?s|church'?s|wingstop|roosters)\b": "American",
    r"\b(arby'?s|subway|jersey mike'?s|jimmy john'?s|firehouse subs|penn station|mcalister'?s)\b": "Sandwiches",
    r"\b(domino'?s|pizza hut|papa john'?s|little caesars|marion'?s|cassano'?s|marco'?s|donatos|old scratch)\b": "Pizza",
    r"\b(first watch|legacy pancake|original pancake|waffle house)\b": "Breakfast",
    r"\b(city barbecue|city bbq)\b": "Barbecue",
}

# 4. Global CSS Styling
GLOBAL_CSS = """
<style>
    /* Generous top padding so content sits comfortably below Streamlit's header */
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

    /* DEEP BALANCED RED RE-ROLL BUTTON (Pairs perfectly with #2563eb blue) */
    div[data-testid="stHorizontalBlock"] > div:first-child button[data-testid="stBaseButton-primary"],
    div[data-testid="stHorizontalBlock"] > div:first-child button {
        background-color: #dc2626 !important; /* Deep balanced red */
        background: #dc2626 !important;
        border-color: #dc2626 !important;
        border: none !important;
        color: #ffffff !important;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06) !important;
        transition: all 0.12s ease !important;
    }

    div[data-testid="stHorizontalBlock"] > div:first-child button[data-testid="stBaseButton-primary"]:hover,
    div[data-testid="stHorizontalBlock"] > div:first-child button:hover {
        background-color: #b91c1c !important; /* Darker red on hover */
        background: #b91c1c !important;
        border-color: #b91c1c !important;
        color: #ffffff !important;
        box-shadow: 0 4px 14px rgba(185, 28, 28, 0.3) !important;
    }

    /* Inherits identical font size & weight from Streamlit's native button layout */
    div[data-testid="stHorizontalBlock"] > div:first-child button p {
        color: #ffffff !important;
        font-size: inherit !important;
        font-weight: inherit !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    /* SVG Home Silhouette Hover */
    svg:hover {
        fill: #4b5563 !important;
        transform: scale(1.08);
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
