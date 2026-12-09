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


VALID_COLORS = frozenset({"W", "U", "B", "R", "G", "C"})
VALID_RARITIES = frozenset({"common", "uncommon", "rare", "mythic"})
VALID_LEGALITIES = frozenset({"standard", "pioneer", "modern", "commander", "legacy", "vintage", "pauper"})
MAX_IN_MEMORY_SORT_SCAN = 40000


def _parse_usd_sort_value(card):
    """Parse prices.usd as a finite float for sorting, or return None."""
    prices = card.get("prices")
    if not isinstance(prices, dict):
        return None
    usd = prices.get("usd")
    if usd is None or isinstance(usd, bool):
        return None
    try:
        value = float(str(usd).strip().lstrip("$"))
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) and value >= 0 else None


def build_card_search_query(
    name="",
    card_type="",
    oracle_text="",
    colors=None,
    color_mode="any",
    legality="",
    rarities=None,
    cmc_min=None,
    cmc_max=None,
):
    """Build a MongoDB filter document for English catalog search."""
    and_clauses = [{"lang": "en"}]

    needle = (name or "").strip()
    if needle:
        and_clauses.append({"name": {"$regex": re.escape(needle), "$options": "i"}})

    type_needle = (card_type or "").strip()
    if type_needle and type_needle.lower() not in {"all", "all types"}:
        and_clauses.append({"type_line": {"$regex": re.escape(type_needle), "$options": "i"}})

    oracle_needle = (oracle_text or "").strip()
    if oracle_needle:
        escaped_oracle = re.escape(oracle_needle)
        and_clauses.append({
            "$or": [
                {"oracle_text": {"$regex": escaped_oracle, "$options": "i"}},
                {"card_faces.oracle_text": {"$regex": escaped_oracle, "$options": "i"}},
            ]
        })

    if colors:
        norm_colors = []
        for c in colors:
            code = str(c).strip().upper()
            if code in VALID_COLORS and code not in norm_colors:
                norm_colors.append(code)
        wubrg = [c for c in norm_colors if c != "C"]
        want_colorless = "C" in norm_colors

        if wubrg or want_colorless:
            mode = (color_mode or "any").strip().lower()
            if mode == "exact":
                exact_clauses = []
                if wubrg:
                    exact_clauses.append({
                        "$and": [
                            {"color_identity": {"$all": wubrg}},
                            {"color_identity": {"$size": len(wubrg)}},
                        ]
                    })
                if want_colorless:
                    exact_clauses.append({"color_identity": {"$size": 0}})
                and_clauses.append(exact_clauses[0] if len(exact_clauses) == 1 else {"$or": exact_clauses})
            elif mode == "within":
                and_clauses.append({"color_identity": {"$not": {"$elemMatch": {"$nin": wubrg}}}})
            elif mode == "all":
                all_clauses = []
                if wubrg:
                    all_clauses.append({"color_identity": {"$all": wubrg}})
                if want_colorless:
                    all_clauses.append({"color_identity": {"$size": 0}})
                and_clauses.append(all_clauses[0] if len(all_clauses) == 1 else {"$or": all_clauses})
            else:
                any_clauses = []
                if wubrg:
                    any_clauses.append({"color_identity": {"$in": wubrg}})
                if want_colorless:
                    any_clauses.append({"color_identity": {"$size": 0}})
                and_clauses.append(any_clauses[0] if len(any_clauses) == 1 else {"$or": any_clauses})

    fmt = (legality or "").strip().lower()
    if fmt in VALID_LEGALITIES:
        if fmt == "vintage":
            and_clauses.append({"legalities.vintage": {"$in": ["legal", "restricted"]}})
        else:
            and_clauses.append({f"legalities.{fmt}": "legal"})

    if rarities:
        norm_rarities = [
            str(r).strip().lower()
            for r in rarities
            if str(r).strip().lower() in VALID_RARITIES
        ]
        if norm_rarities:
            and_clauses.append({"rarity": {"$in": list(dict.fromkeys(norm_rarities))}})

    cmc_cond = {}
    if cmc_min is not None:
        cmc_cond["$gte"] = float(cmc_min)
    if cmc_max is not None:
        cmc_cond["$lte"] = float(cmc_max)
    if cmc_cond:
        and_clauses.append({"cmc": cmc_cond})

    return and_clauses[0] if len(and_clauses) == 1 else {"$and": and_clauses}


