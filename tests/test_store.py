import os
import tempfile
import unittest

from scraper.store import ListingStore


class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.store = ListingStore(self.tmp.name)

    def tearDown(self):
        self.store.close()
        os.unlink(self.tmp.name)

    def listing(self, price=1250000):
        return {
            "id": "hatla2ee:1:0:/car/123",
            "source": "hatla2ee",
            "url": "https://example.test/car/123",
            "title": "تويوتا كورولا 2019",
            "year": 2019,
            "mileage_km": 120000,
            "price_egp": price,
            "specs": {"is_automatic": True, "is_factory_paint": True},
            "raw_text": "اتوماتيك فابريكا",
        }

    def test_insert_then_count(self):
        self.store.upsert(self.listing())
        self.assertEqual(self.store.count(), 1)

    def test_upsert_updates_price_but_keeps_first_seen(self):
        self.store.upsert(self.listing(price=1250000), now="2026-12-20T00:00:00+00:00")
        self.store.upsert(self.listing(price=1200000), now="2026-12-21T00:00:00+00:00")
        row = self.store.get("hatla2ee:1:0:/car/123")
        self.assertEqual(self.store.count(), 1)
        self.assertEqual(row["price_egp"], 1200000)
        self.assertEqual(row["first_seen"], "2026-12-20T00:00:00+00:00")
        self.assertEqual(row["last_seen"], "2026-12-21T00:00:00+00:00")

    def test_specs_survive_as_json(self):
        self.store.upsert(self.listing())
        row = self.store.get("hatla2ee:1:0:/car/123")
        self.assertIn('"is_automatic": true', row["specs_json"])


if __name__ == "__main__":
    unittest.main()
