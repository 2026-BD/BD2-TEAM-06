import unittest
import xml.etree.ElementTree as ET

from cms_export import build_wordpress_export_envelope, build_wordpress_export_item
from wordpress_wxr import build_wxr_from_wordpress_export


class TestWordPressWxr(unittest.TestCase):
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

    def test_wxr_single_contains_title(self) -> None:
        item = build_wordpress_export_item(self._base_document())
        xml_text = build_wxr_from_wordpress_export(item, is_envelope=False)

        # Sanity: required markers that many importers expect.
        self.assertIn("<wp:wxr_version>1.2</wp:wxr_version>", xml_text)
        self.assertIn("<wp:base_site_url>", xml_text)
        self.assertIn("<wp:base_blog_url>", xml_text)
        self.assertIn("<wp:author>", xml_text)
        self.assertIn("<wp:post_id>", xml_text)

        root = ET.fromstring(xml_text)
        titles = root.findall(".//item/title")
        self.assertEqual(len(titles), 1)
        self.assertIn("Racchetta Pro 3000", titles[0].text or "")

    def test_wxr_single_includes_featured_image(self) -> None:
        item = build_wordpress_export_item(self._base_document())
        xml_text = build_wxr_from_wordpress_export(item, is_envelope=False)

        self.assertIn('<img src="https://example.com/img/sku-123.jpg"', xml_text)
        self.assertIn("<![CDATA[featured_media_url]]>", xml_text)
        self.assertIn("<![CDATA[_thumbnail_url]]>", xml_text)

    def test_wxr_envelope_contains_two_items(self) -> None:
        docs = [self._base_document(), {**self._base_document(), "internal_id": "int-002"}]
        envelope = build_wordpress_export_envelope(docs)
        xml_text = build_wxr_from_wordpress_export(envelope, is_envelope=True)

        root = ET.fromstring(xml_text)
        items = root.findall(".//item")
        self.assertEqual(len(items), 2)


if __name__ == "__main__":
    unittest.main()
