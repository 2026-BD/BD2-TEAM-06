from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import requests

from config import get_env_int, get_env_value


class WordPressSyncConfigError(ValueError):
    pass


class WordPressSyncError(RuntimeError):
    pass


@dataclass(frozen=True)
class WordPressSyncConfig:
    site_url: str
    username: str
    app_password: str
    timeout_seconds: int


def _slugify(value: str) -> str:
    base = (value or "").strip().lower()
    base = re.sub(r"[^a-z0-9\s-]", "", base)
    base = re.sub(r"[\s_-]+", "-", base).strip("-")
    return base or "term"


def _load_sync_config() -> WordPressSyncConfig:
    site_url = get_env_value("WORDPRESS_SITE_URL", "").strip().rstrip("/")
    username = get_env_value("WORDPRESS_USERNAME", "").strip()
    app_password = get_env_value("WORDPRESS_APPLICATION_PASSWORD", "").strip()
    timeout_seconds = get_env_int("WORDPRESS_REQUEST_TIMEOUT_SECONDS", 30)

    missing: list[str] = []
    if not site_url:
        missing.append("WORDPRESS_SITE_URL")
    if not username:
        missing.append("WORDPRESS_USERNAME")
    if not app_password:
        missing.append("WORDPRESS_APPLICATION_PASSWORD")
    if missing:
        raise WordPressSyncConfigError(
            f"Configurazione WordPress incompleta. Variabili mancanti: {', '.join(missing)}"
        )

    return WordPressSyncConfig(
        site_url=site_url,
        username=username,
        app_password=app_password,
        timeout_seconds=max(timeout_seconds, 1),
    )


class WordPressSyncClient:
    def __init__(self, config: WordPressSyncConfig):
        self.config = config
        self.session = requests.Session()
        self.session.auth = (config.username, config.app_password)
        self._term_cache: dict[tuple[str, str], int] = {}

    def _url(self, resource: str) -> str:
        return f"{self.config.site_url}/wp-json/wp/v2/{resource.lstrip('/')}"

    def _request_json(self, method: str, resource: str, *, expected: set[int], **kwargs: Any) -> Any:
        try:
            response = self.session.request(
                method=method,
                url=self._url(resource),
                timeout=self.config.timeout_seconds,
                **kwargs,
            )
        except requests.RequestException as exc:
            raise WordPressSyncError(f"Errore di rete verso WordPress: {exc}") from exc

        if response.status_code not in expected:
            detail = response.text.strip() or "no response body"
            raise WordPressSyncError(
                f"WordPress API {method} {resource} ha risposto {response.status_code}: {detail}"
            )

        try:
            return response.json()
        except ValueError as exc:
            raise WordPressSyncError(f"Risposta JSON non valida da WordPress per {method} {resource}") from exc

    def ensure_term(self, taxonomy: str, name: str) -> int:
        clean_name = str(name or "").strip()
        if not clean_name:
            raise ValueError("Taxonomy term name cannot be empty")

        cache_key = (taxonomy, clean_name.lower())
        if cache_key in self._term_cache:
            return self._term_cache[cache_key]

        slug = _slugify(clean_name)
        existing = self._request_json(
            "GET",
            f"{taxonomy}?slug={slug}&per_page=100",
            expected={200},
        )
        if isinstance(existing, list) and existing:
            term_id = int(existing[0]["id"])
            self._term_cache[cache_key] = term_id
            return term_id

        try:
            created = self._request_json(
                "POST",
                taxonomy,
                expected={201},
                json={"name": clean_name, "slug": slug},
            )
            term_id = int(created["id"])
            self._term_cache[cache_key] = term_id
            return term_id
        except WordPressSyncError as exc:
            if "term_exists" not in str(exc):
                raise
            retry = self._request_json(
                "GET",
                f"{taxonomy}?slug={slug}&per_page=100",
                expected={200},
            )
            if isinstance(retry, list) and retry:
                term_id = int(retry[0]["id"])
                self._term_cache[cache_key] = term_id
                return term_id
            raise

    def create_post(self, wordpress_post: dict[str, Any], *, category_ids: list[int], tag_ids: list[int]) -> dict[str, Any]:
        payload = {
            "title": str(wordpress_post.get("title") or ""),
            "content": str(wordpress_post.get("content") or ""),
            "excerpt": str(wordpress_post.get("excerpt") or ""),
            "slug": str(wordpress_post.get("slug") or ""),
            "status": str(wordpress_post.get("status") or "draft"),
            "date_gmt": str(wordpress_post.get("date_gmt") or ""),
            "categories": category_ids,
            "tags": tag_ids,
        }
        payload = {key: value for key, value in payload.items() if value not in ("", [], None)}
        return self._request_json("POST", "posts", expected={201}, json=payload)

    def sync_item(self, export_item: dict[str, Any]) -> dict[str, Any]:
        internal_id = str(export_item.get("internal_id") or "").strip()
        wordpress_post = export_item.get("wordpress_post") or {}
        if not internal_id:
            raise ValueError("Export item missing internal_id")
        if not isinstance(wordpress_post, dict):
            raise ValueError("Export item missing wordpress_post payload")

        category_ids = [
            self.ensure_term("categories", term)
            for term in (wordpress_post.get("categories") or [])
            if str(term or "").strip()
        ]
        tag_ids = [
            self.ensure_term("tags", term)
            for term in (wordpress_post.get("tags") or [])
            if str(term or "").strip()
        ]

        created = self.create_post(wordpress_post, category_ids=category_ids, tag_ids=tag_ids)
        return {
            "internal_id": internal_id,
            "payload_hash": str(export_item.get("payload_hash") or ""),
            "wp_post_id": created.get("id"),
            "wp_post_link": created.get("link"),
            "status": "success",
        }


def sync_wordpress_item(export_item: dict[str, Any]) -> dict[str, Any]:
    client = WordPressSyncClient(_load_sync_config())
    try:
        return client.sync_item(export_item)
    finally:
        client.session.close()


def sync_wordpress_envelope(envelope: dict[str, Any]) -> dict[str, Any]:
    items = envelope.get("items") or []
    client = WordPressSyncClient(_load_sync_config())
    try:
        results: list[dict[str, Any]] = []
        failed = 0

        for item in items:
            try:
                results.append(client.sync_item(item))
            except (ValueError, WordPressSyncError) as exc:
                failed += 1
                results.append(
                    {
                        "internal_id": str(item.get("internal_id") or ""),
                        "payload_hash": str(item.get("payload_hash") or ""),
                        "status": "failed",
                        "error": str(exc),
                    }
                )

        return {
            "total_items": len(items),
            "succeeded": len(items) - failed,
            "failed": failed,
            "items": results,
        }
    finally:
        client.session.close()
