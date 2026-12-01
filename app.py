import streamlit as st
import pymongo
import requests
import user_database as udb
from recommendation import get_recommendations, save_deck_lesson
from rocky import get_model as get_rocky_model, stream_rocky_chat
import database as db
from owned import load_owned_counts, owned_badge, deck_owned_summary
from pricing import (
    BASIC_LAND_NAMES,
    card_unit_price,
    deck_total_cost,
    enrich_cards_pricing,
    format_usd,
    parse_usd,
    tcgplayer_deck_url,
)

def get_card_image_url(card):
    #extract image URL from Scryfall API
    image_urls = card.get("image_uris") or card.get("image_urls")

    if isinstance(image_urls, dict):
        url = (
            image_urls.get("normal")
            or image_urls.get("small")
            or image_urls.get("large")
        )
        if url:
            return url

    faces = card.get("card_faces")

    if isinstance(faces, list) and len(faces) > 0:
        if isinstance(faces[0], dict):
            face_urls = faces[0].get("image_uris")

            if isinstance(face_urls, dict):
                url = (
                    face_urls.get("normal")
                    or face_urls.get("small")
                    or face_urls.get("large")
                )
                if url:
                    return url
    return None

def attach_card_image(card):
    # find and attach image info to card

    if card.get("image_uris") or card.get("image_urls") or card.get("card_faces"):
        return card

    results = db.search_cards(card["name"], limit=20)

    for result in results:
        if result.get("name", "").lower() == card["name"].lower():
            card["id"] = result.get("id")
            card["image_uris"] = result.get("image_uris")
            card["image_urls"] = result.get("image_uris")
            card["card_faces"] = result.get("card_faces")
            break
    return card


def _classify_chat_intent(prompt, has_deck):
    """Classify chat message into 'new_build', 'improve_deck', or 'critique_chat'."""
    if not has_deck:
        return "new_build"
    lower = prompt.strip().lower()

    fresh_cues = ("new deck", "different deck", "start over", "from scratch")
    if any(cue in lower for cue in fresh_cues):
        return "new_build"

    improve_cues = (
        "fix ", "fix it", "fix those", "fix the", "improve", "apply", "update ",
        "refine", "tweak", "adjust", "better deck", "based on", "use your",
        "use that", "make those", "do that", "make it ", "add ", "remove ",
        "replace ", "swap ", "cut ", "switch to", "change ", "more ", "less ",
        "fewer ", "cheaper", "faster", "slower", "budget", "rebuild", "try again",
    )
    build_cues = ("build ", "generate ", "create ", "make a ", "make me ")
    chat_cues = (
        "is this", "is it", "good deck", "how does", "how do", "how would",
        "what ", "why ", "can it", "does it", "would this", "rate", "review",
        "test", "evaluate", "critique", "explain", "weakness", "strength",
        "combo", "win condition", "matchup", "opinion", "think of", "thoughts",
        "tell me", "analyze", "grade",
    )

    is_improve = any(cue in lower for cue in improve_cues)
    is_build = any(cue in lower for cue in build_cues)
    is_chat = "?" in lower or any(cue in lower for cue in chat_cues)

    if is_improve:
        return "improve_deck"
    if is_chat and not is_build:
        return "critique_chat"
    if is_build:
        return "improve_deck"
    return "critique_chat"


def _deck_diff_summary(old_cards, new_cards):
    """Return a concise markdown summary of cards added and cut during a deck revision."""
    old_map = {c["name"]: c["qty"] for c in (old_cards or [])}
    new_map = {c["name"]: c["qty"] for c in (new_cards or [])}
    added = [f"{qty}× {name}" for name, qty in new_map.items() if name not in old_map]
    cut = [name for name in old_map if name not in new_map]
    parts = []
    if added:
        parts.append("**Added:** " + ", ".join(added[:6]) + ("…" if len(added) > 6 else ""))
    if cut:
        parts.append("**Cut:** " + ", ".join(cut[:6]) + ("…" if len(cut) > 6 else ""))
    return "\n\n" + "  \n".join(parts) if parts else ""