def _dedupe_card_stream(cursor, limit):
    """Collect up to `limit` unique-by-name cards from a Mongo cursor."""
    seen = set()
    items = []
    for card in cursor:
        key = (card.get("name") or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        items.append(card)
        if len(items) >= limit:
            break
    return items


def _search_cards_in_memory_sort(collection, match_query, sort_by, page, page_size):
    """Sort by non-indexed fields (cmc / price) using minimal projection without Atlas 32MB sort errors."""
    projection = {"_id": 1, "name": 1, "cmc": 1, "prices.usd": 1}
    cursor = collection.find(match_query, projection).limit(MAX_IN_MEMORY_SORT_SCAN)

    deduped = {}
    for doc in cursor:
        raw_name = doc.get("name")
        if not isinstance(raw_name, str) or not raw_name.strip():
            continue
        key = raw_name.strip().lower()
        usd = _parse_usd_sort_value(doc)
        if key not in deduped:
            deduped[key] = {
                "_id": doc["_id"],
                "name": raw_name.strip(),
                "cmc": doc.get("cmc"),
                "usd": usd,
            }
        elif usd is not None:
            existing_usd = deduped[key]["usd"]
            if existing_usd is None or usd < existing_usd:
                deduped[key] = {
                    "_id": doc["_id"],
                    "name": raw_name.strip(),
                    "cmc": doc.get("cmc"),
                    "usd": usd,
                }

    rows = list(deduped.values())
    if not rows:
        return [], 0

    if sort_by == "cmc_asc":
        rows.sort(key=lambda r: (r["cmc"] is None, r["cmc"] if isinstance(r["cmc"], (int, float)) else 0.0, r["name"].lower()))
    elif sort_by == "cmc_desc":
        rows.sort(key=lambda r: (r["cmc"] is None, -(r["cmc"] if isinstance(r["cmc"], (int, float)) else 0.0), r["name"].lower()))
    elif sort_by == "price_asc":
        rows.sort(key=lambda r: (r["usd"] is None, r["usd"] if r["usd"] is not None else 0.0, r["name"].lower()))
    elif sort_by == "price_desc":
        rows.sort(key=lambda r: (r["usd"] is None, -(r["usd"] if r["usd"] is not None else 0.0), r["name"].lower()))

    total = len(rows)
    skip = (page - 1) * page_size
    page_rows = rows[skip : skip + page_size]
    if not page_rows:
        return [], total

    page_ids = [r["_id"] for r in page_rows]
    docs_by_id = {doc["_id"]: doc for doc in collection.find({"_id": {"$in": page_ids}})}
    items = [docs_by_id[oid] for oid in page_ids if oid in docs_by_id]
    return items, total


def search_cards_page(
    name="",
    card_type="",
    page=1,
    page_size=21,
    oracle_text="",
    colors=None,
    color_mode="any",
    legality="",
    rarities=None,
    cmc_min=None,
    cmc_max=None,
    sort_by="name",
):
    """Return (cards, total_count) for one page across the catalog with filters and sorting."""
    page = max(1, int(page))
    page_size = max(1, min(int(page_size), 100))

    match_query = build_card_search_query(
        name=name,
        card_type=card_type,
        oracle_text=oracle_text,
        colors=colors,
        color_mode=color_mode,
        legality=legality,
        rarities=rarities,
        cmc_min=cmc_min,
        cmc_max=cmc_max,
    )

    collection = get_cards_collection()
    if sort_by in {"cmc_asc", "cmc_desc", "price_asc", "price_desc"}:
        return _search_cards_in_memory_sort(collection, match_query, sort_by, page, page_size)

    total = collection.count_documents(match_query)
    if total == 0:
        return [], 0

    skip = (page - 1) * page_size

    if sort_by == "popular":
        ranked_query = {"$and": [match_query, {"edhrec_rank": {"$gt": 0}}]}
        ranked_total = collection.count_documents(ranked_query)
        items = []
        if skip < ranked_total:
            ranked_cursor = (
                collection
                .find(ranked_query)
                .sort([("lang", 1), ("edhrec_rank", 1)])
                .skip(skip)
                .limit(page_size + 10)
            )
            items = _dedupe_card_stream(ranked_cursor, page_size)

        if len(items) < page_size:
            unranked_query = {
                "$and": [
                    match_query,
                    {
                        "$or": [
                            {"edhrec_rank": {"$exists": False}},
                            {"edhrec_rank": None},
                            {"edhrec_rank": {"$lte": 0}},
                        ]
                    },
                ]
            }
            unranked_skip = max(0, skip - ranked_total)
            remaining = page_size - len(items)
            unranked_cursor = (
                collection
                .find(unranked_query)
                .sort([("lang", 1), ("name", 1)])
                .skip(unranked_skip)
                .limit(remaining + 10)
            )
            seen = {(c.get("name") or "").strip().lower() for c in items}
            for card in _dedupe_card_stream(unranked_cursor, remaining + 10):
                key = (card.get("name") or "").strip().lower()
                if key and key not in seen:
                    seen.add(key)
                    items.append(card)
                    if len(items) >= page_size:
                        break
        return items, total

    # Default: sort on (lang, name) to use the compound index directly without in-memory sorting (Atlas M0 32MB limit)
    cursor = (
        collection
        .find(match_query)
        .sort([("lang", 1), ("name", 1)])
        .skip(skip)
        .limit(page_size + 10)
    )
    return _dedupe_card_stream(cursor, page_size), total
