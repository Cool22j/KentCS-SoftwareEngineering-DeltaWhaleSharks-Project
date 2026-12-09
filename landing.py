import html
from itertools import zip_longest

import streamlit as st
import database as db
import pymongo
from search import get_card_image_url, search

MANA_RGB = {
    "W": "255, 255, 220",
    "U": "70, 130, 220",
    "B": "130, 90, 160",
    "R": "220, 75, 60",
    "G": "70, 160, 90",
}
#embers
if st.context.theme.type == "light":
    st.markdown(
        """
        <style>
        /* embers: home page only, toned down */
        [data-testid="stAppViewContainer"]::after {
            content: "";
            position: fixed;
            inset: 0;
            z-index: -1;
            pointer-events: none;
            opacity: 0.6;
            background-image:
                radial-gradient(circle at 40px 60px,  rgba(255,255,255,0.95) 0 2px, rgba(255,255,255,0.35) 3px, transparent 6px),
                radial-gradient(circle at 210px 170px, rgba(255,255,255,0.90) 0 2px, rgba(255,255,255,0.30) 3px, transparent 6px),
                radial-gradient(circle at 90px 120px,  rgba(255,237,213,0.95) 0 3px, rgba(255,237,213,0.40) 5px, transparent 9px),
                radial-gradient(circle at 340px 330px, rgba(255,237,213,0.90) 0 3px, rgba(255,237,213,0.35) 5px, transparent 9px);
            background-size: 360px 360px, 360px 360px, 560px 560px, 560px 560px;
            -webkit-mask-image: linear-gradient(180deg, #000 0%, #000 70%, transparent 100%);
            mask-image: linear-gradient(180deg, #000 0%, #000 70%, transparent 100%);
            animation: cs-embers 32s linear infinite;
        }
        @keyframes cs-embers {
            from { background-position: 0 0, 0 0, 0 0, 0 0; }
            to   { background-position: 0 -360px, 0 -360px, 0 -560px, 0 -560px; }
        }
        @media (prefers-reduced-motion: reduce) {
            [data-testid="stAppViewContainer"]::after { animation: none; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

@st.cache_data(ttl=3600, show_spinner=False)
def _load_marquee_cards(limit=16):
    """Fetch a color-diverse sample of popular card artworks for the landing background strip."""
    try:
        cursor = (
            db.get_cards_collection()
            .find(
                {"lang": "en", "edhrec_rank": {"$gt": 0}},
                {
                    "_id": 0,
                    "name": 1,
                    "image_uris": 1,
                    "card_faces": 1,
                    "color_identity": 1,
                    "type_line": 1,
                },
            )
            .sort([("lang", 1), ("edhrec_rank", 1)])
            .limit(50)
            .max_time_ms(2000)
        )
        seen = set()
        buckets = {"W": [], "U": [], "B": [], "R": [], "G": [], "M": [], "C": []}
        for card in cursor:
            name = (card.get("name") or "").strip()
            if not name or name.lower() in seen:
                continue
            if "Basic Land" in (card.get("type_line") or ""):
                continue
            url = get_card_image_url(card, preferred_sizes=("small", "normal", "large"))
            if not url:
                continue
            seen.add(name.lower())
            ci = [c for c in (card.get("color_identity") or []) if c in {"W", "U", "B", "R", "G"}]
            key = ci[0] if len(ci) == 1 else ("M" if len(ci) > 1 else "C")
            buckets[key].append((name, url))
    except (pymongo.errors.PyMongoError, RuntimeError):
        return []

    selected = []
    ordered_buckets = [buckets[k] for k in ("U", "R", "G", "W", "B", "M", "C") if buckets[k]]
    for group in zip_longest(*ordered_buckets):
        for item in group:
            if item is not None:
                selected.append(item)
                if len(selected) >= limit:
                    return selected
    return selected


def _render_background_card_marquee():
    """Render a slow, non-interactive horizontal ribbon of cards behind the hero section."""
    cards = _load_marquee_cards()
    if len(cards) < 6:
        return

    is_light = st.context.theme.type == "light"
    band_opacity = "0.18" if is_light else "0.16"
    card_filter = "saturate(0.85) contrast(0.95)" if is_light else "saturate(0.95)"

    tiles = "".join(
        f"<div class='cs-marquee-card'>"
        f"<img src='{html.escape(url, quote=True)}' alt='{html.escape(name, quote=True)}' decoding='async' />"
        f"</div>"
        for name, url in (cards + cards)
    )

    st.markdown(
        f"""
        <style>
        [data-testid="stAppViewContainer"] {{
            isolation: isolate;
            overflow-x: clip;
        }}
        [data-testid="stMain"] {{
            overflow-x: clip;
        }}
        [data-testid="stMainBlockContainer"] {{
            position: relative;
        }}
        [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] > *:not(:has(.cs-card-marquee)) {{
            position: relative;
            z-index: 1;
        }}
        [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] > *:has(.cs-card-marquee) {{
            position: static !important;
            height: 0 !important;
            min-height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: visible !important;
            z-index: 0;
        }}
        .cs-card-marquee {{
            position: absolute;
            top: 4.5rem;
            left: 50%;
            transform: translateX(-50%);
            width: 100vw;
            overflow: hidden;
            pointer-events: none;
            user-select: none;
            z-index: 0;
            opacity: {band_opacity};
            -webkit-mask-image: linear-gradient(90deg, transparent 0%, #000 10%, #000 90%, transparent 100%);
            mask-image: linear-gradient(90deg, transparent 0%, #000 10%, #000 90%, transparent 100%);
        }}
        .cs-marquee-track {{
            display: flex;
            align-items: center;
            width: max-content;
            gap: 18px;
            padding-right: 18px;
            animation: cs-card-marquee-scroll 80s linear infinite;
            will-change: transform;
        }}
        .cs-marquee-card {{
            flex: 0 0 auto;
            width: clamp(130px, 14vw, 220px);
            aspect-ratio: 488 / 680;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.35);
            filter: {card_filter};
        }}
        .cs-marquee-card img {{
            display: block;
            width: 100%;
            height: 100%;
            object-fit: cover;
        }}
        @keyframes cs-card-marquee-scroll {{
            from {{ transform: translate3d(0, 0, 0); }}
            to   {{ transform: translate3d(-50%, 0, 0); }}
        }}
        @media (prefers-reduced-motion: reduce) {{
            .cs-marquee-track {{
                animation: none;
            }}
        }}
        </style>
        <div class="cs-card-marquee" aria-hidden="true">
            <div class="cs-marquee-track">{tiles}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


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

# styling for the 4 feature shortcut cards
#dark mode
if st.context.theme.type == "dark":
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
#light mode
if st.context.theme.type == "light":
    st.markdown(
        """
        <style>
        div[class*="st-key-mana_card_"] {
            padding: 20px 22px !important;
            margin-bottom: 14px;
            position: relative;
            overflow: hidden;
            min-height: 190px;
            height: 190px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: transform 0.2s ease, background 0.2s ease, box-shadow 0.25s ease !important;

            background: rgba(255, 255, 255, 0.28) !important;
            backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px);
            border: 1px solid rgba(255, 255, 255, 0.5) !important;
        }
        div[class*="st-key-mana_card_"]:hover {
            transform: translateY(-2px);
            background: rgba(255, 255, 255, 0.42) !important;
            box-shadow:
                0 0 0 1px rgba(255, 255, 255, 0.6),
                0 0 30px rgba(255, 255, 255, 0.65),
                0 12px 40px rgba(124, 45, 18, 0.35) !important;
        }

        .mana-feature-head {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 6px;
        }
        .mana-feature-title {
            font-size: 21px;
            font-weight: 650;
            margin: 0;
            line-height: 1.25;
        }
        .mana-feature-desc {
            font-size: 14px;
            opacity: 0.78;
            margin: 0 0 12px 0;
            min-height: 22px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # This creates the first row of shortcut cards
    row1_col1, row1_col2 = st.columns(2, gap="medium")

    # Top left: Build a Deck
    with row1_col1:
        with st.container(border=True, key="mana_card_builder"):
            st.markdown(
                f"""
                <div class="mana-feature-head">
                    <h3 class="mana-feature-title">Build a Deck</h3>
                </div>
                <p class="mana-feature-desc">Create a new Magic deck with AI-guided synergy and mana curve balance.</p>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Open Deck Builder", key="shortcut_builder", use_container_width=True):
                st.switch_page("app.py")

    # Top right: My Decks
    with row1_col2:
        with st.container(border=True, key="mana_card_decks"):
            st.markdown(
                f"""
                <div class="mana-feature-head">
                    <h3 class="mana-feature-title">My Decks</h3>
                </div>
                <p class="mana-feature-desc">
                    View, tag, customize, and manage your saved decklists.
                </p>
                """,
                unsafe_allow_html=True,
            )
            if st.button("View My Decks", key="shortcut_inventory", use_container_width=True):
                st.switch_page("inventory.py")


    # This creates the second row of shortcut cards
    row2_col1, row2_col2 = st.columns(2, gap="medium")

    # Bottom left: Game Rules
    with row2_col1:
        with st.container(border=True, key="mana_card_rules"):
            st.markdown(
                f"""
                <div class="mana-feature-head">
                    <h3 class="mana-feature-title">Game Rules</h3>
                </div>
                <p class="mana-feature-desc">Look up MTG rules, turn phases, keywords, and format guidelines.</p>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Read Rules", key="shortcut_rules", use_container_width=True):
                st.switch_page("rules.py")

    # Bottom right: Card Collection
    with row2_col2:
        with st.container(border=True, key="mana_card_collection"):
            st.markdown(
                f"""
                <div class="mana-feature-head">
                    <h3 class="mana-feature-title">Card Collection</h3>
                </div>
                <p class="mana-feature-desc">
                    Explore and manage your owned Magic card collection.
                </p>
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

_render_background_card_marquee()
