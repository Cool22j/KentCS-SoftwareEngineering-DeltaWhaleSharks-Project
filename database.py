import math
import os
import re
import uuid
from datetime import datetime
from functools import lru_cache

import pymongo
from dotenv import load_dotenv

load_dotenv()  # reads MONGODB_URI from the .env file


@lru_cache(maxsize=1)
def get_database():
    """Share one MongoDB connection across cards and decks."""
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise RuntimeError("MONGODB_URI is not set. Add it to your .env file.")
    client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=5000)
    return client["Magic_Cards"]


def get_decks_collection():
    """Return saved decks, separate from the imported card catalog."""
    return get_database()["decks"]


def get_cards_collection():
    """Return the imported Scryfall card catalog."""
    return get_database()["Cards"]


def _has_valid_usd_price(card):
    """Return True when card['prices']['usd'] parses as a positive finite USD value."""
    prices = card.get("prices")
    if not isinstance(prices, dict):
        return False
    usd = prices.get("usd")
    if usd is None or isinstance(usd, bool):
        return False
    try:
        value = float(str(usd).strip().lstrip("$"))
    except (TypeError, ValueError):
        return False
    return math.isfinite(value) and value > 0


def _card_quality_key(card):
    """Rank candidate printings so deduplication prefers cards with images and USD prices."""
    image_uris = card.get("image_uris")
    card_faces = card.get("card_faces")
    has_image = bool(
        (isinstance(image_uris, dict) and any(image_uris.values()))
        or (
            isinstance(card_faces, list)
            and any(
                isinstance(face, dict)
                and isinstance(face.get("image_uris"), dict)
                and any(face["image_uris"].values())
                for face in card_faces
            )
        )
    )
    has_media = has_image or bool(image_uris or card_faces)
    has_usd = _has_valid_usd_price(card)
    has_legalities = isinstance(card.get("legalities"), dict) and bool(card["legalities"])
    not_starter = not str(card.get("id", "")).startswith("starter-")
    return (has_image, has_media, has_usd, has_legalities, not_starter)


def search_cards(name="", limit=20, card_type="", unique_names=False):
    """Find English cards by part of their name or type, optionally deduplicated by card name."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 5000:
        raise ValueError("limit must be an integer between 1 and 5000")

    needle = name.strip()
    type_needle = card_type.strip()
    base_query = {"lang": "en"}
    if type_needle:
        base_query["type_line"] = {"$regex": re.escape(type_needle), "$options": "i"}

    collection = get_cards_collection()

    if not unique_names:
        query = dict(base_query)
        if needle:
            query["name"] = {"$regex": re.escape(needle), "$options": "i"}
        return list(collection.find(query).sort("name", 1).limit(limit))

    fetch_limit = min(limit * 4, 5000)
    deduped = {}

    def _absorb(cursor):
        for card in cursor:
            raw_name = card.get("name")
            if not isinstance(raw_name, str) or not raw_name.strip():
                continue
            key = raw_name.strip().lower()
            if key not in deduped or _card_quality_key(card) > _card_quality_key(deduped[key]):
                deduped[key] = card

    if needle:
        escaped = re.escape(needle)
        prefix_query = {**base_query, "name": {"$regex": f"^{escaped}", "$options": "i"}}
        _absorb(collection.find(prefix_query).sort("name", 1).limit(fetch_limit))
        if len(deduped) < limit:
            substring_query = {**base_query, "name": {"$regex": escaped, "$options": "i"}}
            _absorb(collection.find(substring_query).sort("name", 1).limit(fetch_limit))
        lower_needle = needle.lower()
        ranked = sorted(
            deduped.values(),
            key=lambda card: (
                0
                if card.get("name", "").strip().lower() == lower_needle
                else (1 if card.get("name", "").strip().lower().startswith(lower_needle) else 2),
                card.get("name", "").strip().lower(),
            ),
        )
        return ranked[:limit]

    _absorb(collection.find(base_query).sort("name", 1).limit(fetch_limit))
    ranked = sorted(deduped.values(), key=lambda card: card.get("name", "").strip().lower())
    return ranked[:limit]


def search_cards_page(name="", card_type="", page=1, page_size=21):
    """Return (cards, total_count) for one page across the full catalog using the (lang, name) index."""
    page = max(1, int(page))
    page_size = max(1, min(int(page_size), 100))

    match_query = {"lang": "en"}
    needle = (name or "").strip()
    type_needle = (card_type or "").strip()
    if needle:
        match_query["name"] = {"$regex": re.escape(needle), "$options": "i"}
    if type_needle:
        match_query["type_line"] = {"$regex": re.escape(type_needle), "$options": "i"}

    collection = get_cards_collection()
    total = collection.count_documents(match_query)
    if total == 0:
        return [], 0

    skip = (page - 1) * page_size
    # Sort on (lang, name) to use the compound index directly without in-memory sorting (Atlas M0 32MB limit)
    cursor = (
        collection
        .find(match_query)
        .sort([("lang", 1), ("name", 1)])
        .skip(skip)
        .limit(page_size + 10)
    )

    seen = set()
    items = []
    for card in cursor:
        key = (card.get("name") or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        items.append(card)
        if len(items) >= page_size:
            break

    return items, total
