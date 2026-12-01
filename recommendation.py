"""LangChain pipeline for building MTG decks via JSON MongoDB queries."""

from datetime import datetime
from itertools import zip_longest
import json
import os
import re
from dotenv import load_dotenv
from langchain_core.runnables import RunnableLambda
import pymongo

from database import get_cards_collection, get_database
from rocky import ask_rocky_json, get_model

load_dotenv()

FORMATS = {"standard", "modern", "commander", "pioneer", "legacy", "vintage", "pauper"}
BASIC_LANDS = {"W": "Plains", "U": "Island", "B": "Swamp", "R": "Mountain", "G": "Forest"}

CARD_FIELDS = {
    "_id": 0,
    "id": 1,
    "name": 1,
    "mana_cost": 1,
    "cmc": 1,
    "type_line": 1,
    "oracle_text": 1,
    "color_identity": 1,
    "image_uris": 1,
    "card_faces": 1,
    "legalities": 1,
    "edhrec_rank": 1,
    "penny_rank": 1,
    "produced_mana": 1,
    "prices": 1,
    "purchase_uris": 1,
}

ALLOWED_FIELDS = {
    "name", "oracle_text", "type_line", "cmc", "color_identity", "colors",
    "mana_cost", "keywords", "power", "toughness", "loyalty", "rarity",
    "edhrec_rank", "penny_rank",
    "card_faces.oracle_text", "card_faces.type_line",
}
ALLOWED_OPERATORS = {
    "$and", "$or", "$not", "$nor", "$in", "$nin", "$all", "$elemMatch",
    "$eq", "$ne", "$lt", "$lte", "$gt", "$gte", "$regex", "$options", "$exists",
}
FORBIDDEN_OPERATORS = {"$where", "$function", "$accumulator", "$expr"}


def normalize_colors(colors):
    """Normalize color strings like 'blue-black', 'Dimir', or 'U, B' into ['B', 'U']."""
    aliases = {
        "white": "W", "blue": "U", "black": "B", "red": "R", "green": "G", "colorless": "",
        "azorius": "WU", "dimir": "UB", "rakdos": "BR", "gruul": "RG", "selesnya": "GW",
        "orzhov": "WB", "izzet": "UR", "golgari": "BG", "boros": "RW", "simic": "GU",
        "esper": "WUB", "grixis": "UBR", "jund": "BRG", "naya": "RGW", "bant": "GWU",
        "abzan": "WBG", "jeskai": "URW", "sultai": "BGU", "mardu": "RWB", "temur": "GUR",
        "wubrg": "WUBRG", "five-color": "WUBRG", "5c": "WUBRG",
    }
    tokens = re.split(r"[, /-]+", colors.lower()) if isinstance(colors, str) else (colors or [])
    result = set()
    for token in tokens:
        if not isinstance(token, str):
            raise ValueError("Colors must be names or W, U, B, R, G.")
        if token.lower() in {"and", "", "c"}:
            continue
        mapped = aliases.get(token.lower(), token.upper())
        if any(c not in "WUBRG" for c in mapped):
            raise ValueError("Use color names or W, U, B, R, G.")
        result.update(mapped)
    return sorted(result)


def validate_filter(mongo_filter, depth=0, in_operator=False):
    """Ensure the LLM's MongoDB filter contains no unsafe operators and strip unknown fields."""
    if depth > 6 or not isinstance(mongo_filter, dict) or not mongo_filter:
        raise ValueError("Invalid MongoDB filter from LLM.")
    cleaned = {}
    for key, val in mongo_filter.items():
        if key in FORBIDDEN_OPERATORS:
            raise ValueError(f"Unsupported MongoDB field or operator: {key}")
        allowed = (ALLOWED_OPERATORS - {"$and", "$or", "$nor"}) if in_operator else (ALLOWED_FIELDS | {"$and", "$or", "$nor"})
        if key not in allowed:
            if key.startswith("$"):
                raise ValueError(f"Unsupported MongoDB field or operator: {key}")
            continue
        if key in {"$and", "$or", "$nor"}:
            if not isinstance(val, list) or not val:
                raise ValueError(f"{key} requires a non-empty list.")
            sub_items = [validate_filter(item, depth + 1) for item in val if isinstance(item, dict)]
            if sub_items:
                cleaned[key] = sub_items
        elif isinstance(val, dict):
            cleaned[key] = validate_filter(val, depth + 1, in_operator=True)
        elif isinstance(val, list):
            if key not in {"$in", "$nin", "$all", "color_identity", "colors", "keywords"}:
                raise ValueError(f"Unexpected list for {key}.")
            cleaned[key] = val
        elif isinstance(val, (str, int, float)) and not isinstance(val, bool):
            cleaned[key] = val
        elif isinstance(val, bool) and key == "$exists":
            cleaned[key] = val
        else:
            raise ValueError(f"Invalid filter value for {key}.")
    return cleaned


