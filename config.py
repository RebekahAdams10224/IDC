"""Application constants, style definitions, and categories."""

import os
import streamlit as st

# 1. API Key
API_KEY = st.secrets.get("GOOGLE_MAPS_API_KEY") or os.environ.get(
    "GOOGLE_MAPS_API_KEY"
)

# 2. Supported Cuisines (24 Total -> Clean 8x3 Grid)
ALL_CUISINES = [
    "African",
    "American",
    "Asian",
    "Barbecue",
    "Breakfast",
    "Cafe",
    "Caribbean",
    "Chinese",
    "German/European",
    "Health-Conscious",
    "Indian",
    "Italian",
    "Japanese",
    "Korean",
    "Latin American",
    "Mediterranean",
    "Mexican",
    "Middle Eastern",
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
    "Empanadas & Arepas",
    "Falafel & Hummus Bowls",
    "Gyros & Shawarma",
    "K-BBQ & Bulgogi",
    "Jerk & Caribbean Stews",
    "Jollof & African Plates",
    "Sausages, Brats & Schnitzel",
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
    /* Generous top padding so header controls are never clipped on mobile */
    .block-container {
        padding-top: 3.4rem !important;
        padding-bottom: 2rem !important;
        max-width: 480px;
        margin: auto;
    }

    h1, h2, h3 {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        font-weight: 700;
        letter-spacing: -0.5px;
    }

    /* Uniform Action Buttons */
    .stButton>button {
        border-radius: 14px !important;
        height: 3.2rem !important;
        min-height: 3.2rem !important;
        font-size: 1.02rem !important;
        font-weight: 600 !important;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06) !important;
        transition: all 0.12s ease !important;
        width: 100% !important;
        margin-top: 6px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }
    .stButton>button:active {
        transform: scale(0.97) !important;
    }

    /* ------------------------------------------------------------- */
    /* UNIFIED NAVIGATION PILL (BACK, HOME, FEEDBACK IN ONE GROUP)   */
    /* ------------------------------------------------------------- */
    div[data-testid="stSegmentedControl"]:has(span[data-testid="stIconMaterial"]) {
        margin-bottom: 12px !important;
        border-radius: 12px !important;
        padding: 3px !important;
        background: rgba(255, 255, 255, 0.05) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        width: fit-content !important;
    }

    div[data-testid="stSegmentedControl"]:has(span[data-testid="stIconMaterial"]) button {
        height: 34px !important;
        width: 38px !important;
        min-height: 34px !important;
        min-width: 38px !important;
        padding: 0 !important;
        margin: 0 !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        border-radius: 8px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
    }

    div[data-testid="stSegmentedControl"]:has(span[data-testid="stIconMaterial"]) button:hover {
        background: rgba(255, 255, 255, 0.12) !important;
    }

    div[data-testid="stSegmentedControl"]:has(span[data-testid="stIconMaterial"]) span[data-testid="stIconMaterial"] {
        font-size: 20px !important;
        color: #9ca3af !important;
        line-height: 1 !important;
    }

    /* ------------------------------------------------------------- */
    /* RESPONSIVE SERVICE FORMAT PILLS (AUTO 50/50 FIT ON MOBILE)    */
    /* ------------------------------------------------------------- */
    div[data-testid="stPills"] {
        width: 100% !important;
        margin-bottom: 10px !important;
    }

    div[data-testid="stPills"] > div {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        width: 100% !important;
        gap: 8px !important;
    }

    div[data-testid="stPills"] button {
        flex: 1 1 0% !important;
        min-width: 0 !important;
        width: 100% !important;
        padding: 6px 4px !important;
        font-size: 0.84rem !important;
        font-weight: 500 !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        border-radius: 20px !important;
    }

    /* Checkbox fallback row styling (if checkboxes are ever used inside horizontal blocks) */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stCheckbox"]) {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        gap: 8px !important;
        width: 100% !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stCheckbox"]) > div[data-testid="column"] {
        flex: 1 1 50% !important;
        min-width: 0 !important;
        max-width: 50% !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stCheckbox"]) label p {
        font-size: 0.82rem !important;
        white-space: nowrap !important;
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
        padding: 18px;
        border: 1px solid #edeef0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.04);
        margin-bottom: 12px;
    }
    .badge {
        display: inline-block;
        padding: 4px 10px;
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
    .badge-advantage {
        background-color: #ecfdf5;
        color: #047857;
        border: 1px solid #a7f3d0;
        font-weight: 600;
    }
</style>
"""
