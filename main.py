import pymongo
import streamlit as st

st.set_page_config(
    page_title="Card Shark",
    page_icon=":material/style:",
    layout="wide",
)

import streamlit as st

st.set_page_config(
    page_title="Card Shark",
    page_icon=":material/style:",
    layout="wide",
)

st.components.v1.html(
    """
    <script>
    const doc = window.parent.document;

    function checkTheme() {
        const theme = doc.documentElement.getAttribute("data-theme");

        if (!theme) return;

        const previous = sessionStorage.getItem("cs-theme");

        if (previous && previous !== theme) {
            sessionStorage.setItem("cs-theme", theme);
            window.parent.location.reload();
        } else {
            sessionStorage.setItem("cs-theme", theme);
        }
    }

    const observer = new MutationObserver(checkTheme);

    observer.observe(doc.documentElement, {
        attributes: true,
        attributeFilter: ["data-theme"]
    });

    checkTheme();
    </script>
    """,
    height=0,
)

if st.context.theme.type == "light":
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"] {
            background: linear-gradient(
                180deg,
                #EA580C 0%,
                #F97316 40%,
                #F97316 78%,
                #FB923C 88%,
                #FDBA74 95%,
                #FFF3E6 100%
            ) !important;
            background-attachment: fixed;
            isolation: isolate;
        }

        [data-testid="stHeader"] {
            background: linear-gradient(90deg, rgba(154, 52, 18, 0.97) 0%, rgba(194, 65, 12, 0.95) 55%, rgba(234, 88, 12, 0.92) 100%) !important;
            backdrop-filter: blur(10px);
            -webkit-backdrop-filter: blur(10px);
            border-bottom: none !important;
            box-shadow: 0 8px 24px rgba(124, 45, 18, 0.16);
        }
        [data-testid="stSidebar"] {
            background: transparent !important;
        }

        [data-testid="stHeader"] a {
            color: rgba(255, 255, 255, 0.92) !important;
            border-radius: 999px !important;
            font-weight: 600;
            transition: background 0.2s ease, color 0.2s ease, transform 0.15s ease;
        }
        [data-testid="stHeader"] a * {
            color: inherit !important;
        }
        [data-testid="stHeader"] a:hover {
            background: rgba(255, 255, 255, 0.18) !important;
            transform: translateY(-1px);
        }

        [data-testid="stHeader"] a[aria-current="page"],
        [data-testid="stHeader"] a[data-testid="stTopNavLinkActive"] {
            background: rgba(255, 255, 255, 0.95) !important;
            color: #7C2D12 !important;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.18);
        }
        [data-testid="stHeader"] a[aria-current="page"] *,
        [data-testid="stHeader"] a[data-testid="stTopNavLinkActive"] * {
            color: #7C2D12 !important;
        }

        [data-testid="stBottom"],
        [data-testid="stBottom"] > div,
        [data-testid="stBottomBlockContainer"] {
            background: transparent !important;
        }

        [data-testid="stChatInput"] {
            background: rgba(255, 255, 255, 0.85) !important;
            border: 1px solid rgba(124, 45, 18, 0.35) !important;
            border-radius: 14px;
            box-shadow: 0 6px 24px rgba(124, 45, 18, 0.25);
        }
        [data-testid="stChatInput"] > div,
        [data-testid="stChatInput"] textarea {
            background: transparent !important;
        }

        [data-testid="stChatMessage"] {
            background: rgba(255, 255, 255, 0.35);
            border-radius: 12px;
        }

        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] p {
            color: #431407 !important;
            opacity: 1 !important;
        }

        [data-testid="stLogo"] {
            filter: drop-shadow(0 0 8px rgba(255, 255, 255, 0.45));
            transition: transform 0.25s ease, filter 0.25s ease;
        }
        [data-testid="stLogo"]:hover {
            transform: scale(1.06) rotate(-2deg);
            filter: drop-shadow(0 0 14px rgba(255, 255, 255, 0.85));
        }

        [data-baseweb="tab-list"] {
            background: rgba(255, 255, 255, 0.10);
            border: 1px solid rgba(255, 255, 255, 0.5);
            border-radius: 12px;
            padding: 6px;
            gap: 6px;
        }
        [data-baseweb="tab-border"],
        [data-baseweb="tab-highlight"] {
            display: none !important;
        }
        button[data-baseweb="tab"] {
            border-radius: 8px;
            padding: 8px 16px;
            background: transparent;
        }
        button[data-baseweb="tab"] p {
            color: #431407 !important;
            font-weight: 600;
        }
        button[data-baseweb="tab"]:hover {
            background: rgba(255, 255, 255, 0.25);
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background: rgba(255, 255, 255, 0.9);
        }
        button[data-baseweb="tab"][aria-selected="true"] p {
            color: #1C1007 !important;
        }

        [data-testid="stButtonGroup"] {
            gap: 0 !important;
            background: transparent !important;
        }
        [data-testid="stButtonGroup"] button {
            border: none !important;
            box-shadow: none !important;
            outline: none !important;
            margin: 0 !important;
            border-radius: 0 !important;
        }
        [data-testid="stButtonGroup"] button:first-child {
            border-radius: 10px 0 0 10px !important;
        }
        [data-testid="stButtonGroup"] button:last-child {
            border-radius: 0 10px 10px 0 !important;
            border-left: 1px solid rgba(124, 45, 18, 0.45) !important;
        }

        /* White page headers on the orange background */
        [data-testid="stAppViewContainer"] h1,
        [data-testid="stAppViewContainer"] h2,
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] h4,
        [data-testid="stAppViewContainer"] h5,
        [data-testid="stAppViewContainer"] h6 {
            color: #FFFFFF !important;
            text-shadow: 0 1px 8px rgba(124, 45, 18, 0.28);
        }
        [data-testid="stAppViewContainer"] h1 span,
        [data-testid="stAppViewContainer"] h2 span,
        [data-testid="stAppViewContainer"] h3 span,
        [data-testid="stAppViewContainer"] h4 span,
        [data-testid="stAppViewContainer"] h5 span,
        [data-testid="stAppViewContainer"] h6 span {
            color: inherit !important;
        }

        /* Dark heading reset inside light surfaces */
        [data-testid="stDialog"] h1,
        [data-testid="stDialog"] h2,
        [data-testid="stDialog"] h3,
        [data-testid="stDialog"] h4,
        [data-testid="stDialog"] h5,
        [data-testid="stDialog"] h6,
        div[class*="st-key-auth_card"] h1,
        div[class*="st-key-auth_card"] h2,
        div[class*="st-key-auth_card"] h3,
        div[class*="st-key-auth_card"] h4,
        div[class*="st-key-signin_prompt_card"] h1,
        div[class*="st-key-signin_prompt_card"] h2,
        div[class*="st-key-signin_prompt_card"] h3,
        div[class*="st-key-signin_prompt_card"] h4,
        [data-testid="stAlertContainer"] h1,
        [data-testid="stAlertContainer"] h2,
        [data-testid="stAlertContainer"] h3,
        [data-testid="stAlertContainer"] h4 {
            color: #7C2D12 !important;
            text-shadow: none !important;
        }

        /* Warm frosted-cream alert banners */
        [data-testid="stAlertContainer"] {
            background: rgba(255, 248, 240, 0.94) !important;
            border: 1px solid rgba(124, 45, 18, 0.18) !important;
            border-radius: 12px !important;
            box-shadow: 0 6px 20px rgba(124, 45, 18, 0.14);
            color: #431407 !important;
        }
        [data-testid="stAlertContainer"] p,
        [data-testid="stAlertContainer"] span,
        [data-testid="stAlertContainer"] strong {
            color: inherit !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) {
            border-left: 4px solid #C2410C !important;
            color: #431407 !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) svg {
            color: #C2410C !important;
            fill: #C2410C !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {
            border-left: 4px solid #15803D !important;
            color: #14532D !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) svg {
            color: #15803D !important;
            fill: #15803D !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {
            border-left: 4px solid #D97706 !important;
            color: #78350F !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) svg {
            color: #B45309 !important;
            fill: #B45309 !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) {
            border-left: 4px solid #B91C1C !important;
            color: #7F1D1D !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) svg {
            color: #B91C1C !important;
            fill: #B91C1C !important;
        }

        /* Centered warm-cream auth & sign-in prompt cards */
        div[class*="st-key-auth_card"],
        div[class*="st-key-signin_prompt_card"] {
            background: rgba(255, 247, 237, 0.95) !important;
            border: 1px solid rgba(255, 255, 255, 0.85) !important;
            border-radius: 16px !important;
            padding: 24px 28px !important;
            box-shadow: 0 14px 36px rgba(124, 45, 18, 0.22) !important;
        }
        div[class*="st-key-auth_card"] [data-baseweb="tab-list"] {
            background: rgba(124, 45, 18, 0.08) !important;
            border: 1px solid rgba(124, 45, 18, 0.14) !important;
        }
        div[class*="st-key-auth_card"] button[data-baseweb="tab"][aria-selected="true"] {
            background: #FFFFFF !important;
            box-shadow: 0 2px 8px rgba(124, 45, 18, 0.12);
        }
        div[class*="st-key-auth_card"] [data-testid="stForm"] {
            border: none !important;
            padding: 8px 0 0 0 !important;
            background: transparent !important;
        }

        /* Warm frosted pill style for in-page links */
        [data-testid="stPageLink-NavLink"] {
            background: rgba(255, 247, 237, 0.92) !important;
            border: 1px solid rgba(124, 45, 18, 0.22) !important;
            border-radius: 10px !important;
            padding: 8px 14px !important;
            transition: background 0.15s ease, transform 0.15s ease;
        }
        [data-testid="stPageLink-NavLink"] * {
            color: #7C2D12 !important;
            font-weight: 600;
        }
        [data-testid="stPageLink-NavLink"]:hover {
            background: #FFFFFF !important;
            transform: translateY(-1px);
        }

        /* White page headers on the orange background */
        [data-testid="stAppViewContainer"] h1,
        [data-testid="stAppViewContainer"] h2,
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] h4,
        [data-testid="stAppViewContainer"] h5,
        [data-testid="stAppViewContainer"] h6 {
            color: #FFFFFF !important;
            text-shadow: 0 1px 8px rgba(124, 45, 18, 0.28);
        }
        [data-testid="stAppViewContainer"] h1 span,
        [data-testid="stAppViewContainer"] h2 span,
        [data-testid="stAppViewContainer"] h3 span,
        [data-testid="stAppViewContainer"] h4 span,
        [data-testid="stAppViewContainer"] h5 span,
        [data-testid="stAppViewContainer"] h6 span {
            color: inherit !important;
        }

        /* Dark heading reset inside light surfaces */
        [data-testid="stDialog"] h1,
        [data-testid="stDialog"] h2,
        [data-testid="stDialog"] h3,
        [data-testid="stDialog"] h4,
        [data-testid="stDialog"] h5,
        [data-testid="stDialog"] h6,
        div[class*="st-key-auth_card"] h1,
        div[class*="st-key-auth_card"] h2,
        div[class*="st-key-auth_card"] h3,
        div[class*="st-key-auth_card"] h4,
        div[class*="st-key-signin_prompt_card"] h1,
        div[class*="st-key-signin_prompt_card"] h2,
        div[class*="st-key-signin_prompt_card"] h3,
        div[class*="st-key-signin_prompt_card"] h4,
        [data-testid="stAlertContainer"] h1,
        [data-testid="stAlertContainer"] h2,
        [data-testid="stAlertContainer"] h3,
        [data-testid="stAlertContainer"] h4 {
            color: #7C2D12 !important;
            text-shadow: none !important;
        }

        /* Warm frosted-cream alert banners */
        [data-testid="stAlertContainer"] {
            background: rgba(255, 248, 240, 0.94) !important;
            border: 1px solid rgba(124, 45, 18, 0.18) !important;
            border-radius: 12px !important;
            box-shadow: 0 6px 20px rgba(124, 45, 18, 0.14);
            color: #431407 !important;
        }
        [data-testid="stAlertContainer"] p,
        [data-testid="stAlertContainer"] span,
        [data-testid="stAlertContainer"] strong {
            color: inherit !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) {
            border-left: 4px solid #C2410C !important;
            color: #431407 !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) svg {
            color: #C2410C !important;
            fill: #C2410C !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {
            border-left: 4px solid #15803D !important;
            color: #14532D !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) svg {
            color: #15803D !important;
            fill: #15803D !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {
            border-left: 4px solid #D97706 !important;
            color: #78350F !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) svg {
            color: #B45309 !important;
            fill: #B45309 !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) {
            border-left: 4px solid #B91C1C !important;
            color: #7F1D1D !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) svg {
            color: #B91C1C !important;
            fill: #B91C1C !important;
        }

        /* Centered warm-cream auth & sign-in prompt cards */
        div[class*="st-key-auth_card"],
        div[class*="st-key-signin_prompt_card"] {
            background: rgba(255, 247, 237, 0.95) !important;
            border: 1px solid rgba(255, 255, 255, 0.85) !important;
            border-radius: 16px !important;
            padding: 24px 28px !important;
            box-shadow: 0 14px 36px rgba(124, 45, 18, 0.22) !important;
        }
        div[class*="st-key-auth_card"] [data-baseweb="tab-list"] {
            background: rgba(124, 45, 18, 0.08) !important;
            border: 1px solid rgba(124, 45, 18, 0.14) !important;
        }
        div[class*="st-key-auth_card"] button[data-baseweb="tab"][aria-selected="true"] {
            background: #FFFFFF !important;
            box-shadow: 0 2px 8px rgba(124, 45, 18, 0.12);
        }
        div[class*="st-key-auth_card"] [data-testid="stForm"] {
            border: none !important;
            padding: 8px 0 0 0 !important;
            background: transparent !important;
        }

        /* Warm frosted pill style for in-page links */
        [data-testid="stPageLink-NavLink"] {
            background: rgba(255, 247, 237, 0.92) !important;
            border: 1px solid rgba(124, 45, 18, 0.22) !important;
            border-radius: 10px !important;
            padding: 8px 14px !important;
            transition: background 0.15s ease, transform 0.15s ease;
        }
        [data-testid="stPageLink-NavLink"] * {
            color: #7C2D12 !important;
            font-weight: 600;
        }
        [data-testid="stPageLink-NavLink"]:hover {
            background: #FFFFFF !important;
            transform: translateY(-1px);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


from pages import *
import user_database as udb
import users

COOKIE_NAME = "cardshark_session"

if not st.session_state.get("user_id"):
    token = st.context.cookies.get(COOKIE_NAME)
    if token:
        try:
            uid = udb.get_session_user_id(token)
            user = users.get_user(uid) if uid else None
        except (pymongo.errors.PyMongoError, RuntimeError):
            user = None
        if user:
            st.session_state["user_id"] = user["_id"]
            st.session_state["username"] = user["username"]
            st.session_state["session_token"] = token

st.logo("logo.png", size="large")

# create navigation bar
nv = st.navigation(
    [landing, rules, deckBuilder, deckInventory, cardCollection, account, edit],
    position="top",
)
nv.run()