def build_base_filter(deck_format, colors):
    """Enforce English cards, playable layouts, format legality, and color identity in Python."""
    legality = {"$in": ["legal", "restricted"]} if deck_format == "vintage" else "legal"
    base = {
        "lang": "en",
        "layout": {"$nin": ["art_series", "token", "double_faced_token", "emblem", "scheme", "plane", "phenomenon", "vanguard"]},
        f"legalities.{deck_format}": legality,
    }
    if colors is not None:
        base["color_identity"] = {"$not": {"$elemMatch": {"$nin": colors}}}
        if colors and deck_format != "commander":
            base["colors"] = {"$in": colors}
    return base

def get_legal_lands(deck_format, colors):
    """Retrieve unique legal lands that can help fix the deck's mana."""

    legality = (
        {"$in": ["legal", "restricted"]}
        if deck_format == "vintage"
        else "legal"
    )

    query = {
        "lang": "en",
        "type_line": {"$regex": r"\bLand\b"},
        f"legalities.{deck_format}": legality,
    }

    collection = get_cards_collection()
    cursor = collection.find(query, CARD_FIELDS).limit(1000)

    unique_lands = {}

    for land in cursor:
        if "Basic" in land.get("type_line", ""):
            continue

        identity = set(land.get("color_identity", []))

        if not identity.issubset(set(colors)):
            continue

        produced = set(land.get("produced_mana", []))

        if not produced.intersection(set(colors)):
            continue

        # Only keep one database entry per card name.
        name = land.get("name")

        if name and name not in unique_lands:
            unique_lands[name] = land

    return list(unique_lands.values())

def select_mana_base(lands, colors, pip_weights, lands_needed, deck_format):
    """Select a balanced combination of nonbasic and basic lands"""

    if not colors:
        return [{"name": "Wastes", "qty": lands_needed, "role": "land"}]

    color_count = len(colors)

    nonbasic_percentages = {
        2:0.45,
        3:0.55,
        4:0.65,
        5:0.75
    }

    nonbasic_target = round(lands_needed * nonbasic_percentages.get(color_count, 0.45))

    #rate lands based on how well they cover the decks most needed colors
    def land_score(land):
        produced = set(land.get("produced_mana", []))
        score = sum(pip_weights.get(color, 0) for color in produced)

        oracle = (land.get("oracle_text") or "").lower()

        #prefer lands that don't auto enter tapped.
        if "enters the battlefield tapped" in oracle:
            score *= 0.65

        return score

    ranked_lands = sorted(lands, key=land_score, reverse=True)

    selected = []
    remaining = nonbasic_target
    max_copies = 1 if deck_format == "commander" else 4

    seen_lands = set()

    for land in ranked_lands:
        if remaining <= 0:
            break

        name = land["name"]

        #dont select the same card twice as seperate entries
        if name in seen_lands:
            continue

        seen_lands.add(name)

        qty = min(max_copies, remaining)

        selected.append({
            "name": name,
            "qty": qty,
            "role": "Mana fixing"
        })

        remaining -= qty

    #fill remaining slots with basic lands
    basic_weights = {BASIC_LANDS[color]: pip_weights.get(color, 1) for color in colors}

    total_weight = sum(basic_weights.values()) or len(basic_weights)

    basic_slots = lands_needed - sum(land["qty"] for land in selected)

    allocated = 0

    for i, (name, weight) in enumerate(basic_weights.items()):
        if i == len(basic_weights) - 1:
            qty = basic_slots - allocated
        else:
            qty = round(basic_slots * weight / total_weight)
            allocated += qty
        if qty > 0:
            selected.append({"name": name, "qty": qty, "role": "Basic Land"})

    return selected

def _popularity_rank(card):
    """Return a combined popularity rank using edhrec_rank and penny_rank (lower = more popular)."""
    ranks = [
        r for r in (card.get("edhrec_rank"), card.get("penny_rank"))
        if isinstance(r, (int, float)) and not isinstance(r, bool) and r > 0
    ]
    return min(ranks) if ranks else 999999


