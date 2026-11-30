"""Deck cost estimation and TCGplayer purchase link helpers (issues #19 & #20)."""

import math
import urllib.parse

import pymongo
import streamlit as st

import database

BASIC_LAND_NAMES = frozenset({"plains", "island", "swamp", "mountain", "forest", "wastes"})
_SMALL_TITLE_WORDS = frozenset({
    "a", "an", "and", "as", "at", "by", "for", "from",
    "in", "into", "of", "on", "or", "the", "to", "with",
})


def parse_usd(val) -> float | None:
    """Safely parse a string, number, or card dict into a positive USD float, else None."""
    if val is None or isinstance(val, bool):
        return None

    if isinstance(val, dict):
        prices_obj = val.get("prices")
        candidates = (
            val.get("usd_price"),
            prices_obj.get("usd") if isinstance(prices_obj, dict) else None,
            val.get("price_usd"),
            val.get("usd"),
        )
        for candidate in candidates:
            parsed = parse_usd(candidate)
            if parsed is not None:
                return parsed
        return None

    if isinstance(val, (int, float)):
        num = float(val)
        return num if math.isfinite(num) and num > 0 else None

    if isinstance(val, str):
        cleaned = val.strip().lstrip("$").replace(",", "").strip()
        if not cleaned:
            return None
        try:
            num = float(cleaned)
        except ValueError:
            return None
        return num if math.isfinite(num) and num > 0 else None

    return None


def _is_basic_land(card: dict) -> bool:
    """Return True if card is a standard Basic Land."""
    if not isinstance(card, dict):
        return False
    name = str(card.get("name") or "").strip().lower()
    if name in BASIC_LAND_NAMES:
        return True
    type_line = str(card.get("type_line") or "")
    return "Basic Land" in type_line


def _smart_title_case(name: str) -> str:
    """Convert hand-typed card names toward Scryfall title casing for $in queries."""
    faces = []
    for face in name.split("//"):
        words = face.strip().split()
        cased_words = []
        for idx, word in enumerate(words):
            lower = word.lower()
            if idx > 0 and lower in _SMALL_TITLE_WORDS:
                cased_words.append(lower)
            else:
                cased_words.append("-".join(part[:1].upper() + part[1:].lower() for part in word.split("-")))
        faces.append(" ".join(cased_words))
    return " // ".join(faces)


def _merge_price_entry(store: dict[str, dict], key: str, usd: float | None, tcgplayer: str | None) -> None:
    """Record or update a lowercase card key, preferring the lowest positive USD printing."""
    if not key:
        return
    if key not in store:
        store[key] = {"usd": usd, "tcgplayer": tcgplayer}
        return

    current = store[key]
    if usd is not None and (current["usd"] is None or usd < current["usd"]):
        current["usd"] = usd
        if tcgplayer:
            current["tcgplayer"] = tcgplayer
    elif current["tcgplayer"] is None and tcgplayer:
        current["tcgplayer"] = tcgplayer


@st.cache_data(ttl=3600, show_spinner=False)
def lookup_prices_by_name(names: tuple[str, ...]) -> dict[str, dict]:
    """Batch-lookup lowest positive USD prices and TCGplayer links for English cards."""
    if not names:
        return {}
    query_names = [n.strip() for n in dict.fromkeys(names) if isinstance(n, str) and n.strip()]
    if not query_names:
        return {}

    try:
        cursor = database.get_cards_collection().find(
            {"lang": "en", "name": {"$in": query_names}},
            {"_id": 0, "name": 1, "prices": 1, "purchase_uris": 1},
        )
        results: dict[str, dict] = {}
        for doc in cursor:
            doc_name = doc.get("name")
            if not isinstance(doc_name, str) or not doc_name.strip():
                continue
            prices = doc.get("prices")
            uris = doc.get("purchase_uris")
            usd = parse_usd(prices.get("usd") if isinstance(prices, dict) else None)
            raw_tcg = uris.get("tcgplayer") if isinstance(uris, dict) else None
            tcg = raw_tcg.strip() if isinstance(raw_tcg, str) and raw_tcg.strip() else None

            full_key = doc_name.strip().lower()
            _merge_price_entry(results, full_key, usd, tcg)
            if "//" in doc_name:
                front_key = doc_name.split("//")[0].strip().lower()
                _merge_price_entry(results, front_key, usd, tcg)
        return results
    except (pymongo.errors.PyMongoError, RuntimeError):
        return {}


