import unittest

from scraper.normalize import (
    clean,
    normalize_listing,
    parse_amount,
    parse_mileage,
    parse_price,
    parse_specs,
    parse_year,
)


class TestAmounts(unittest.TestCase):
    def test_arabic_digits(self):
        self.assertEqual(clean("١٢٠ الف كم"), "120 الف كم")

    def test_plain_with_commas(self):
        self.assertEqual(parse_amount("120,000"), 120000)

    def test_thousands_word(self):
        self.assertEqual(parse_amount("120 الف"), 120000)
        self.assertEqual(parse_amount("90 ألف"), 90000)

    def test_millions(self):
        self.assertEqual(parse_amount("1.5 مليون"), 1500000)

    def test_none(self):
        self.assertIsNone(parse_amount(""))
        self.assertIsNone(parse_amount("اتوماتيك"))


class TestFields(unittest.TestCase):
    def test_year(self):
        self.assertEqual(parse_year("تويوتا كورولا 2019"), 2019)
        self.assertIsNone(parse_year("تويوتا كورولا"))

    def test_mileage_arabic(self):
        self.assertEqual(parse_mileage("١٢٠ الف كم"), 120000)

    def test_mileage_plain(self):
        self.assertEqual(parse_mileage("180000 كم"), 180000)
        self.assertEqual(parse_mileage("60 الف كيلو"), 60000)

    def test_price(self):
        self.assertEqual(parse_price("1,250,000 جنيه"), 1250000)
        self.assertEqual(parse_price("850 الف جنيه"), 850000)
        self.assertEqual(parse_price("السعر 1.25 مليون جنيه"), 1250000)

    def test_price_missing(self):
        self.assertIsNone(parse_price("اتوماتيك فابريكا"))


class TestSpecs(unittest.TestCase):
    def test_automatic_and_factory(self):
        specs = parse_specs("اتوماتيك فابريكا بره وجوه")
        self.assertTrue(specs["is_automatic"])
        self.assertTrue(specs["is_factory_paint"])

    def test_manual_and_repainted(self):
        specs = parse_specs("مانيوال رشة حزام")
        self.assertFalse(specs["is_automatic"])
        self.assertFalse(specs["is_factory_paint"])

    def test_hamza_variant(self):
        self.assertTrue(parse_specs("أوتوماتيك")["is_automatic"])

    def test_keywords(self):
        specs = parse_specs("ميتالك اول مالك استيراد تكييف فتحة سقف كراسي جلد abs")
        for key in ("is_metallic", "is_first_owner", "is_imported", "has_ac",
                    "has_sunroof", "has_leather_seats", "has_abs"):
            self.assertTrue(specs[key], key)

    def test_unknown_stays_none(self):
        specs = parse_specs("")
        self.assertIsNone(specs["is_automatic"])
        self.assertIsNone(specs["is_factory_paint"])
        self.assertIsNone(specs["is_metallic"])

    def test_normalize_listing_end_to_end(self):
        out = normalize_listing("تويوتا كورولا 2019 اتوماتيك فابريكا بره وجوه، ١٢٠ الف كم، 1,250,000 جنيه")
        self.assertEqual(out["year"], 2019)
        self.assertEqual(out["mileage_km"], 120000)
        self.assertEqual(out["price_egp"], 1250000)
        self.assertTrue(out["is_automatic"])
        self.assertTrue(out["is_factory_paint"])


if __name__ == "__main__":
    unittest.main()