def run_mongo_query(mongo_filter, base_filter, limit=35):
    """Run a validated MongoDB filter across the full catalog, sorted by popularity."""
    safe_filter = validate_filter(mongo_filter)
    combined = {"$and": [base_filter, safe_filter]} if safe_filter else base_filter
    collection = get_cards_collection()

    # Query ranked cards first sorted by edhrec_rank ascending across the entire 35k+ catalog
    ranked_filter = {"$and": [combined, {"edhrec_rank": {"$gt": 0}}]}
    docs = list(
        collection
        .find(ranked_filter, CARD_FIELDS)
        .sort("edhrec_rank", 1)
        .limit(limit * 4)
    )
    if len(docs) < limit:
        docs.extend(
            collection
            .find(combined, CARD_FIELDS)
            .limit(limit * 3)
        )

    unique = {}
    for card in docs:
        name = card.get("name")
        if not name or "Basic" in card.get("type_line", ""):
            continue
        if name not in unique:
            unique[name] = card
        else:
            new_rank = _popularity_rank(card)
            cur_rank = _popularity_rank(unique[name])
            if new_rank < cur_rank:
                unique[name] = card
            elif new_rank == cur_rank:
                if (card.get("prices") or {}).get("usd") and not (unique[name].get("prices") or {}).get("usd"):
                    unique[name] = card
    ranked_cards = sorted(unique.values(), key=_popularity_rank)
    return ranked_cards[:limit]


# ---------------------------------------------------------------------------
# LangChain Pipeline Steps
# ---------------------------------------------------------------------------

def _infer_colors_from_prompt(text):
    """Infer MTG colors from color names, guild/shard aliases, or color-pie mechanics in the prompt."""
    lower = text.lower()
    explicit = []
    for word in re.findall(r"[a-z0-9-]+", lower):
        if word in {
            "white", "blue", "black", "red", "green", "colorless",
            "azorius", "dimir", "rakdos", "gruul", "selesnya",
            "orzhov", "izzet", "golgari", "boros", "simic",
            "esper", "grixis", "jund", "naya", "bant",
            "abzan", "jeskai", "sultai", "mardu", "temur", "wubrg", "5c",
        }:
            explicit.append(word)
    if explicit:
        return normalize_colors(" ".join(explicit))

    color_keywords = {
        "W": ("lifegain", "gain life", "angel", "soldier", "cat", "vigilance", "indestructible", "exile target", "tax", "stax"),
        "U": ("counterspell", "counter target", "draw", "blink", "flicker", "return", "flying", "wizard", "merfolk", "mill", "bounce", "control", "hate", "annoy", "frustrate", "lock", "unfun"),
        "B": ("sacrifice", "dies", "graveyard", "destroy", "discard", "zombie", "vampire", "demon", "deathtouch", "reanimate", "lose life", "hate", "annoy", "punish", "miserable", "cruel", "suffering", "toxic"),
        "R": ("burn", "damage", "steal", "gain control", "threaten", "haste", "goblin", "dragon", "prowess", "treasure", "aggro"),
        "G": ("ramp", "mana", "land", "forest", "elf", "elves", "trample", "dinosaur", "hydra", "beast", "+1/+1 counter", "fight"),
    }
    scores = {c: sum(1 for kw in kws if kw in lower) for c, kws in color_keywords.items()}
    matched = [c for c, score in sorted(scores.items(), key=lambda x: -x[1]) if score > 0][:2]
    return sorted(matched) if matched else ["U", "B"]


def _plan_searches(state):
    """Step 1: Break the user's request into colors and 2 distinct search sub-goals."""
    if state.get("progress"):
        state["progress"]("Breaking strategy into search steps…")

    colors = state["colors"] if state["colors"] is not None else _infer_colors_from_prompt(state["question"])
    lower_q = state["question"].lower()

    parts = [
        p.strip()
        for p in re.split(r"\b(?:and then|and also|while also|and|with|plus|then)\b|[,;]", state["question"], flags=re.IGNORECASE)
        if len(p.strip()) >= 6
    ]
    if len(parts) >= 2:
        searches = [parts[0], " and ".join(parts[1:3])]
    elif any(w in lower_q for w in ("hate", "annoy", "miserable", "frustrate", "punish", "unfun", "rage")):
        searches = [
            "counter target spell or return target permanent to hand",
            "target opponent discards a card or sacrifices a creature or loses life",
        ]
    else:
        searches = [
            f"core engine cards for: {state['question']}",
            f"synergy and payoff cards for: {state['question']}",
        ]

    searches = searches[:2]
    feedback = (state.get("feedback") or "").strip()
    if feedback:
        # Add a third search aimed squarely at the weaknesses Rocky called out
        searches.append(f"cards that fix these deck weaknesses: {feedback[:300]}")

    return {
        **state,
        "colors": colors,
        "strategy_summary": state["question"],
        "searches": searches,
    }


