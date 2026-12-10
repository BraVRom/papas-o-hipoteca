import datetime as dt
import unittest
from import_retailer import normalize

class RetailerImport(unittest.TestCase):
    def setUp(self):
        self.today = dt.date(2026, 12, 10)
        self.row = dict(postcode="35001", zone_id="fixture-zone", observed_date="2026-12-10", sku="fixture-1", name="Test only", price_eur="1.25", source_url="https://example.com/fixture", barcode="12345678")

    def test_valid(self):
        result = normalize(self.row, "hiperdino", self.today)
        self.assertEqual(result["price_eur"], "1.25")
        self.assertFalse(result["comparison_ready"])

    def test_reject(self):
        for key, value in [("postcode","28001"),("observed_date","2026-12-11"),("zone_id",""),("price_eur","NaN"),("price_eur","-1"),("price_eur","1.234"),("barcode","bad"),("source_url","http://example.com")]:
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    normalize(dict(self.row, **{key:value}), "hiperdino", self.today)
