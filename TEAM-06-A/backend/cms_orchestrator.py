from __future__ import annotations

import re
import unicodedata
from typing import Any


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _slugify(value: str) -> str:
    # Normalize common Unicode dash characters U+2010..U+2015 to standard hyphen.
    value = re.sub(r"[‐‑‒–—―]", "-", value)
    normalized = unicodedata.normalize("NFKD", value)
    normalized = normalized.encode("ascii", "ignore").decode("ascii")
    lowered = normalized.lower().strip()
    lowered = re.sub(r"[^\w\s-]", "", lowered, flags=re.UNICODE)
    lowered = re.sub(r"[\s_-]+", "-", lowered)
    return lowered.strip("-")


def build_wordpress_payload(document: dict[str, Any]) -> dict[str, Any]:
    processed = document.get("processed_data") or {}
    ai = document.get("ai_generated_content") or {}
    seo = ai.get("seo") or {}

    title = _clean_text(ai.get("title")) or _clean_text(processed.get("productName")) or "Prodotto"
    short_description = _clean_text(ai.get("short_description"))
    full_text = _clean_text(ai.get("full_text")) or short_description
    category = _clean_text(processed.get("categoryName")) or "Generale"
    brand = _clean_text(processed.get("brand"))
    product_image = _clean_text(processed.get("productImage"))
    source_feed = _clean_text((document.get("pipeline_metadata") or {}).get("source_feed"))

    tags = [tag for tag in [brand, category] if tag]
    slug = _slugify(title) or "prodotto"

    return {
        "title": title,
        "status": "draft",
        "slug": slug,
        "excerpt": short_description,
        "content": full_text,
        "featured_media_url": product_image,
        "categories": [category],
        "tags": tags,
        "meta": {
            "seo_meta_description": _clean_text(seo.get("meta_description")),
            "seo_meta_keywords": _clean_text(seo.get("meta_keywords")),
            "internal_id": _clean_text(document.get("internal_id")),
            "source_feed": source_feed,
            "product_id": _clean_text(processed.get("productId")),
            "price": processed.get("price"),
            "deep_link": _clean_text(processed.get("deepLink")),
        },
    }


def build_cms_export_object(document: dict[str, Any]) -> dict[str, Any]:
    return {
        "internal_id": document.get("internal_id"),
        "status": document.get("status"),
        "processed_data": document.get("processed_data"),
        "ai_generated_content": document.get("ai_generated_content"),
        "pipeline_metadata": document.get("pipeline_metadata"),
        "wordpress_payload": build_wordpress_payload(document),
    }