def _generate_and_run_single_search(goal, deck_format, colors, base_filter, model, headers):
    """Reusable sub-chain: LLM outputs {"query": ..., "output": <Mongo filter>} -> run in MongoDB."""
    prompt = (
        f"Search goal: {goal}\n"
        "Return ONLY JSON with a 1-sentence 'query' and a MongoDB regex 'output' on oracle_text using 2-3 short MTG rules phrases separated by |:\n"
        '{"query": "Searching for cards that ...", "output": {"oracle_text": {"$regex": "phrase1|phrase2", "$options": "i"}}}'
    )
    parsed = ask_rocky_json(prompt, model, headers, max_completion_tokens=6144)
    mongo_query = parsed["output"]
    try:
        cards = run_mongo_query(mongo_query, base_filter, limit=30)
        # If the LLM combined multiple fields and got too few matches, retry with just oracle_text
        if len(cards) < 5 and isinstance(mongo_query, dict) and "oracle_text" in mongo_query and len(mongo_query) > 1:
            cards = run_mongo_query({"oracle_text": mongo_query["oracle_text"]}, base_filter, limit=30)
        # If a long multi-word regex phrase still matched fewer than 5 cards, broaden it to key MTG terms
        if len(cards) < 5 and isinstance(mongo_query, dict):
            raw_regex = (mongo_query.get("oracle_text") or {}).get("$regex", "") if isinstance(mongo_query.get("oracle_text"), dict) else ""
            words = [w for w in re.findall(r"[a-zA-Z]{4,}", raw_regex.lower()) if w not in {"this", "that", "your", "with", "from", "into", "when", "whenever", "creature", "creatures", "target", "card", "cards", "battlefield"}]
            if words:
                broad_query = {"oracle_text": {"$regex": "|".join(dict.fromkeys(words[:5])), "$options": "i"}}
                cards = run_mongo_query(broad_query, base_filter, limit=30)
    except ValueError:
        cards = []
    return {"log": parsed["query"], "query": mongo_query, "cards": cards}


def _execute_searches(state):
    """Step 2: Run the query generator chain for each search goal and interleave results."""
    base_filter = build_base_filter(state["format"], state["colors"])
    search_batches = []
    search_logs = []

    single_search_chain = RunnableLambda(
        lambda goal: _generate_and_run_single_search(
            goal, state["format"], state["colors"], base_filter, state["model"], state["headers"]
        )
    )

    for goal in state["searches"]:
        if state.get("progress"):
            state["progress"](f"Searching database for: {goal}")
        try:
            result = single_search_chain.invoke(goal)
            search_logs.append(result["log"])
            if result["cards"]:
                search_batches.append(result["cards"])
        except (ValueError, RuntimeError):
            continue

    # Interleave results across all searches so every requested theme gets equal representation
    combined_cards = {}
    for group in zip_longest(*search_batches):
        for card in group:
            if card and card["name"] not in combined_cards:
                combined_cards[card["name"]] = card

    # When improving an existing deck, interleave its current nonland cards with newly searched cards
    # so Rocky sees both what worked before and fresh cards that address the critique.
    previous_names = [
        c["name"] for c in (state.get("previous_cards") or [])
        if isinstance(c, dict) and c.get("name") and c.get("role") != "land"
        and c["name"] not in BASIC_LANDS.values()
    ][:10]
    if previous_names:
        prev_docs = []
        seen_prev = set()
        for card in get_cards_collection().find(
            {"$and": [base_filter, {"name": {"$in": previous_names}}]}, CARD_FIELDS
        ):
            name = card.get("name")
            if name and name not in seen_prev:
                seen_prev.add(name)
                prev_docs.append(card)
        if prev_docs:
            new_only = [c for name, c in combined_cards.items() if name not in seen_prev]
            interleaved = {}
            for group in zip_longest(new_only, prev_docs):
                for card in group:
                    if card and card["name"] not in interleaved:
                        interleaved[card["name"]] = card
            combined_cards = interleaved

    # Fallback: if regex searches returned fewer cards than needed, pull additional popular legal cards in color
    target_nonlands = 62 if state["format"] == "commander" else 9
    if len(combined_cards) < target_nonlands:
        fallback_cursor = (
            get_cards_collection()
            .find({"$and": [base_filter, {"edhrec_rank": {"$gt": 0}}]}, CARD_FIELDS)
            .sort("edhrec_rank", 1)
            .limit(200)
        )
        fallback_pool = []
        for card in fallback_cursor:
            name = card.get("name")
            if name and "Basic" not in card.get("type_line", "") and name not in combined_cards:
                fallback_pool.append(card)
        for card in sorted(fallback_pool, key=_popularity_rank):
            if card["name"] not in combined_cards:
                combined_cards[card["name"]] = card
                if len(combined_cards) >= max(target_nonlands, 40):
                    break

    if not combined_cards:
        raise ValueError("No matching cards found in the database for this format and color combination.")

    return {
        **state,
        "base_filter": base_filter,
        "search_logs": search_logs,
        "candidates": list(combined_cards.values()),
    }


