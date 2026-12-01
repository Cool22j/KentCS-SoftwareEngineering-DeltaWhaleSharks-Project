import streamlit as st
import database as db
import pymongo
from search import search

MANA_RGB = {
    "W": "255, 255, 220",
    "U": "70, 130, 220",
    "B": "130, 90, 160",
    "R": "220, 75, 60",
    "G": "70, 160, 90",
}

# Creates the main title "Card Shark"
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.image("logo.png", use_container_width=True)

# This displays the text underneath Card Shark
st.markdown(
    """<h3 style="text-align: center; font-size: 22px; font-weight: 500; opacity: 0.92;">A deck builder for Magic: The Gathering</h3>""",
    unsafe_allow_html=True,
)

# This displays the search bar.
st.text("Search for MTG Cards")
search(False, None)

# This adds that arrow at the bottom middle of the page, indicating the user there's more below on the landing page
st.markdown("""
<style>
.scroll-down {
    position: fixed;
    bottom: 20px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 999;
    text-decoration: none !important;
    color: inherit !important;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 10px;
}

.scroll-down span {
    display: block;
    width: 16px;
    height: 16px;
    border-right: 3px solid currentColor;
    border-bottom: 3px solid currentColor;
    transform: rotate(45deg);
    animation: drift 1.8s ease-in-out infinite;
}

.scroll-down span:nth-child(2) {
    animation-delay: 0.3s;
}

@keyframes drift {
    0% {
        opacity: 0;
        transform: translateY(-5px) rotate(45deg);
    }
    50% {
        opacity: 1;
    }
    100% {
        opacity: 0;
        transform: translateY(5px) rotate(45deg);
    }
}
</style>

<a class="scroll-down" href="#shortcuts">
    <span></span>
    <span></span>
</a>
""", unsafe_allow_html=True)

# The code below creates that grid of shortcuts to navigate to the main features of our app.
st.divider()

st.markdown(
    "<h1 id='shortcuts' style='text-align: center; font-size: 46px; margin-bottom: 18px;'>Jump right into Card Shark!</h1>",
    unsafe_allow_html=True,
)