def enrich_cards_pricing(cards: list[dict]) -> dict[str, dict]:
    """Look up pricing metadata for all non-basic cards in `cards` missing a USD price."""
    if not cards:
        return {}

    missing: set[str] = set()
    for card in cards:
        if not isinstance(card, dict):
            continue
        name = str(card.get("name") or "").strip()
        if not name or parse_usd(card) is not None or _is_basic_land(card):
            continue
        missing.add(name)
        titled = _smart_title_case(name)
        if titled and titled != name:
            missing.add(titled)
        if "//" in name:
            front = name.split("//")[0].strip()
            if front:
                missing.add(front)

    if not missing:
        return {}
    return lookup_prices_by_name(tuple(sorted(missing)))


def card_unit_price(card: dict, price_map: dict | None = None) -> float | None:
    """Return the unit USD price for `card`, treating unpriced Basic Lands as $0.00."""
    if not isinstance(card, dict):
        return None

    direct = parse_usd(card)
    if direct is not None:
        return direct

    name = str(card.get("name") or "").strip().lower()
    if price_map and name:
        entry = price_map.get(name)
        if entry is None and "//" in name:
            entry = price_map.get(name.split("//")[0].strip())
        if isinstance(entry, dict):
            mapped = parse_usd(entry.get("usd"))
            if mapped is not None:
                return mapped

    if _is_basic_land(card):
        return 0.0

    raw_zero = card.get("usd_price")
    if isinstance(raw_zero, (int, float)) and not isinstance(raw_zero, bool) and raw_zero == 0:
        return 0.0
    if isinstance(raw_zero, str) and raw_zero.strip() in {"0", "0.0", "0.00"}:
        return 0.0

    return None


def deck_total_cost(cards: list[dict], price_map: dict | None = None) -> tuple[float, int]:
    """Return `(total_usd, priced_card_copies)` across all priced cards in `cards`."""
    if not cards:
        return 0.0, 0
    if price_map is None:
        price_map = enrich_cards_pricing(cards)

    total_usd = 0.0
    priced_copies = 0
    for card in cards:
        if not isinstance(card, dict):
            continue
        try:
            qty = int(card.get("qty", 1))
        except (ValueError, TypeError):
            qty = 1
        if qty <= 0:
            continue
        unit = card_unit_price(card, price_map)
        if unit is not None:
            total_usd += unit * qty
            priced_copies += qty

    return round(total_usd, 2), priced_copies


def format_usd(amount: float | None) -> str:
    """Format a USD float as `$X,XXX.XX`, or `—` when None."""
    return f"${amount:,.2f}" if amount is not None else "—"


def tcgplayer_deck_url(cards: list[dict]) -> str:
    """Build a TCGplayer Mass Entry URL pre-populated with all cards in `cards`."""
    entries = []
    for card in cards or []:
        if not isinstance(card, dict):
            continue
        raw_name = str(card.get("name") or "").strip()
        if not raw_name:
            continue
        front_name = raw_name.split("//")[0].strip()
        if not front_name:
            continue
        try:
            qty = int(card.get("qty", 1))
        except (ValueError, TypeError):
            qty = 1
        if qty > 0:
            entries.append(f"{qty} {front_name}")

    base = "https://www.tcgplayer.com/massentry?productline=Magic"
    if not entries:
        return base
    return f"{base}&c={urllib.parse.quote('||'.join(entries), safe='')}"


def card_tcgplayer_url(card: dict, price_map: dict | None = None) -> str:
    """Return a direct TCGplayer purchase/product link for `card`, or a search URL fallback."""
    if isinstance(card, dict):
        direct = card.get("tcgplayer_url")
        if isinstance(direct, str) and direct.strip():
            return direct.strip()

        uris = card.get("purchase_uris")
        if isinstance(uris, dict):
            tcg = uris.get("tcgplayer")
            if isinstance(tcg, str) and tcg.strip():
                return tcg.strip()

        raw_name = str(card.get("name") or "").strip()
        if price_map and raw_name:
            key = raw_name.lower()
            entry = price_map.get(key)
            if entry is None and "//" in key:
                entry = price_map.get(key.split("//")[0].strip())
            if isinstance(entry, dict):
                mapped_url = entry.get("tcgplayer")
                if isinstance(mapped_url, str) and mapped_url.strip():
                    return mapped_url.strip()

        if raw_name:
            return "https://www.tcgplayer.com/search/magic/product?q=" + urllib.parse.quote(raw_name, safe="")

    return "https://www.tcgplayer.com/search/magic/product"