def _infer_card_role(card):
    """Derive a concise deck role label from a card's oracle text and type line."""
    text = (card.get("oracle_text") or "").lower()
    front_type = card.get("type_line", "Spell").split("//")[0].split("—")[0].strip() or "Spell"
    if "gain" in text and "life" in text:
        return "Lifegain synergy"
    if "lose" in text and "life" in text:
        return "Life drain"
    if "deals" in text and "damage" in text:
        return "Direct damage"
    if "counter target" in text:
        return "Counterspell"
    if "destroy target" in text or "exile target" in text:
        return "Removal"
    if "search your library for a" in text and "land" in text or "add {" in text:
        return "Mana acceleration"
    if "draw a card" in text or "draw two" in text or "draw cards" in text:
        return "Card advantage"
    if "sacrifice a" in text:
        return "Sacrifice synergy"
    if "enters" in text:
        return "Enter trigger"
    return f"{front_type} synergy"


def _select_cards_with_llm(state):
    """Step 3: Pass combined search results to the LLM to choose deck cards, quantities, and land count."""
    if state.get("progress"):
        state["progress"]("Selecting cards and assembling the deck…")

    is_commander = state["format"] == "commander"
    max_copies = 1 if is_commander else 4
    default_lands = 37 if is_commander else 23

    feedback = (state.get("feedback") or "").strip()
    previous_names = [
        c["name"] for c in (state.get("previous_cards") or [])
        if isinstance(c, dict) and c.get("name") and c.get("role") != "land"
    ]
    pool_limit = (22 if is_commander else 16) + (8 if feedback else 0)

    feedback_block = ""
    if feedback:
        feedback_block = (
            "You are IMPROVING a previous version of this deck.\n"
            f"Previous deck's cards: {', '.join(previous_names[:20]) or 'none'}\n"
            f"Your own critique of the previous version (fix every issue it raises, "
            f"including mana base / land_count, finishers, and resilience):\n{feedback[:1200]}\n"
            "Keep the previous cards that are strong, replace the weak ones with better Candidates, "
            "and set land_count to what the critique recommends (20-26 for 60-card decks).\n\n"
        )
    candidate_lines = [
        f"- {c['name']} ({c.get('mana_cost', '')}, {c.get('type_line', '').split('—')[0].strip()}): {(c.get('oracle_text') or '').replace(chr(10), ' ')[:55]}"
        for c in state["candidates"][:pool_limit]
    ]

    commander_rule = (
        "Pick 1 legendary creature commander first, then pick the best fitting cards (qty 1)."
        if is_commander
        else f"Pick the 10 best fitting cards from Candidates using qty 3 or {max_copies} for each card."
    )

    lessons = get_recent_lessons(state["format"], state["colors"], limit=3)
    lessons_block = ""
    if lessons:
        lessons_block = (
            "Past deckbuilding lessons learned from earlier critiques (avoid repeating these mistakes):\n"
            + "\n".join(f"- {lesson}" for lesson in lessons)
            + "\n\n"
        )

    prompt = (
        f"Request ({state['format']}): {state['question']}\n"
        "Candidates (ordered by popularity):\n"
        + "\n".join(candidate_lines)
        + "\n\n"
        + lessons_block
        + feedback_block
        + f"{commander_rule} "
        "Do not count total deck size; Python fills remaining slots and lands automatically.\n"
        "Return ONLY JSON:\n"
        f'{{"query": "1-2 sentence explanation of how the deck works", "output": {{"land_count": {default_lands}, "cards": [{{"name": "Exact Name from Candidates", "qty": {max_copies}, "role": "2-4 word role"}}]}}}}\n'
    )

    response = ask_rocky_json(prompt, state["model"], state["headers"], max_completion_tokens=6144)
    output = response["output"] if isinstance(response["output"], dict) else {}
    return {
        **state,
        "strategy_explanation": response["query"],
        "requested_land_count": output.get("land_count"),
        "raw_selections": output.get("cards", []),
    }


