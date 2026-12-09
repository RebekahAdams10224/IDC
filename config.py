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
    .block-container {
        padding-top: 2.8rem !important;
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
    .stButton>button:not([key*="_btn_back"]):not([key*="_btn_home"]):not([key*="_btn_feedback"]):not([key*="nav_"]) {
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

    /* Borderless Navigation Header Buttons (Home, Back, Feedback) */
    button[key*="_btn_back"],
    button[key*="_btn_home"],
    button[key*="_btn_feedback"],
    button[key*="nav_home_"],
    button[key*="nav_feedback_"],
    button[key*="nav_"] {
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
        justify-content: center !important;
    }
    button[key*="_btn_back"]:hover,
    button[key*="_btn_home"]:hover,
    button[key*="_btn_feedback"]:hover,
    button[key*="nav_"]:hover {
        background: transparent !important;
        border: none !important;
        transform: scale(1.1) !important;
    }
    button[key*="_btn_back"] span[data-testid="stIconMaterial"],
    button[key*="_btn_home"] span[data-testid="stIconMaterial"],
    button[key*="_btn_feedback"] span[data-testid="stIconMaterial"],
    button[key*="nav_"] span[data-testid="stIconMaterial"] {
        font-size: 26px !important;
        color: #9ca3af !important;
        line-height: 1 !important;
    }
    button[key*="_btn_back"]:hover span[data-testid="stIconMaterial"],
    button[key*="_btn_home"]:hover span[data-testid="stIconMaterial"],
    button[key*="_btn_feedback"]:hover span[data-testid="stIconMaterial"],
    button[key*="nav_"]:hover span[data-testid="stIconMaterial"] {
        color: #2563eb !important;
    }

    /* ------------------------------------------------------------- */
    /* FORCE NO STACKING ON MOBILE FOR NAV & CHECKBOXES             */
    /* Overrides Streamlit's @media (max-width: 640px) breakpoints  */
    /* ------------------------------------------------------------- */
    @media (max-width: 768px) {
        /* Force Header Navigation Row to stay side-by-side */
        div[data-testid="stHorizontalBlock"]:has(button[key*="nav_"]),
        div[data-testid="stHorizontalBlock"]:has(button[key*="_btn_home"]),
        div[data-testid="stHorizontalBlock"]:has(button[key*="_btn_feedback"]) {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: center !important;
            justify-content: space-between !important;
            width: 100% !important;
        }
        div[data-testid="stHorizontalBlock"]:has(button[key*="nav_"]) > div[data-testid="column"],
        div[data-testid="stHorizontalBlock"]:has(button[key*="_btn_home"]) > div[data-testid="column"],
        div[data-testid="stHorizontalBlock"]:has(button[key*="_btn_feedback"]) > div[data-testid="column"] {
            width: auto !important;
            min-width: 0 !important;
            flex: 0 0 auto !important;
        }

        /* Force Service Checkboxes to stay side-by-side */
        div[data-testid="stHorizontalBlock"]:has(div[data-testid="stCheckbox"]) {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: center !important;
            gap: 12px !important;
            width: 100% !important;
        }
        div[data-testid="stHorizontalBlock"]:has(div[data-testid="stCheckbox"]) > div[data-testid="column"] {
            width: 50% !important;
            min-width: 0 !important;
            flex: 1 1 50% !important;
        }
        div[data-testid="stHorizontalBlock"]:has(div[data-testid="stCheckbox"]) label p {
            font-size: 0.86rem !important;
            white-space: nowrap !important;
        }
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