def _format_decklist_for_critique(cards):
    """Format deck cards with real Scryfall mana cost, type line, and oracle text."""
    missing = [
        c["name"]
        for c in (cards or [])
        if isinstance(c, dict)
        and c.get("name")
        and c.get("role") != "land"
        and c["name"].lower() not in BASIC_LAND_NAMES
        and not (c.get("oracle_text") or c.get("type_line"))
    ]
    fetched = {}
    if missing:
        try:
            for doc in db.get_cards_collection().find(
                {"lang": "en", "name": {"$in": missing}},
                {"name": 1, "mana_cost": 1, "type_line": 1, "oracle_text": 1, "card_faces": 1},
            ):
                if doc.get("name") and doc["name"] not in fetched:
                    fetched[doc["name"]] = doc
        except (pymongo.errors.PyMongoError, RuntimeError):
            pass

    lines = []
    for c in cards or []:
        if not isinstance(c, dict) or not c.get("name"):
            continue
        doc = fetched.get(c["name"], {})
        faces = (c.get("card_faces") or doc.get("card_faces") or [])
        mana_cost = c.get("mana_cost") or doc.get("mana_cost") or (
            faces[0].get("mana_cost", "") if isinstance(faces, list) and faces and isinstance(faces[0], dict) else ""
        )
        type_line = c.get("type_line") or doc.get("type_line") or ""
        raw_oracle = c.get("oracle_text") or doc.get("oracle_text") or (
            " // ".join(f.get("oracle_text", "") for f in faces if isinstance(f, dict) and f.get("oracle_text"))
            if isinstance(faces, list) else ""
        )
        oracle_snippet = " ".join(str(raw_oracle).split())[:160]
        parts = [f"- {c.get('qty', 1)}x {c['name']}"]
        if mana_cost:
            parts.append(mana_cost)
        if type_line:
            parts.append(type_line)
        if oracle_snippet:
            parts.append(oracle_snippet)
        lines.append(" | ".join(parts))
    return "\n".join(lines)


st.title("MTG Deck Builder")

# Initialize Rocky model in session state
if "rocky_model" not in st.session_state:
    try:
        st.session_state["rocky_model"] = get_rocky_model()
    except (RuntimeError, requests.RequestException):
        st.session_state["rocky_model"] = None

# Initialize chat history and deck state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "build_prompts" not in st.session_state:
    st.session_state["build_prompts"] = []
if "last_critique" not in st.session_state:
    st.session_state["last_critique"] = None
if "apply_critique_triggered" not in st.session_state:
    st.session_state["apply_critique_triggered"] = False
if "deck" not in st.session_state:
    st.session_state["deck"] = None

# Compact deck settings bar
set_col1, set_col2, set_col3 = st.columns([2, 2, 1.5])
with set_col1:
    deck_name = st.text_input("Deck Name", placeholder="Untitled Deck")
with set_col2:
    colors = st.text_input(
        "Colors (optional)",
        placeholder="Dimir, blue-black, U B, or leave blank",
    )
with set_col3:
    deck_format = st.selectbox(
        "Format",
        ["Standard", "Modern", "Commander", "Pioneer", "Legacy", "Vintage", "Pauper"],
    )

# Accept user input (pinned at bottom like Gemini)
prompt = st.chat_input("Describe a deck, ask Rocky to critique it, or tell Rocky to fix its weaknesses...")

if st.session_state.pop("apply_critique_triggered", False) and st.session_state.get("last_critique"):
    prompt = "Rebuild and improve this deck based on your critique."

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})

# Use a Gemini-style split layout (Chat on left, Deck Canvas on right) once a deck exists
if st.session_state["deck"] is not None or prompt:
    chat_col, deck_col = st.columns([1.05, 1.15], gap="large")
else:
    chat_col = st.container()
    deck_col = None

