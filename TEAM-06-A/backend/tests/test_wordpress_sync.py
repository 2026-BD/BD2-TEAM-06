import os
import unittest
from unittest.mock import patch

from wordpress_sync import WordPressSyncConfigError, sync_wordpress_item


class _FakeResponse:
    def __init__(self, status_code: int, payload: object):
        self.status_code = status_code
        self._payload = payload
        self.text = str(payload)

    def json(self):
        return self._payload


class TestWordPressSync(unittest.TestCase):
    def _export_item(self) -> dict:
        return {
            "internal_id": "int-001",
            "payload_hash": "abc123",
            "wordpress_post": {
                "title": "Titolo test",
                "content": "Contenuto test",
                "excerpt": "Estratto",
                "slug": "titolo-test",
                "status": "draft",
                "date_gmt": "2026-01-01T10:00:00+00:00",
                "categories": ["Racket Sports"],
                "tags": ["Bullpadel"],
            },
        }

    def test_sync_single_creates_terms_and_post(self) -> None:
        side_effect = [
            _FakeResponse(200, []),          # categories lookup
            _FakeResponse(201, {"id": 10}),  # category create
            _FakeResponse(200, []),          # tags lookup
            _FakeResponse(201, {"id": 20}),  # tag create
            _FakeResponse(201, {"id": 999, "link": "https://wp.local/?p=999"}),  # post create
        ]

        with patch.dict(
            os.environ,
            {
                "WORDPRESS_SITE_URL": "https://wp.local",
                "WORDPRESS_USERNAME": "wp-user",
                "WORDPRESS_APPLICATION_PASSWORD": "app-password",
            },
            clear=True,
        ), patch("requests.Session.request", side_effect=side_effect):
            result = sync_wordpress_item(self._export_item())

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["internal_id"], "int-001")
        self.assertEqual(result["payload_hash"], "abc123")
        self.assertEqual(result["wp_post_id"], 999)

    def test_sync_fails_without_required_env(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(WordPressSyncConfigError):
                sync_wordpress_item(self._export_item())


if __name__ == "__main__":
    unittest.main()