# Mana-inspired styling for hero pips and the 4 feature shortcut cards
st.markdown(
    f"""
    <style>
    .mana-pip-row {{
        display: inline-flex;
        gap: 10px;
        align-items: center;
        justify-content: center;
    }}
    .mana-pip {{
        width: 10px;
        height: 10px;
        border-radius: 50%;
        display: inline-block;
        border: 1px solid rgba(255, 255, 255, 0.35);
    }}
    .mana-w {{ background: rgb({MANA_RGB['W']}); box-shadow: 0 0 8px rgba({MANA_RGB['W']}, 0.65); }}
    .mana-u {{ background: rgb({MANA_RGB['U']}); box-shadow: 0 0 8px rgba({MANA_RGB['U']}, 0.70); }}
    .mana-b {{ background: rgb({MANA_RGB['B']}); box-shadow: 0 0 8px rgba({MANA_RGB['B']}, 0.70); }}
    .mana-r {{ background: rgb({MANA_RGB['R']}); box-shadow: 0 0 8px rgba({MANA_RGB['R']}, 0.70); }}
    .mana-g {{ background: rgb({MANA_RGB['G']}); box-shadow: 0 0 8px rgba({MANA_RGB['G']}, 0.70); }}

    div[class*="st-key-mana_card_"] {{
        padding: 20px 22px !important;
        margin-bottom: 14px;
        position: relative;
        overflow: hidden;
        transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease !important;
    }}
    div[class*="st-key-mana_card_"]:hover {{
        transform: translateY(-2px);
    }}
    .st-key-mana_card_builder {{
        background-image: radial-gradient(ellipse 85% 70% at 95% 0%, rgba({MANA_RGB['R']}, 0.20), transparent 65%),
                          radial-gradient(ellipse 75% 65% at 5% 100%, rgba({MANA_RGB['U']}, 0.16), transparent 65%) !important;
        border-top: 2px solid rgba({MANA_RGB['R']}, 0.55) !important;
    }}
    .st-key-mana_card_builder:hover {{
        box-shadow: 0 8px 26px rgba({MANA_RGB['R']}, 0.18) !important;
    }}
    .st-key-mana_card_decks {{
        background-image: radial-gradient(ellipse 85% 70% at 95% 0%, rgba({MANA_RGB['B']}, 0.24), transparent 65%) !important;
        border-top: 2px solid rgba({MANA_RGB['B']}, 0.55) !important;
    }}
    .st-key-mana_card_decks:hover {{
        box-shadow: 0 8px 26px rgba({MANA_RGB['B']}, 0.20) !important;
    }}
    .st-key-mana_card_rules {{
        background-image: radial-gradient(ellipse 85% 70% at 95% 0%, rgba({MANA_RGB['U']}, 0.22), transparent 65%),
                          radial-gradient(ellipse 65% 55% at 0% 100%, rgba({MANA_RGB['W']}, 0.12), transparent 65%) !important;
        border-top: 2px solid rgba({MANA_RGB['U']}, 0.55) !important;
    }}
    .st-key-mana_card_rules:hover {{
        box-shadow: 0 8px 26px rgba({MANA_RGB['U']}, 0.20) !important;
    }}
    .st-key-mana_card_collection {{
        background-image: radial-gradient(ellipse 85% 70% at 95% 0%, rgba({MANA_RGB['G']}, 0.22), transparent 65%) !important;
        border-top: 2px solid rgba({MANA_RGB['G']}, 0.55) !important;
    }}
    .st-key-mana_card_collection:hover {{
        box-shadow: 0 8px 26px rgba({MANA_RGB['G']}, 0.20) !important;
    }}

    .mana-feature-head {{
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 6px;
    }}
    .mana-feature-badge {{
        width: 38px;
        height: 38px;
        border-radius: 10px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 19px;
        flex-shrink: 0;
        border: 1px solid rgba(255, 255, 255, 0.16);
    }}
    .mana-feature-title {{
        font-size: 21px;
        font-weight: 650;
        margin: 0;
        line-height: 1.25;
    }}
    .mana-feature-desc {{
        font-size: 14px;
        opacity: 0.78;
        margin: 0 0 12px 0;
        min-height: 22px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# This helps make the 2x2 grid for the shortcuts
col1, col2 = st.columns(2, gap="medium")

# Makes the left column
with col1:
    with st.container(border=True, key="mana_card_builder"):
        st.markdown(
            f"""
            <div class="mana-feature-head">
                <span class="mana-feature-badge" style="background: rgba({MANA_RGB['R']}, 0.22); box-shadow: 0 0 14px rgba({MANA_RGB['R']}, 0.25);">⚒️</span>
                <h3 class="mana-feature-title">Build a Deck</h3>
            </div>
            <p class="mana-feature-desc">Create a new Magic deck with AI-guided synergy and mana curve balance.</p>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Deck Builder", key="shortcut_builder", use_container_width=True):
            st.switch_page("app.py")

    with st.container(border=True, key="mana_card_rules"):
        st.markdown(
            f"""
            <div class="mana-feature-head">
                <span class="mana-feature-badge" style="background: rgba({MANA_RGB['U']}, 0.22); box-shadow: 0 0 14px rgba({MANA_RGB['U']}, 0.25);">📖</span>
                <h3 class="mana-feature-title">Game Rules</h3>
            </div>
            <p class="mana-feature-desc">Look up MTG rules, turn phases, keywords, and format guidelines.</p>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Read Rules", key="shortcut_rules", use_container_width=True):
            st.switch_page("rules.py")

# Makes the right column
with col2:
    with st.container(border=True, key="mana_card_decks"):
        st.markdown(
            f"""
            <div class="mana-feature-head">
                <span class="mana-feature-badge" style="background: rgba({MANA_RGB['B']}, 0.24); box-shadow: 0 0 14px rgba({MANA_RGB['B']}, 0.28);">🗂️</span>
                <h3 class="mana-feature-title">My Decks</h3>
            </div>
            <p class="mana-feature-desc">View, tag, customize, and manage your saved decklists.</p>
            """,
            unsafe_allow_html=True,
        )
        if st.button("View My Decks", key="shortcut_inventory", use_container_width=True):
            st.switch_page("inventory.py")

    with st.container(border=True, key="mana_card_collection"):
        st.markdown(
            f"""
            <div class="mana-feature-head">
                <span class="mana-feature-badge" style="background: rgba({MANA_RGB['G']}, 0.22); box-shadow: 0 0 14px rgba({MANA_RGB['G']}, 0.25);">🌿</span>
                <h3 class="mana-feature-title">Card Collection</h3>
            </div>
            <p class="mana-feature-desc">Explore and manage your owned Magic card collection.</p>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Get Started", key="shortcut_collection", use_container_width=True):
            st.switch_page("collection.py")

# This section displays the heading and description at the bottom of the landing page.
st.divider()

st.markdown(
    """
    <div style = "text-align: center;">
        <h1>Ready to Build Your Deck?</h1>
        <p style = "font-size: 18px;">
            Explore Magic cards, build your decks, and keep everything
            organized in one place with Card Shark.
        </p>
    </div>
    """,
    unsafe_allow_html = True
)

# This section shows the account buttons: Register / Log In, or the signed-in user.
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    if st.session_state.get("user_id"):
        st.success(f"Signed in as {st.session_state.get('username', 'user')}")
        if st.button("Manage Account", use_container_width = True):
            st.switch_page("login.py")
    else:
        if st.button("Register Now", use_container_width = True, key = "landing_register"):
            st.switch_page("login.py")
        st.markdown(
            "<p style = 'text-align: center; font-size: 13px; margin-top: 8px;'>"
            "Already have an account?</p>",
            unsafe_allow_html = True
        )
        if st.button("Log In", use_container_width = True, key = "landing_login"):
            st.switch_page("login.py")
