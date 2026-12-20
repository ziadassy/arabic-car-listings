import unittest

from scraper.parse import parse_cards


class TestCards(unittest.TestCase):
    def setUp(self):
        with open("fixtures/sample_listing.html", encoding="utf-8") as handle:
            self.html = handle.read()

    def test_extracts_only_cards(self):
        cards = parse_cards(self.html, "listing-card")
        self.assertEqual(len(cards), 3)

    def test_keeps_href_and_text(self):
        cards = parse_cards(self.html, "listing-card")
        self.assertEqual(cards[0]["href"], "/car/123")
        self.assertIn("كورولا", cards[0]["text"])
        self.assertIn("2019", cards[0]["text"])

    def test_other_class_ignored(self):
        cards = parse_cards(self.html, "other")
        self.assertEqual(len(cards), 1)
        self.assertIn("ممول", cards[0]["text"])

    def test_missing_class_returns_nothing(self):
        self.assertEqual(parse_cards(self.html, "no-such-class"), [])


if __name__ == "__main__":
    unittest.main()