with chat_col:
    chat_box = st.container(height=575, border=False)
    with chat_box:
        if not st.session_state.messages:
            st.caption("Describe a deck to build, ask Rocky to critique it, then say 'fix those issues' to upgrade it.")
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        if prompt:
            intent = _classify_chat_intent(prompt, st.session_state["deck"] is not None)

            with st.chat_message("assistant"):
                if intent in ("new_build", "improve_deck"):
                    old_cards = []
                    feedback_text = None
                    if intent == "new_build":
                        st.session_state["build_prompts"] = [prompt]
                        st.session_state["last_critique"] = None
                        combined_strategy = prompt
                    else:
                        old_cards = (st.session_state["deck"] or {}).get("cards", [])
                        prior_critique = st.session_state.get("last_critique")
                        feedback_parts = [p for p in (prior_critique, prompt) if p]
                        feedback_text = "\nUser request: ".join(feedback_parts)
                        if not st.session_state["build_prompts"]:
                            st.session_state["build_prompts"] = [prompt]
                        combined_strategy = st.session_state["build_prompts"][0]
                        if not prior_critique:
                            st.session_state["build_prompts"].append(prompt)
                            combined_strategy += ". Adjustments: " + "; ".join(st.session_state["build_prompts"][1:])

                    try:
                        with st.spinner(""):
                            result = get_recommendations(
                                combined_strategy,
                                format=deck_format,
                                colors=(colors or (st.session_state["deck"] or {}).get("colors")) if intent == "improve_deck" else colors,
                                feedback=feedback_text,
                                previous_cards=old_cards,
                            )

                        st.session_state["deck"] = {
                            "name": deck_name.strip() or (st.session_state["deck"] or {}).get("name") or "Untitled Deck",
                            "colors": ", ".join(result["colors"]),
                            "format": deck_format,
                            "strategy": result["strategy"],
                            "cards": result["cards"],
                            "tags": (st.session_state["deck"] or {}).get("tags", []),
                        }
                        st.session_state["last_critique"] = None
                        diff_note = _deck_diff_summary(old_cards, result["cards"]) if intent == "improve_deck" else ""
                        response = result["strategy"] + diff_note
                        st.markdown(response)
                    except (ValueError, RuntimeError, requests.RequestException, pymongo.errors.PyMongoError) as error:
                        response = f"Could not generate deck: {error}"
                        st.error(response)
                else:
                    current_deck = st.session_state["deck"]
                    decklist_text = _format_decklist_for_critique(current_deck["cards"])
                    instructions = (
                        "CRITICAL GROUNDING RULE: Every card in the Decklist below is a real, official Magic: The Gathering card "
                        f"verified directly from the live Scryfall database as legal in {current_deck['format']}. "
                        "Some cards are from recent 2024-2026 sets released after your training cutoff—NEVER claim any card "
                        "in the Decklist is fake, made up, or illegal. Base your analysis strictly on the provided mana costs, "
                        "type lines, and oracle text.\n\n"
                        "You are Card Shark, an expert Magic: The Gathering deck-building assistant powered by Rocky. "
                        "The user is asking a question about or wants you to evaluate/test their current deck. "
                        "Give a clear, honest critique covering strengths, mana curve, win conditions, weaknesses, "
                        "and specific card/mechanic improvements so you can upgrade the deck if they ask you to fix it. "
                        "Do not output JSON.\n\n"
                        f"Current Deck: {current_deck['name']} ({current_deck['format']}, Colors: {current_deck['colors'] or 'Colorless'})\n"
                        f"Deck Strategy: {current_deck['strategy']}\n"
                        f"Decklist:\n{decklist_text}"
                    )
                    try:
                        with st.spinner(""):
                            stream = stream_rocky_chat(
                                messages=[
                                    {"role": m["role"], "content": m["content"]}
                                    for m in st.session_state.messages
                                ],
                                model=st.session_state["rocky_model"],
                                instructions=instructions,
                            )
                            response = st.write_stream(stream)
                        st.session_state["last_critique"] = response
                        save_deck_lesson(current_deck["format"], current_deck["colors"], response)
                    except (ValueError, RuntimeError, requests.RequestException) as error:
                        response = f"Could not reach Rocky: {error}"
                        st.error(response)

            st.session_state.messages.append({"role": "assistant", "content": response})

    if st.session_state.get("last_critique") and st.session_state.get("deck") is not None:
        if st.button("Apply Rocky's Critique to Deck", type="primary", use_container_width=True):
            st.session_state["apply_critique_triggered"] = True
            st.rerun()

