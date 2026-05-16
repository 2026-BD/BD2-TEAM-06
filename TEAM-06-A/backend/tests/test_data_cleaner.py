import logging
from pathlib import Path
import unittest

from data_cleaner import clean_product_description, load_feed_records, normalize_records, parse_price


class TestDataCleaner(unittest.TestCase):
    def setUp(self) -> None:
        self.logger = logging.getLogger("test_data_cleaner")
        self.logger.handlers = []
        self.logger.addHandler(logging.NullHandler())

    def test_description_cleanup(self) -> None:
        raw = "  <p>Promo &amp; <b>qualita</b></p>  "
        cleaned = clean_product_description(raw)
        self.assertEqual(cleaned, "Promo & qualita")

    def test_price_normalization(self) -> None:
        self.assertEqual(parse_price("€ 15,99"), 15.99)
        self.assertEqual(parse_price("15.99 EUR"), 15.99)
        self.assertEqual(parse_price(None), None)

    def test_drop_record_without_required_fields(self) -> None:
        records = [
            {
                "productId": "",
                "productName": "Prodotto 1",
                "price": "9,99",
            },
            {
                "productId": "sku-2",
                "productName": "Prodotto 2",
                "price": "10.00",
                "deepLink": "https://example.com/p/2",
                "productImage": "https://example.com/img/2.png",
            },
        ]

        cleaned, dropped = normalize_records(records, logger=self.logger)

        self.assertEqual(dropped, 1)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned[0]["productId"], "sku-2")

    def test_fill_non_critical_null_values(self) -> None:
        records = [
            {
                "productId": "sku-1",
                "productName": "Prodotto 1",
                "price": "9,99",
                "brand": None,
                "categoryName": "",
                "deepLink": "https://example.com/p/1",
                "productImage": "https://example.com/img/1.png",
            }
        ]

        cleaned, dropped = normalize_records(records, logger=self.logger)

        self.assertEqual(dropped, 0)
        self.assertEqual(cleaned[0]["brand"], "N/A")
        self.assertEqual(cleaned[0]["categoryName"], "N/A")

    def test_invalid_urls_are_dropped(self) -> None:
        records = [
            {
                "productId": "sku-1",
                "productName": "Prodotto 1",
                "price": "9,99",
                "deepLink": "notaurl",
                "productImage": "https://example.com/img/1.png",
            }
        ]

        cleaned, dropped = normalize_records(records, logger=self.logger)

        self.assertEqual(dropped, 1)
        self.assertEqual(cleaned, [])

    def test_awin_field_mapping_from_csv_keys(self) -> None:
        records = [
            {
                "aw_product_id": "41077564311",
                "product_name": "Bullpadel XPLO 25",
                "description": "<p>Racchetta &amp; potenza</p>",
                "search_price": "€ 189,90",
                "aw_deep_link": "https://www.awin1.com/pclick.php?p=41077564311&a=1463518&m=115090",
                "aw_image_url": "https://images2.productserve.com/example.jpg",
                "brand_name": "Bullpadel",
                "category_name": "Racket Sports",
            }
        ]

        cleaned, dropped = normalize_records(records, logger=self.logger)

        self.assertEqual(dropped, 0)
        self.assertEqual(cleaned[0]["productId"], "41077564311")
        self.assertEqual(cleaned[0]["productName"], "Bullpadel XPLO 25")
        self.assertEqual(cleaned[0]["productDescription"], "Racchetta & potenza")
        self.assertEqual(cleaned[0]["price"], 189.9)

    def test_xml_loader_extracts_prod_nodes(self) -> None:
        # Fixture lives in datasets_example/ in this repository.
        xml_path = Path(__file__).resolve().parents[1] / "datasets_example" / "datafeed_low_entry.xml"
        records = load_feed_records(xml_path)

        self.assertTrue(len(records) > 0)
        self.assertIn("id", records[0])
        self.assertIn("name", records[0])


if __name__ == "__main__":
    unittest.main()
