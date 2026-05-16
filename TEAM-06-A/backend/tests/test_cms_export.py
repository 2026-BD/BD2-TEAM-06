import unittest

from cms_export import (
    build_wordpress_export_envelope,
    build_wordpress_export_item,
    validate_wordpress_export,
)


class TestCmsExport(unittest.TestCase):
    def _base_document(self) -> dict:
        return {
            "internal_id": "int-001",
            "processed_data": {
                "productId": "sku-123",
                "productName": "Racchetta Pro 3000",
                "productDescription": "Descrizione prodotto originale",
                "price": 199.9,
                "deepLink": "https://example.com/p/sku-123",
                "productImage": "https://example.com/img/sku-123.jpg",
                "brand": "Bullpadel",
                "categoryName": "Racket Sports",
            },
            "ai_generated_content": {
                "title": "Racchetta Pro 3000: Potenza Totale",
                "short_description": "Una racchetta potente e precisa.",
                "full_text": "Contenuto completo AI per WordPress.",
                "reviews_summary": "Clienti soddisfatti per controllo e spinta.",
                "seo": {
                    "meta_description": "Meta description SEO",
                    "meta_keywords": "racchetta,padel,sport",
                },
            },
        }

    def test_build_wordpress_export_item(self) -> None:
        payload = build_wordpress_export_item(self._base_document())
        validate_wordpress_export(payload, is_envelope=False)

        self.assertEqual(payload["cms"], "wordpress")
        self.assertEqual(payload["internal_id"], "int-001")
        self.assertEqual(payload["wordpress_post"]["title"], "Racchetta Pro 3000: Potenza Totale")
        self.assertEqual(payload["wordpress_post"]["status"], "draft")
        self.assertTrue(payload["payload_hash"])
        self.assertGreater(len(payload["transformation_trace"]), 0)

    def test_fallbacks_when_ai_content_missing(self) -> None:
        document = self._base_document()
        document["ai_generated_content"] = {
            "title": "",
            "short_description": "",
            "full_text": "",
            "reviews_summary": "",
            "seo": {"meta_description": "", "meta_keywords": ""},
        }

        payload = build_wordpress_export_item(document)

        self.assertEqual(payload["wordpress_post"]["title"], "Racchetta Pro 3000")
        self.assertEqual(payload["wordpress_post"]["content"], "Descrizione prodotto originale")
        self.assertEqual(payload["wordpress_post"]["categories"], ["Racket Sports"])

    def test_build_wordpress_export_envelope(self) -> None:
        docs = [self._base_document(), {**self._base_document(), "internal_id": "int-002"}]
        envelope = build_wordpress_export_envelope(docs)
        validate_wordpress_export(envelope, is_envelope=True)

        self.assertEqual(envelope["cms"], "wordpress")
        self.assertEqual(envelope["total_items"], 2)
        self.assertEqual(len(envelope["items"]), 2)


if __name__ == "__main__":
    unittest.main()
