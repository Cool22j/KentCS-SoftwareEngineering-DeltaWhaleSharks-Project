import unittest
from unittest.mock import MagicMock, patch

import database as db
import search


class _FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, *args, **kwargs):
        return self

    def skip(self, n):
        self._docs = self._docs[n:]
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    def __iter__(self):
        return iter(self._docs)


class TestBuildCardSearchQuery(unittest.TestCase):
    def test_default_query_only_filters_english(self):
        self.assertEqual(db.build_card_search_query(), {"lang": "en"})

    def test_all_types_is_ignored(self):
        self.assertEqual(db.build_card_search_query(card_type="All Types"), {"lang": "en"})

    def test_colors_any_all_exact_within_and_colorless(self):
        q_any = db.build_card_search_query(colors=["u", "r"], color_mode="any")
        self.assertEqual(
            q_any,
            {"$and": [{"lang": "en"}, {"color_identity": {"$in": ["U", "R"]}}]},
        )

        q_any_c = db.build_card_search_query(colors=["U", "C"], color_mode="any")
        self.assertEqual(
            q_any_c,
            {
                "$and": [
                    {"lang": "en"},
                    {"$or": [{"color_identity": {"$in": ["U"]}}, {"color_identity": {"$size": 0}}]},
                ]
            },
        )

        q_all = db.build_card_search_query(colors=["W", "B"], color_mode="all")
        self.assertEqual(
            q_all,
            {"$and": [{"lang": "en"}, {"color_identity": {"$all": ["W", "B"]}}]},
        )

        q_exact = db.build_card_search_query(colors=["U", "B"], color_mode="exact")
        self.assertEqual(
            q_exact,
            {
                "$and": [
                    {"lang": "en"},
                    {"$and": [{"color_identity": {"$all": ["U", "B"]}}, {"color_identity": {"$size": 2}}]},
                ]
            },
        )

        q_within = db.build_card_search_query(colors=["G", "W"], color_mode="within")
        self.assertEqual(
            q_within,
            {"$and": [{"lang": "en"}, {"color_identity": {"$not": {"$elemMatch": {"$nin": ["G", "W"]}}}}]},
        )

        q_colorless_exact = db.build_card_search_query(colors=["C"], color_mode="exact")
        self.assertEqual(
            q_colorless_exact,
            {"$and": [{"lang": "en"}, {"color_identity": {"$size": 0}}]},
        )

    def test_legality_rarity_cmc_and_oracle_combined(self):
        q = db.build_card_search_query(
            name="Bolt",
            card_type="Instant",
            oracle_text="3 damage",
            legality="Vintage",
            rarities=["Common", "Rare", "common"],
            cmc_min=1,
            cmc_max=2,
        )
        self.assertIn("$and", q)
        clauses = q["$and"]
        self.assertIn({"lang": "en"}, clauses)
        self.assertIn({"legalities.vintage": {"$in": ["legal", "restricted"]}}, clauses)
        self.assertIn({"rarity": {"$in": ["common", "rare"]}}, clauses)
        self.assertIn({"cmc": {"$gte": 1.0, "$lte": 2.0}}, clauses)
        self.assertTrue(any("$or" in c and len(c["$or"]) == 2 for c in clauses))


class TestSearchCardsPageSorting(unittest.TestCase):
    def test_in_memory_price_sort_puts_none_last_and_prefers_cheaper_printing(self):
        docs = [
            {"_id": "1", "name": "Expensive Card", "cmc": 4, "prices": {"usd": "25.00"}},
            {"_id": "2", "name": "Cheap Card", "cmc": 1, "prices": {"usd": "5.00"}},
            {"_id": "3", "name": "Cheap Card", "cmc": 1, "prices": {"usd": "0.50"}},
            {"_id": "4", "name": "Unpriced Card", "cmc": 2, "prices": {}},
        ]
        by_id = {d["_id"]: d for d in docs}

        fake_col = MagicMock()
        def _find(query, projection=None):
            if "_id" in query and "$in" in query["_id"]:
                return [by_id[i] for i in query["_id"]["$in"] if i in by_id]
            return _FakeCursor(docs)

        fake_col.find.side_effect = _find

        with patch.object(db, "get_cards_collection", return_value=fake_col):
            items, total = db.search_cards_page(name="Card", sort_by="price_asc", page=1, page_size=10)

        self.assertEqual(total, 3)
        self.assertEqual([c["name"] for c in items], ["Cheap Card", "Expensive Card", "Unpriced Card"])
        self.assertEqual(items[0]["_id"], "3")

    def test_in_memory_cmc_desc_sort_puts_none_last(self):
        docs = [
            {"_id": "a", "name": "One Drop", "cmc": 1.0, "prices": {}},
            {"_id": "b", "name": "No CMC", "cmc": None, "prices": {}},
            {"_id": "c", "name": "Six Drop", "cmc": 6.0, "prices": {}},
        ]
        by_id = {d["_id"]: d for d in docs}

        fake_col = MagicMock()
        def _find(query, projection=None):
            if "_id" in query and "$in" in query["_id"]:
                return [by_id[i] for i in query["_id"]["$in"] if i in by_id]
            return _FakeCursor(docs)

        fake_col.find.side_effect = _find

        with patch.object(db, "get_cards_collection", return_value=fake_col):
            items, total = db.search_cards_page(name="Drop", sort_by="cmc_desc", page=1, page_size=10)

        self.assertEqual(total, 3)
        self.assertEqual([c["name"] for c in items], ["Six Drop", "One Drop", "No CMC"])

    def test_popular_sort_combines_ranked_then_unranked(self):
        ranked = [{"_id": "r1", "name": "Sol Ring", "edhrec_rank": 1}]
        unranked = [{"_id": "u1", "name": "Obscure Card"}]

        fake_col = MagicMock()
        fake_col.count_documents.side_effect = [2, 1]
        fake_col.find.side_effect = [_FakeCursor(ranked), _FakeCursor(unranked)]

        with patch.object(db, "get_cards_collection", return_value=fake_col):
            items, total = db.search_cards_page(name="Card", sort_by="popular", page=1, page_size=21)

        self.assertEqual(total, 2)
        self.assertEqual([c["name"] for c in items], ["Sol Ring", "Obscure Card"])

    def test_search_module_exposes_filter_constants(self):
        self.assertIn("All Types", search._TYPE_OPTIONS)
        self.assertIn("Commander", search._FORMAT_OPTIONS)
        self.assertIn("Most Popular", search._SORT_OPTIONS)


if __name__ == "__main__":
    unittest.main()
