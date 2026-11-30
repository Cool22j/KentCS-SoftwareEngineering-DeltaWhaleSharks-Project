import argparse
import gzip
import json
import os
import sys
from contextlib import closing
from pathlib import Path
from urllib.request import Request, urlopen

import ijson
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne
from pymongo.errors import OperationFailure, ServerSelectionTimeoutError


BULK_URLS = {
    "oracle": "https://api.scryfall.com/bulk-data/oracle_cards",
    "default": "https://api.scryfall.com/bulk-data/default_cards",
}
BULK_URL = BULK_URLS["oracle"]
HEADERS = {
    "User-Agent": "DeltaWhaleSharks-CardImporter/1.0",
    "Accept": "application/json",
}
BATCH_SIZE = 1000
CARD_LIMIT = None

SKIPPED_LAYOUTS = frozenset({
    "art_series",
    "token",
    "double_faced_token",
    "emblem",
})

KEPT_FIELDS = (
    "id",
    "oracle_id",
    "name",
    "lang",
    "layout",
    "mana_cost",
    "cmc",
    "type_line",
    "oracle_text",
    "colors",
    "color_identity",
    "produced_mana",
    "keywords",
    "power",
    "toughness",
    "loyalty",
    "defense",
    "rarity",
    "set",
    "set_name",
    "collector_number",
    "released_at",
    "artist",
    "legalities",
    "image_uris",
    "card_faces",
    "prices",
    "purchase_uris",
    "edhrec_rank",
    "penny_rank",
)

IMAGE_URI_FIELDS = ("small", "normal", "large", "art_crop")
CARD_FACE_FIELDS = (
    "name",
    "mana_cost",
    "type_line",
    "oracle_text",
    "colors",
    "power",
    "toughness",
    "loyalty",
    "defense",
    "image_uris",
)
PURCHASE_URI_FIELDS = ("tcgplayer", "cardkingdom", "cardmarket")


def open_download(url):
    return urlopen(Request(url, headers=HEADERS), timeout=120)


def _trim_subdict(mapping, allowed_keys):
    if not isinstance(mapping, dict):
        return None
    trimmed = {k: mapping[k] for k in allowed_keys if mapping.get(k) is not None}
    return trimmed or None


def project_card(card):
    """Project a raw Scryfall card document down to the fields Card Shark uses."""
    doc = {}
    for field in KEPT_FIELDS:
        if field not in card or card[field] is None:
            continue
        value = card[field]
        if field == "image_uris":
            trimmed = _trim_subdict(value, IMAGE_URI_FIELDS)
            if trimmed:
                doc["image_uris"] = trimmed
        elif field == "purchase_uris":
            trimmed = _trim_subdict(value, PURCHASE_URI_FIELDS)
            if trimmed:
                doc["purchase_uris"] = trimmed
        elif field == "prices":
            if isinstance(value, dict):
                trimmed_prices = {k: v for k, v in value.items() if v is not None}
                if trimmed_prices:
                    doc["prices"] = trimmed_prices
        elif field == "card_faces":
            if isinstance(value, list):
                faces = []
                for face in value:
                    if not isinstance(face, dict):
                        continue
                    projected_face = {}
                    for face_field in CARD_FACE_FIELDS:
                        if face_field not in face or face[face_field] is None:
                            continue
                        if face_field == "image_uris":
                            face_imgs = _trim_subdict(face["image_uris"], IMAGE_URI_FIELDS)
                            if face_imgs:
                                projected_face["image_uris"] = face_imgs
                        else:
                            projected_face[face_field] = face[face_field]
                    if projected_face:
                        faces.append(projected_face)
                if faces:
                    doc["card_faces"] = faces
        else:
            doc[field] = value
    return doc


def ensure_indexes(collection):
    """Ensure indexes needed by card search, deck generation, and pricing lookups."""
    collection.create_index("id", unique=True)
    collection.create_index([("lang", 1), ("name", 1)])
    collection.create_index([("lang", 1), ("color_identity", 1)])
    collection.create_index([("lang", 1), ("edhrec_rank", 1)])


def read_bulk_cards(metadata):
    """Stream current gzipped JSON Lines or the legacy JSON array export."""
    if metadata.get("jsonl_download_uri"):
        with open_download(metadata["jsonl_download_uri"]) as response:
            with gzip.GzipFile(fileobj=response) as decompressed:
                for line in decompressed:
                    if line.strip():
                        yield json.loads(line)
    elif metadata.get("download_uri"):
        with open_download(metadata["download_uri"]) as response:
            yield from ijson.items(response, "item", use_float=True)
    else:
        raise ValueError("Scryfall bulk metadata has no supported download URL.")


def import_cards(collection, cards, batch_size=BATCH_SIZE, limit=CARD_LIMIT):
    """Upsert projected English playable cards, or an explicit limited sample."""
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    if limit is not None and limit < 1:
        raise ValueError("limit must be positive")
    pending = []
    imported = 0
    for card in cards:
        if card.get("lang") != "en":
            continue
        if card.get("layout") in SKIPPED_LAYOUTS:
            continue
        if not card.get("id") or not card.get("name"):
            continue
        doc = project_card(card)
        pending.append(UpdateOne({"id": doc["id"]}, {"$set": doc}, upsert=True))
        if len(pending) >= batch_size:
            collection.bulk_write(pending, ordered=False)
            imported += len(pending)
            pending.clear()
            print(f"Imported {imported:,} English cards...", flush=True)
        if limit is not None and imported + len(pending) >= limit:
            break
    if pending:
        collection.bulk_write(pending, ordered=False)
        imported += len(pending)
    return imported


def main():
    parser = argparse.ArgumentParser(description="Import the complete English Scryfall card catalog.")
    parser.add_argument(
        "--source",
        choices=["oracle", "default"],
        default="oracle",
        help="Scryfall bulk export to import ('oracle' = 1 canonical entry per unique card; 'default' = all printings).",
    )
    parser.add_argument("--limit", type=int, default=None, help="Optional sample size; omit for the full catalog.")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if os.getenv("MONGODB_URI"):
        print("Using MONGODB_URI from the process environment; it takes precedence over .env.", flush=True)
    load_dotenv(Path(__file__).with_name(".env"))
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise RuntimeError("MONGODB_URI is not set. Add it to your .env file.")

    bulk_url = BULK_URLS[args.source]
    with MongoClient(uri, serverSelectionTimeoutMS=10000) as client:
        print("Connecting to MongoDB...", flush=True)
        client.admin.command("ping")
        print("MongoDB connected. Preparing cards collection...", flush=True)
        collection = client["Magic_Cards"]["Cards"]
        ensure_indexes(collection)
        with open_download(bulk_url) as response:
            metadata = json.load(response)
        print(
            f"Downloading Scryfall '{args.source}' data updated {metadata['updated_at']}...",
            flush=True,
        )
        with closing(read_bulk_cards(metadata)) as cards:
            count = import_cards(collection, cards, limit=args.limit)
        if args.limit is None:
            deleted = collection.delete_many({"id": {"$regex": "^starter-"}})
            if deleted.deleted_count:
                print(
                    f"Removed {deleted.deleted_count:,} legacy starter-* placeholder records.",
                    flush=True,
                )
        print(f"Done: imported {count:,} English cards into {collection.full_name}.")


if __name__ == "__main__":
    main()
    
