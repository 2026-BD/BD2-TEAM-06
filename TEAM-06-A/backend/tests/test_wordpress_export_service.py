import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from wordpress_export_service import (
    WordPressXmlNoDataError,
    generate_wordpress_xml_file,
)


class TestWordPressExportService(unittest.TestCase):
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

    def test_generate_wordpress_xml_file_creates_expected_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir) / "wordpress"

            with patch(
                "wordpress_export_service.DocumentModel.get_documents_for_wordpress_export",
                return_value=[self._base_document()],
            ), patch(
                "wordpress_export_service.DocumentModel.mark_wordpress_export_preparation",
                return_value=True,
            ):
                result = generate_wordpress_xml_file(limit=1, output_dir=out_dir)
                output_files = list(out_dir.iterdir())
                self.assertTrue(any(p.name.startswith("wordpress-export") and p.suffix == ".xml" for p in output_files))
                self.assertTrue(result["file_name"].startswith("wordpress-export"))
                # self.assertEqual(result["file_name"], "wordpress-export.xml")
                self.assertEqual(result["total_items"], 1)
                self.assertGreater(result["size_bytes"], 0)
                # self.assertIn("<rss version=\"2.0\"", output_files.read_text(encoding="utf-8"))

    def test_generate_wordpress_xml_file_raises_when_no_products(self) -> None:
        with patch(
            "wordpress_export_service.DocumentModel.get_documents_for_wordpress_export",
            return_value=[],
        ):
            with self.assertRaises(WordPressXmlNoDataError):
                generate_wordpress_xml_file(limit=20, output_dir=Path("/tmp/unused"))


if __name__ == "__main__":
    unittest.main()
