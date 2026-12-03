"""Application constants, style definitions, and categories."""

import os
import streamlit as st

# 1. API Key
API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get(
    "GOOGLE_MAPS_API_KEY"
)

# 2. Supported Cuisines (18 Total -> Clean 6x3 Grid)
# Breweries are classified under American; Health Bowls renamed to Health-Conscious
ALL_CUISINES = [
    "American",
    "Asian",
    "Barbecue",
    "Breakfast",
    "Cafe",
    "Chinese",
    "Health-Conscious",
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
    "Vietnamese",
]

# Supported Dish/Meal Categories
ALL_MEAL_TYPES = [
    "Burgers & Sliders",
    "Wings & Chicken",
    "Tenders & Fried Chicken",
    "Pizza & Calzones",
    "Pasta & Italian",
    "Sushi & Poke",
    "Noodles & Ramen",
    "Tacos & Burritos",
    "Gyros & Shawarma",
    "Subs & Sandwiches",
    "Bowls & Salads",
    "BBQ & Smoked",
    "Steak & Chops",
    "Seafood & Fish",
    "Breakfast & Brunch",
    "Curry & Rice",
    "Soups & Stews",
    "Appetizers & Tapas",
    "Dessert & Bakery",
    "Coffee & Smoothies",
]

PRICE_HIERARCHY = ["$", "$$", "$$$", "$$$$"]

# 3. Global CSS Styling
GLOBAL_CSS = """
<style>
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

    /* Action Buttons */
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

    /* Borderless Home Silhouette */
    button[key*="nav_home_"] {
        height: 32px !important;
        width: 32px !important;
        min-height: 32px !important;
        min-width: 32px !important;
        padding: 0 !important;
        margin: 0 !important;
        margin-bottom: 8px !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        cursor: pointer !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
    }
    button[key*="nav_home_"]:hover {
        background: transparent !important;
        border: none !important;
        transform: scale(1.1) !important;
    }
    button[key*="nav_home_"] span[data-testid="stIconMaterial"] {
        font-size: 28px !important;
        color: #9ca3af !important;
        line-height: 1 !important;
    }
    button[key*="nav_home_"]:hover span[data-testid="stIconMaterial"] {
        color: #d1d5db !important;
    }

    /* Red Re-roll & Blue Duel Buttons */
    .btn-reroll-wrap button {
        background-color: #dc2626 !important;
        border: none !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(220, 38, 38, 0.25) !important;
    }
    .btn-reroll-wrap button:hover {
        background-color: #b91c1c !important;
    }
    .btn-reroll-wrap button p {
        color: #ffffff !important;
        font-weight: 600 !important;
    }

    .btn-duel-wrap button {
        background-color: #2563eb !important;
        border: none !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25) !important;
    }
    .btn-duel-wrap button:hover {
        background-color: #1d4ed8 !important;
    }
    .btn-duel-wrap button p {
        color: #ffffff !important;
        font-weight: 600 !important;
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
        margin-bottom: 4px;
        background-color: #f0f2f5;
        color: #4b5563;
    }
    .badge-primary {
        background-color: #eff6ff;
        color: #2563eb;
    }
    .badge-meal {
        background-color: #f1f5f9;
        color: #0f172a;
        border: 1px solid #e2e8f0;
    }
</style>
"""
