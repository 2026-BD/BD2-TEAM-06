import unittest

from cms_orchestrator import build_cms_export_object, build_wordpress_payload


class TestCmsOrchestrator(unittest.TestCase):
    def test_build_wordpress_payload_with_ai_content(self) -> None:
        document = {
            "internal_id": "abc-123",
            "processed_data": {
                "productId": "sku-1",
                "productName": "Shaker Pro",
                "brand": "MyBody",
                "categoryName": "Nutrizione",
                "price": 19.99,
                "deepLink": "https://example.com/products/shaker",
                "productImage": "https://example.com/images/shaker.jpg",
            },
            "ai_generated_content": {
                "title": "Shaker Pro per workout",
                "short_description": "Descrizione breve",
                "full_text": "Contenuto lungo ottimizzato",
                "seo": {
                    "meta_description": "Meta description",
                    "meta_keywords": "shaker,fitness",
                },
            },
            "pipeline_metadata": {"source_feed": "sample.csv"},
        }

        payload = build_wordpress_payload(document)
        self.assertEqual(payload["title"], "Shaker Pro per workout")
        self.assertEqual(payload["status"], "draft")
        self.assertEqual(payload["slug"], "shaker-pro-per-workout")
        self.assertEqual(payload["categories"], ["Nutrizione"])
        self.assertIn("MyBody", payload["tags"])
        self.assertEqual(payload["meta"]["internal_id"], "abc-123")
        self.assertEqual(payload["meta"]["source_feed"], "sample.csv")

    def test_build_wordpress_payload_fallback_title(self) -> None:
        document = {
            "internal_id": "id-2",
            "processed_data": {"productName": "Nome Prodotto"},
            "ai_generated_content": {"title": "", "short_description": "", "full_text": "", "seo": {}},
            "pipeline_metadata": {},
        }
        payload = build_wordpress_payload(document)
        self.assertEqual(payload["title"], "Nome Prodotto")
        self.assertEqual(payload["slug"], "nome-prodotto")

    def test_build_cms_export_object_contains_wordpress_payload(self) -> None:
        document = {
            "internal_id": "xyz",
            "status": "CLEANED",
            "processed_data": {},
            "ai_generated_content": {},
            "pipeline_metadata": {},
        }
        export_object = build_cms_export_object(document)
        self.assertIn("wordpress_payload", export_object)
        self.assertEqual(export_object["internal_id"], "xyz")

    def test_slug_normalization_removes_accents(self) -> None:
        document = {
            "internal_id": "slug-1",
            "processed_data": {"productName": "Café—bar"},
            "ai_generated_content": {"title": "", "short_description": "", "full_text": "", "seo": {}},
            "pipeline_metadata": {},
        }
        payload = build_wordpress_payload(document)
        self.assertEqual(payload["slug"], "cafe-bar")


if __name__ == "__main__":
    unittest.main()
