from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any

from pydantic import BaseModel, Field, ValidationError


SCHEMA_VERSION = "1.0.0"


class TransformationTrace(BaseModel):
    field: str
    source: str
    transformation: str

    # Minimal, efficient traceability (Req.10): keep short previews only.
    original_preview: str = ""
    result_preview: str = ""

    # Backward compatible field (kept for older consumers).
    value_preview: str = ""


class WordPressPost(BaseModel):
    title: str
    content: str
    excerpt: str
    slug: str
    status: str = "draft"
    date_gmt: str
    featured_media_url: str | None = None
    categories: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)


class WordPressExportItem(BaseModel):
    internal_id: str
    cms: str = "wordpress"
    schema_version: str = SCHEMA_VERSION
    generated_at: str
    wordpress_post: WordPressPost
    transformation_trace: list[TransformationTrace]
    payload_hash: str


class WordPressExportEnvelope(BaseModel):
    cms: str = "wordpress"
    schema_version: str = SCHEMA_VERSION
    generated_at: str
    total_items: int
    items: list[WordPressExportItem]


def _utc_timestamp_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slugify(value: str) -> str:
    base = (value or "").strip().lower()
    base = re.sub(r"[^a-z0-9\s-]", "", base)
    base = re.sub(r"[\s_-]+", "-", base).strip("-")
    return base or "prodotto"


def _truncate(value: str, max_len: int) -> str:
    """Return text with max length max_len; ellipsis counts inside max_len."""
    text = (value or "").strip()
    if max_len <= 0:
        return ""
    if len(text) <= max_len:
        return text
    if max_len == 1:
        return "…"
    return text[: max_len - 1].rstrip() + "…"


def _as_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _normalized_label(value: Any) -> str:
    text = _as_str(value)
    if not text or text.upper() == "N/A":
        return ""
    return text


def _payload_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()


def _build_wordpress_post(document: dict[str, Any]) -> tuple[dict[str, Any], list[TransformationTrace]]:
    processed = document.get("processed_data") or {}
    ai = document.get("ai_generated_content") or {}
    seo = ai.get("seo") or {}

    product_name = _as_str(processed.get("productName"))
    ai_title = _as_str(ai.get("title"))
    title = ai_title or product_name

    ai_full_text = _as_str(ai.get("full_text"))
    ai_short_description = _as_str(ai.get("short_description"))
    product_description = _as_str(processed.get("productDescription"))

    content = ai_full_text or product_description
    excerpt = ai_short_description or _truncate(product_description, 220)

    brand = _normalized_label(processed.get("brand"))
    category = _normalized_label(processed.get("categoryName"))
    tags = [value for value in [brand, category] if value]
    categories = [category] if category else []

    slug_source = f"{product_name}-{_as_str(processed.get('productId'))}"
    slug = _slugify(slug_source)

    post_payload = {
        "title": title,
        "content": content,
        "excerpt": excerpt,
        "slug": slug,
        "status": "draft",
        "date_gmt": _utc_timestamp_iso(),
        "featured_media_url": _as_str(processed.get("productImage")) or None,
        "categories": categories,
        "tags": tags,
        "meta": {
            "source_product_id": _as_str(processed.get("productId")),
            "source_feed_url": _as_str(processed.get("deepLink")),
            "price": processed.get("price"),
            "reviews_summary": _as_str(ai.get("reviews_summary")),
            "seo_meta_description": _as_str(seo.get("meta_description")),
            "seo_meta_keywords": _as_str(seo.get("meta_keywords")),
        },
    }

    trace = [
        TransformationTrace(
            field="wordpress_post.title",
            source="ai_generated_content.title -> fallback processed_data.productName",
            transformation="fallback-first-not-empty",
            original_preview=_truncate(ai_title, 80),
            result_preview=_truncate(title, 80),
            value_preview=_truncate(title, 80),
        ),
        TransformationTrace(
            field="wordpress_post.content",
            source="ai_generated_content.full_text -> fallback processed_data.productDescription",
            transformation="fallback-first-not-empty",
            original_preview=_truncate(ai_full_text, 80),
            result_preview=_truncate(content, 80),
            value_preview=_truncate(content, 80),
        ),
        TransformationTrace(
            field="wordpress_post.excerpt",
            source="ai_generated_content.short_description -> fallback processed_data.productDescription",
            transformation="fallback + truncate(220)",
            original_preview=_truncate(ai_short_description or product_description, 80),
            result_preview=_truncate(excerpt, 80),
            value_preview=_truncate(excerpt, 80),
        ),
        TransformationTrace(
            field="wordpress_post.slug",
            source="processed_data.productName + processed_data.productId",
            transformation="slugify",
            original_preview=_truncate(slug_source, 80),
            result_preview=slug,
            value_preview=slug,
        ),
        TransformationTrace(
            field="wordpress_post.taxonomy",
            source="processed_data.brand + processed_data.categoryName",
            transformation="normalize labels + map to categories/tags",
            original_preview=_truncate(f"brand={brand or '∅'}; category={category or '∅'}", 80),
            result_preview=_truncate(f"categories={categories}; tags={tags}", 80),
            value_preview=_truncate(f"categories={categories}; tags={tags}", 80),
        ),
        TransformationTrace(
            field="wordpress_post.meta",
            source="processed_data + ai_generated_content.seo + ai_generated_content.reviews_summary",
            transformation="field mapping",
            original_preview="processed_data/ai_generated_content",
            result_preview="meta fields mapped",
            value_preview="meta fields mapped",
        ),
    ]

    return post_payload, trace


def build_wordpress_export_item(document: dict[str, Any]) -> dict[str, Any]:
    internal_id = _as_str(document.get("internal_id"))
    if not internal_id:
        raise ValueError("Document missing internal_id")

    generated_at = _utc_timestamp_iso()
    post_payload, trace = _build_wordpress_post(document)
    wordpress_post = WordPressPost(**post_payload)
    payload_hash = _payload_hash(wordpress_post.model_dump(mode="json"))

    item = WordPressExportItem(
        internal_id=internal_id,
        generated_at=generated_at,
        wordpress_post=wordpress_post,
        transformation_trace=trace,
        payload_hash=payload_hash,
    )
    return item.model_dump(mode="json")


def build_wordpress_export_envelope(documents: list[dict[str, Any]]) -> dict[str, Any]:
    items = [build_wordpress_export_item(doc) for doc in documents]
    envelope = WordPressExportEnvelope(
        generated_at=_utc_timestamp_iso(),
        total_items=len(items),
        items=items,
    )
    return envelope.model_dump(mode="json")


def validate_wordpress_export(payload: dict[str, Any], is_envelope: bool) -> None:
    try:
        if is_envelope:
            WordPressExportEnvelope.model_validate(payload)
        else:
            WordPressExportItem.model_validate(payload)
    except ValidationError as exc:
        raise ValueError(f"Invalid WordPress export payload: {exc}") from exc