# Deck Canvas panel on the right (no duplicate strategy/metadata repetition)
if deck_col is not None and st.session_state["deck"] is not None:
    deck = st.session_state["deck"]
    if deck_name.strip():
        deck["name"] = deck_name.strip()
    cards = deck["cards"]
    total_cards = sum(card["qty"] for card in cards)
    owned_counts = load_owned_counts()
    owned_copies, _ = deck_owned_summary(owned_counts, cards)
    price_map = enrich_cards_pricing(cards)
    total_cost, _ = deck_total_cost(cards, price_map)
    user_id = st.session_state.get("user_id")

    with deck_col:
        with st.container(border=True):
            # Header row: deck title + quick actions
            hdr_left, hdr_right = st.columns([2.1, 2.2])
            with hdr_left:
                st.subheader(deck["name"])
                st.caption(
                    f"{deck['format']} · {deck['colors'] or 'Colorless'} · "
                    f"{total_cards} cards ({len(cards)} unique) · "
                    f"Est. {format_usd(total_cost)} · "
                    f"Owned {owned_copies}/{total_cards}"
                )
            with hdr_right:
                btn_col1, btn_col2, btn_col3 = st.columns(3)
                with btn_col1:
                    save_clicked = st.button(
                        "Save",
                        type="primary",
                        use_container_width=True,
                        disabled=not user_id,
                    )
                with btn_col2:
                    st.download_button(
                        "Export",
                        "\n".join(f"{c['qty']} {c['name']}" for c in cards),
                        file_name=f"{deck['name'].lower().replace(' ', '_')}.txt",
                        mime="text/plain",
                        use_container_width=True,
                    )
                with btn_col3:
                    st.link_button(
                        "Buy",
                        tcgplayer_deck_url(cards),
                        use_container_width=True,
                        help="Open decklist in TCGplayer Mass Entry",
                    )

            if not user_id:
                st.page_link("login.py", label="Log in to save decks", icon=":material/person:")

            if save_clicked:
                if len(cards) == 0:
                    st.warning("Add some cards before saving")
                else:
                    try:
                        updated = deck.get("saved_id") and udb.update_deck(
                            deck["saved_id"],
                            user_id,
                            name=deck["name"],
                            deck_format=deck["format"],
                            colors=deck["colors"],
                            strategy=deck["strategy"],
                            deck_cards=cards,
                            tags=deck.get("tags", []),
                        )
                        if updated:
                            st.success("Deck updated!")
                        else:
                            deck["saved_id"] = udb.save_deck(
                                name=deck["name"],
                                deck_format=deck["format"],
                                colors=deck["colors"],
                                strategy=deck["strategy"],
                                deck_cards=cards,
                                tags=deck.get("tags", []),
                                user_id=user_id,
                            )
                            st.success("Deck saved!")
                    except (pymongo.errors.PyMongoError, RuntimeError, ValueError) as error:
                        st.error(f"Could not save deck: {error}")

            # Max cards 60 for all except Commander (100)
            if deck["format"].lower() == "commander":
                max_size = 100
            else:
                max_size = 60
                
            # Add Card - Database search to ensure they are real                
            if "card_search_results" not in st.session_state:
                st.session_state["card_search_results"] = []
            if "card_search_query" not in st.session_state:
                st.session_state["card_search_query"] = ""

            search_col, clear_col = st.columns([4, 1])
            with search_col:
                card_search = st.text_input(
                    "Add a card",
                    placeholder="Search database by name…",
                    label_visibility="collapsed",
                )
            with clear_col:
                if st.button("Clear", use_container_width=True):
                    st.session_state["card_search_results"] = []
                    st.session_state["card_search_query"] = ""
                    st.rerun()

            if card_search.strip() != st.session_state["card_search_query"]:
                st.session_state["card_search_query"] = card_search.strip()
                if card_search.strip():
                    st.session_state["card_search_results"] = db.search_cards(
                        card_search.strip(), limit=8, unique_names=True
                    )
                else:
                    st.session_state["card_search_results"] = []

            max_copies = 1 if deck["format"].lower() == "commander" else 4
            for result in st.session_state["card_search_results"]:
                r_img, r_info, r_add = st.columns([0.8, 3.5, 0.9])
                with r_img:
                    img_url = (
                        (result.get("image_uris") or {}).get("small")
                        or (((result.get("card_faces") or [{}])[0]).get("image_uris") or {}).get("small")
                    )
                    if img_url:
                        st.image(img_url, width=50)
                with r_info:
                    price_val = parse_usd(result)
                    price_str = f" · {format_usd(price_val)}" if price_val is not None else ""
                    st.markdown(f"**{result['name']}**")
                    st.caption(
                        f"{result.get('mana_cost', '')} · "
                        f"{result.get('type_line', '').split('—')[0].strip()}"
                        f"{price_str}"
                    )
                with r_add:
                    if st.button("Add", key=f"add_{result['id']}", use_container_width=True):
                        is_basic = result["name"].lower() in BASIC_LAND_NAMES or "Basic Land" in result.get("type_line", "")
                        existing = next((c for c in cards if c["name"].lower() == result["name"].lower()), None)
                        if existing and not is_basic and existing["qty"] >= max_copies:
                            st.warning(f"Already at max {max_copies} copies of {result['name']}.")
                        else:
                            current_total = sum(c["qty"] for c in cards)
                            trimmed_land = None
                            if current_total >= max_size and not is_basic:
                                for c in reversed(cards):
                                    if c["name"].lower() in BASIC_LAND_NAMES and c["qty"] >= 1:
                                        trimmed_land = c["name"]
                                        if c["qty"] > 1:
                                            c["qty"] -= 1
                                        else:
                                            cards.remove(c)
                                        current_total -= 1
                                        break
                            if current_total >= max_size:
                                st.warning(f"Deck is already at {max_size} cards. Remove a card first.")
                            else:
                                if existing:
                                    existing["qty"] += 1
                                else:
                                    cards.append({
                                        "name": result["name"],
                                        "qty": 1,
                                        "role": "land" if "Land" in result.get("type_line", "") else "added",
                                        "mana_cost": result.get("mana_cost", ""),
                                        "type_line": result.get("type_line", ""),
                                        "oracle_text": result.get("oracle_text", ""),
                                        "image_uris": result.get("image_uris"),
                                        "card_faces": result.get("card_faces"),
                                        "usd_price": (result.get("prices") or {}).get("usd"),
                                        "tcgplayer_url": (result.get("purchase_uris") or {}).get("tcgplayer"),
                                        "popularity_rank": None,
                                    })
                                if trimmed_land:
                                    st.toast(f"Added {result['name']} (trimmed 1 {trimmed_land} to keep {max_size} cards)")
                                st.session_state["card_search_results"] = []
                                st.session_state["card_search_query"] = ""
                                st.rerun()

            if card_search.strip() and not st.session_state["card_search_results"]:
                st.warning("No cards found matching that name.")


            # Scrollable card list inside the deck panel
            cards_box = st.container(height=440, border=False)
            with cards_box:
                if len(cards) == 0:
                    st.info("No cards added yet")

                for i, card in enumerate(cards):
                    attach_card_image(card)
                    image_url = get_card_image_url(card)
                    unit_usd = card_unit_price(card, price_map)
                    c1, c2, c3, c4, c5, c6 = st.columns([1, 3.6, 0.7, 0.6, 0.7, 0.7])

                    with c1:
                        if image_url:
                            st.image(image_url, width=64)
                        else:
                            st.caption("—")
                    with c2:
                        st.markdown(f"**{card['name']}**")
                        caption_parts = []
                        if card.get("role"):
                            caption_parts.append(card["role"].capitalize())
                        if unit_usd is not None and unit_usd > 0:
                            caption_parts.append(format_usd(unit_usd))
                        if card.get("popularity_rank"):
                            caption_parts.append(f"#{card['popularity_rank']:,}")
                        if caption_parts:
                            st.caption(" · ".join(caption_parts))
                        owned_badge(owned_counts, card["name"], needed=card["qty"])
                    with c3:
                        if st.button("−", key=f"minus_{i}", disabled=card["qty"] <= 1):
                            card["qty"] -= 1
                            st.rerun()
                    with c4:
                        st.markdown(f"**{card['qty']}**")
                    with c5:
                        if st.button("+", key=f"plus_{i}"):
                            if sum(c["qty"] for c in cards) < max_size:
                                card["qty"] += 1
                                st.rerun()
                            else:
                                st.warning(f"Deck is at {max_size} cards.")
                    with c6:
                        if st.button("✕", key=f"remove_{i}"):
                            cards.pop(i)
                            st.rerun()