def _card_rules_fields(card):
    """Extract mana_cost, type_line, and oracle_text (with DFC face fallback) for downstream display/critique."""
    faces = card.get("card_faces") if isinstance(card.get("card_faces"), list) else []
    mana_cost = card.get("mana_cost") or (
        faces[0].get("mana_cost", "") if faces and isinstance(faces[0], dict) else ""
    )
    oracle_text = card.get("oracle_text") or " // ".join(
        f.get("oracle_text", "") for f in faces if isinstance(f, dict) and f.get("oracle_text")
    )
    return {
        "mana_cost": mana_cost or "",
        "type_line": card.get("type_line", "") or "",
        "oracle_text": oracle_text or "",
    }


def _cleanup_and_add_lands(state):
    """Step 4: Verify selected card names, respect chosen quantities, and fill Basic Lands by mana symbols."""
    is_commander = state["format"] == "commander"
    deck_size = 100 if is_commander else 60
    default_lands = 37 if is_commander else 24
    max_copies = 1 if is_commander else 4

    raw_lands = state.get("requested_land_count")
    try:
        target_lands = int(raw_lands)
        if is_commander:
            target_lands = max(30, min(45, target_lands))
        else:
            target_lands = max(16, min(30, target_lands))
    except (ValueError, TypeError):
        target_lands = default_lands

    target_spells = deck_size - target_lands
    by_name = {}
    for c in state["candidates"]:
        full_lower = c["name"].lower()
        by_name[full_lower] = c
        if "//" in full_lower:
            for face in full_lower.split("//"):
                face_key = face.strip()
                if face_key and face_key not in by_name:
                    by_name[face_key] = c

    cleaned = []
    seen = set()
    current_spells = 0

    for item in state.get("raw_selections", []):
        if not isinstance(item, dict):
            continue
        raw_name = str(item.get("name", "")).strip()
        card = by_name.get(raw_name.lower())
        if not card or card["name"] in seen:
            continue
        try:
            qty = int(item.get("qty", 1))
        except (ValueError, TypeError):
            qty = 1
        is_land = "Land" in card.get("type_line", "")
        remaining_slots = (deck_size - sum(c["qty"] for c in cleaned)) if is_land else (target_spells - current_spells)
        qty = max(1, min(qty, max_copies, remaining_slots))
        if qty <= 0 or remaining_slots <= 0:
            continue
        rank = _popularity_rank(card)
        cleaned.append({
            "name": card["name"],
            "qty": qty,
            "role": str(item.get("role", "land" if is_land else "spell")),
            "popularity_rank": rank if rank < 999999 else None,
            **_card_rules_fields(card),
            "image_uris": card.get("image_uris"),
            "card_faces": card.get("card_faces"),
            "usd_price": (card.get("prices") or {}).get("usd"),
            "tcgplayer_url": (card.get("purchase_uris") or {}).get("tcgplayer"),
        })
        seen.add(card["name"])
        if not is_land:
            current_spells += qty
        if current_spells >= target_spells:
            break

    # Top up from remaining retrieved candidates only if the deck needs more nonland cards
    for card in state["candidates"]:
        if current_spells >= target_spells:
            break
        if "Land" in card.get("type_line", "") or card["name"] in seen:
            continue
        qty = min(max_copies, target_spells - current_spells)
        rank = _popularity_rank(card)
        cleaned.append({
            "name": card["name"],
            "qty": qty,
            "role": _infer_card_role(card),
            "popularity_rank": rank if rank < 999999 else None,
            **_card_rules_fields(card),
            "image_uris": card.get("image_uris"),
            "card_faces": card.get("card_faces"),
            "usd_price": (card.get("prices") or {}).get("usd"),
            "tcgplayer_url": (card.get("purchase_uris") or {}).get("tcgplayer"),
        })
        seen.add(card["name"])
        current_spells += qty

    #calulate colored mana requirements from selected spells
    colors = state["colors"]
    pip_weights = {color: 1 for color in colors}

    for entry in cleaned:
        card_doc = by_name.get(entry["name"].lower(), {})
        mana_cost = card_doc.get("mana_cost", "")

        for color in colors:
            pip_weights[color] += mana_cost.count(color) * entry["qty"]

    #calculate remaining lang slots
    lands_needed = max(0, deck_size - sum(c["qty"] for c in cleaned))

    if len(colors) > 1:
        #retrieve and select a multicolor mana base.
        available_lands = get_legal_lands(state["format"], colors)

        mana_base = select_mana_base(available_lands, colors, pip_weights, lands_needed, state["format"])
        cleaned.extend(mana_base)

    else:
        #preserve basic land allocation for mono color decks
        land_name = BASIC_LANDS.get(colors[0], "Wastes") if colors else "Wastes"
        cleaned.append({"name": land_name, "qty": lands_needed, "role": "Basic Land"})



    return {
        "strategy": state.get("strategy_explanation") or state.get("strategy_summary") or state["question"],
        "search_logs": state.get("search_logs", []),
        "cards": cleaned,
        "format": state["format"],
        "colors": colors,
        "total_cards": sum(c["qty"] for c in cleaned),
        "tags": []
    }


