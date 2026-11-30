import streamlit as st
import pymongo
import user_database as udb
from pages import deckInventory
from search import search
from owned import load_owned_counts, owned_badge, deck_owned_summary
from pricing import (
    card_unit_price,
    deck_total_cost,
    enrich_cards_pricing,
    format_usd,
    tcgplayer_deck_url,
)


deck = st.session_state.get("deckToEdit")
if not deck:
    st.info("Select a deck from Deck Inventory to edit.")
    st.stop()

#create tags method
def createTag(current_tags = None):
    #handle decks created before tagging was implemented
    if current_tags is None:
        current_tags = []
    #create tag interface
    tag_mode = st.segmented_control(
        "Tag mode",
        ["Existing", "Your Own"],
        default="Existing",
        selection_mode="single",
        label_visibility="collapsed",
        key=f"Tag_mode",
    )

    if tag_mode == "Existing":
        possibleTags = [ 
            "Aggressive",
            "Defensive",
            "Quick",
            "High Cost"
        ]

        new_tag = st.multiselect(
            "Select a tag",
            options = possibleTags,
            select_all = False,
        )
    #text input and multiselect return different datatypes. text input must be converted to a list
    elif tag_mode == "Your Own":
        new_tag = [st.text_input(
            "Create your own tag",
            placeholder="My tag",
            key = "new_tag",
        ).strip()]

    if st.button("Add Tag", key = "add_tag"):
        added = []
        for tag in new_tag:
            if tag not in current_tags:
                current_tags.append(tag)
                added.append(tag)

        if added:
            st.success(f"Added {new_tag}!")
        elif new_tag:
            st.warning("Tag already exists.")
        st.rerun()
    return current_tags



colors = {
    "W": "255, 255, 220",
    "U": "70, 130, 220",
    "B": "130, 90, 160",
    "R": "220, 75, 60",
    "G": "70, 160, 90",
}

# set gradient background
deckColor = deck.get("colors", "")
if isinstance(deckColor, str):
    deckColor = [c.strip() for c in deckColor.split(",")]

gradientColors = [
    colors[c]
    for c in deckColor
    if c in colors
]