def save_deck_lesson(deck_format, colors, critique_text):
    """Persist a concise deckbuilding lesson from a Rocky critique so future builds improve."""
    cleaned = " ".join((critique_text or "").split()).strip()
    if len(cleaned) < 25:
        return
    lower_cleaned = cleaned.lower()
    if any(
        bad in lower_cleaned
        for bad in (
            "fake card",
            "not a real card",
            "does not exist",
            "doesn't exist",
            "made-up card",
            "cannot be used in the game",
        )
    ):
        return
    try:
        norm_colors = normalize_colors(colors) if colors else []
    except ValueError:
        norm_colors = []

    lesson_text = cleaned[:320].rsplit(" ", 1)[0] + ("…" if len(cleaned) > 320 else "")
    try:
        get_database()["deck_lessons"].insert_one({
            "format": str(deck_format or "modern").lower(),
            "colors": norm_colors,
            "lesson": lesson_text,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        })
    except (pymongo.errors.PyMongoError, RuntimeError):
        pass


def get_recent_lessons(deck_format, colors=None, limit=3):
    """Fetch the most recent saved deckbuilding lessons for this format and color identity."""
    try:
        query = {"format": str(deck_format or "modern").lower()}
        if colors:
            query["colors"] = {"$in": list(colors)}
        docs = (
            get_database()["deck_lessons"]
            .find(query, {"_id": 0, "lesson": 1})
            .sort("created_at", -1)
            .limit(limit)
        )
        return [d["lesson"] for d in docs if d.get("lesson")]
    except (pymongo.errors.PyMongoError, RuntimeError):
        return []


def get_recommendations(question, format="modern", colors=None, progress=None, feedback=None, previous_cards=None):
    """Run the LangChain deck-building chain and return a finished deck."""
    if not isinstance(question, str) or len(question.strip()) < 3:
        raise ValueError("Please describe the deck strategy you want to build.")
    if not isinstance(format, str) or format.lower() not in FORMATS:
        raise ValueError(f"Unsupported format: {format}")

    api_key = os.getenv("ROCKY_API_KEY")
    if not api_key:
        raise RuntimeError("ROCKY_API_KEY is not set in your .env file.")

    headers = {"Authorization": f"Bearer {api_key}"}
    model = get_model(headers)
    explicit_colors = normalize_colors(colors) if (colors is not None and str(colors).strip() != "") else None

    chain = (
        RunnableLambda(_plan_searches)
        | RunnableLambda(_execute_searches)
        | RunnableLambda(_select_cards_with_llm)
        | RunnableLambda(_cleanup_and_add_lands)
    )

    return chain.invoke({
        "question": question.strip(),
        "format": format.lower(),
        "colors": explicit_colors,
        "model": model,
        "headers": headers,
        "progress": progress,
        "feedback": feedback,
        "previous_cards": previous_cards or [],
    })