if gradientColors:
    gradients = ", ".join(
        f"radial-gradient(ellipse at {i * 100 / max(len(gradientColors)-1, 1)}% 100%, rgba({color}, 0.35), transparent 65%)"
        for i, color in enumerate(gradientColors)
    )

    st.markdown(
        f"""
        <style>
        .stApp {{background-image: {gradients} !important; background-attachment: fixed; background-repeat: no-repeat;}}
        </style>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    f"<h1 style='text-align: center;'> {deck['name']} </h1>",
    unsafe_allow_html=True,
)

search(True, deck)

#if a deck was created before the tag dict, add it in
deck.setdefault("tags", [])

price_map = enrich_cards_pricing(deck["cards"])
total_cost, _ = deck_total_cost(deck["cards"], price_map)

meta_col1, meta_col2, meta_col3, meta_col4 = st.columns([1, 1, 1, 1.2])
with meta_col1:
    st.metric("Format", deck["format"])
with meta_col2:
    st.metric("Colors", deck["colors"] or "Colorless")
with meta_col3:
    st.metric("Estimated Cost", format_usd(total_cost))
with meta_col4:
    st.write("")
    st.link_button("Buy Deck on TCGplayer", tcgplayer_deck_url(deck["cards"]), use_container_width=True)
with st.container(border = True):
    st.write("Tags:")
    st.caption("Click a tag to remove it")
    if deck['tags']:
        #columns for tags
        tagCols = st.columns(len(deck['tags']), gap="xxsmall")
        for i, tag in enumerate(deck["tags"]):
            with tagCols[i]:
                if st.button(tag, key=f"tag_{i}", use_container_width=True):
                    deck["tags"].remove(tag)
                    st.rerun()
    else:
        st.write("No tags yet.")
    deck["tags"] = createTag(deck.get("tags", []))


with st.container(border=True): 
    st.write("Strategy:", deck["strategy"])


st.subheader("Cards:")

owned_counts = load_owned_counts()
owned_copies, total_copies = deck_owned_summary(owned_counts, deck["cards"])
if owned_counts:
    st.caption(f"You own {owned_copies} of the {total_copies} cards in this deck.")

outCol1, outCol2, outCol3 = st.columns([1, 1, 1], gap = "small")

for i, card in enumerate(deck["cards"]):
    if i%3 == 0:
        with outCol1:
            with st.container(border=True, width = 500):

                col1, col2, col3 = st.columns([1, 3, 1])

                with col1:
                    if st.button("−", key=f"remove_{i}"):
                        if card["qty"] > 1:
                            card["qty"] -= 1
                        else:
                            deck["cards"].remove(card)

                        st.rerun()

                with col2:
                    image_url = (card.get("image_uris") or {}).get("normal")
                    if not image_url:
                        faces = card.get("card_faces") or []
                        if faces:
                            image_url = (
                                (faces[0].get("image_uris") or {}).get("normal")
                            )          
                    if image_url:
                        st.image(image_url, use_container_width=True)
                    else:
                        st.caption("Image unavailable (This may be a basic land)")
                    unit_usd = card_unit_price(card, price_map)
                    price_label = f" · {format_usd(unit_usd)}" if unit_usd is not None and unit_usd > 0 else ""
                    st.caption(f"× {card['qty']}{price_label}")
                    st.caption(f"Role: {card.get('role') or '—'}")
                    owned_badge(owned_counts, card["name"], needed=card["qty"])


                with col3:
                    if st.button("+", key=f"add_{i}"):
                        card["qty"] += 1
                        st.rerun()
    elif i%3 == 1:
        with outCol2:
            with st.container(border=True, width = 500):

                col1, col2, col3 = st.columns([1, 3, 1])

                with col1:
                    if st.button("−", key=f"remove_{i}"):
                        if card["qty"] > 1:
                            card["qty"] -= 1
                        else:
                            deck["cards"].remove(card)

                        st.rerun()

                with col2:
                    image_url = (card.get("image_uris") or {}).get("normal")
                    if not image_url:
                        faces = card.get("card_faces") or []
                        if faces:
                            image_url = (
                                (faces[0].get("image_uris") or {}).get("normal")
                            )          
                    if image_url:
                        st.image(image_url, use_container_width=True)
                    else:
                        st.caption("Image unavailable (This may be a basic land)")
                    unit_usd = card_unit_price(card, price_map)
                    price_label = f" · {format_usd(unit_usd)}" if unit_usd is not None and unit_usd > 0 else ""
                    st.caption(f"× {card['qty']}{price_label}")
                    st.caption(f"Role: {card.get('role') or '—'}")
                    owned_badge(owned_counts, card["name"], needed=card["qty"])


                with col3:
                    if st.button("+", key=f"add_{i}"):
                        card["qty"] += 1
                        st.rerun()
    else:
        with outCol3:
            with st.container(border=True, width = 500):

                col1, col2, col3 = st.columns([1, 3, 1])

                with col1:
                    if st.button("−", key=f"remove_{i}"):
                        if card["qty"] > 1:
                            card["qty"] -= 1
                        else:
                            deck["cards"].remove(card)

                        st.rerun()

                with col2:
                    image_url = (card.get("image_uris") or {}).get("normal")
                    if not image_url:
                        faces = card.get("card_faces") or []
                        if faces:
                            image_url = (
                                (faces[0].get("image_uris") or {}).get("normal")
                            )          
                    if image_url:
                        st.image(image_url, use_container_width=True)
                    else:
                        st.caption("Image unavailable (This may be a basic land)")
                    unit_usd = card_unit_price(card, price_map)
                    price_label = f" · {format_usd(unit_usd)}" if unit_usd is not None and unit_usd > 0 else ""
                    st.caption(f"× {card['qty']}{price_label}")
                    st.caption(f"Role: {card.get('role') or '—'}")
                    owned_badge(owned_counts, card["name"], needed=card["qty"])


                with col3:
                    if st.button("+", key=f"add_{i}"):
                        card["qty"] += 1
                        st.rerun()


cards = deck["cards"]
user_id = deck["user_id"]

if st.button("Cancel", disabled=not user_id):
    st.switch_page(deckInventory)

if st.button("Save Deck", disabled=not user_id):
    try:
        updated = deck.get("_id") and udb.update_deck(
            deck["_id"],
            user_id,
            name=deck["name"],
            deck_format=deck["format"],
            colors=deck["colors"],
            strategy=deck["strategy"],
            deck_cards=cards,
            tags=deck["tags"],
        )
        if updated:
            st.success("Deck updated!")
        else:
            deck["_id"] = udb.save_deck(
                name=deck["name"],
                deck_format=deck["format"],
                colors=deck["colors"],
                strategy=deck["strategy"],
                deck_cards=cards,
                user_id=user_id,
                tags=deck["tags"],
            )
            st.success("Deck saved successfully!")
    except (pymongo.errors.PyMongoError, RuntimeError, ValueError) as error:
        st.error(f"Could not save deck: {error}")