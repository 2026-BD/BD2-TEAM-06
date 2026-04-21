from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import datetime
from typing import Any

from pymongo.collection import Collection

from db.mongo import get_database

LOGGER = logging.getLogger(__name__)


class DocumentModel:
    """MongoDB document model for feed product ingestion and processing."""

    COLLECTION_NAME = "feedProdotti"
    STATUS_INGESTED = "INGESTED"
    STATUS_CLEANED = "CLEANED"
    STEP_INGESTION = "INGESTION"
    STEP_CLEANING = "CLEANING"
    STEP_REVIEWS_SUMMARY = "REVIEWS_SUMMARY"
    STEP_AI_ENRICHMENT = "AI_ENRICHMENT"
    STEP_CMS_EXPORT = "CMS_EXPORT"
    STEP_WP_SYNC = "WP_SYNC"
    STATUS_DROPPED = "DROPPED"
    RAW_ID_CANDIDATES = (
        "productId",
        "aw_product_id",
        "id",
        "pId",
        "merchant_product_id",
        "mpn",
        "ean",
    )

    def __init__(
        self,
        raw_data: Any,
        source_file: str,
        internal_id: str | None = None,
    ):
        self.internal_id = internal_id or str(uuid.uuid4())
        self.raw_data = raw_data
        self.source_file = source_file
        self.ingestion_time = datetime.utcnow()

    def _compute_content_hash(self) -> str:
        """Compute SHA256 hash of raw data for deduplication."""
        data_str = json.dumps(self.raw_data, sort_keys=True, default=str)
        return hashlib.sha256(data_str.encode()).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        """Convert to MongoDB document."""
        now = datetime.utcnow()
        return {
            "internal_id": self.internal_id,
            "status": self.STATUS_INGESTED,
            "raw_data": self.raw_data,
            "processed_data": None,
            "ai_generated_content": None,
            "pipeline_metadata": {
                "content_hash": self._compute_content_hash(),
                "source_feed": self.source_file,
                "ingestion_date": self.ingestion_time,
                "steps_completed": [self.STEP_INGESTION],
                "steps_log": [
                    {
                        "step": self.STEP_INGESTION,
                        "timestamp": now,
                        "status": "success",
                    }
                ],
                "wp_sync": {
                    "synced": False,
                    "last_attempt": None,
                    "wp_post_id": None,
                },
            },
        }

    @staticmethod
    def _clean_text(value: Any) -> str:
        if value is None:
            return ""
        return str(value).strip()

    @classmethod
    def _raw_product_id(cls, record: dict[str, Any]) -> str | None:
        for key in cls.RAW_ID_CANDIDATES:
            value = cls._clean_text(record.get(key))
            if value:
                return value
        return None

    @staticmethod
    def _default_ai_generated_content() -> dict[str, Any]:
        return {
            "title": "",
            "short_description": "",
            "full_text": "",
            "reviews": [],
            "reviews_summary": "",
            "images": [],
            "seo": {
                "meta_description": "",
                "meta_keywords": "",
            },
        }

    @staticmethod
    def get_collection() -> Collection:
        """Get MongoDB collection."""
        db = get_database()
        return db[DocumentModel.COLLECTION_NAME]

    @staticmethod
    def get_cleaned_products(limit: int = 20) -> list[dict[str, Any]]:
        """Fetch products that have been cleaned and are ready for AI generation."""
        collection = DocumentModel.get_collection()
        cursor = collection.find(
            {"status": DocumentModel.STATUS_CLEANED},
            {
                "_id": 0,
                "internal_id": 1,
                "processed_data.productName": 1,
                "processed_data.categoryName": 1,
                "processed_data.productImage": 1, 
                "ai_generated_content.reviews": 1,         
                "ai_generated_content.reviews_summary": 1,
                "ai_generated_content.title": 1
            }
        ).limit(limit)
        return list(cursor)
    
    @staticmethod
    def get_product_for_enrichment(internal_id: str) -> dict[str, Any] | None:
        """Fetch processed_data of a single product by internal_id."""
        collection = DocumentModel.get_collection()
        return collection.find_one(
            {"internal_id": internal_id},
            {
                "_id": 0,
                "processed_data.productName": 1,
                "processed_data.productDescription": 1,
                "processed_data.brand": 1,
                "processed_data.categoryName": 1,
                "processed_data.price": 1,
            }
        )

    @staticmethod
    def get_ai_content(internal_id: str) -> dict | None:
        """Fetch ai_generated_content of a single product by internal_id."""
        collection = DocumentModel.get_collection()
        return collection.find_one(
            {"internal_id": internal_id},
            {
                "_id": 0,
                "ai_generated_content.title": 1,
                "ai_generated_content.short_description": 1,
                "ai_generated_content.full_text": 1,
                "ai_generated_content.seo": 1,
            }
        )

    @staticmethod
    def get_full_document(internal_id: str) -> dict[str, Any] | None:
        collection = DocumentModel.get_collection()
        return collection.find_one({"internal_id": internal_id}, {"_id": 0})

    @staticmethod
    def get_ready_for_cms_export(limit: int = 20) -> list[dict[str, Any]]:
        collection = DocumentModel.get_collection()
        cursor = collection.find(
            {
                "status": DocumentModel.STATUS_CLEANED,
                "ai_generated_content": {"$exists": True},
                "ai_generated_content.title": {"$ne": ""},
                "ai_generated_content.full_text": {"$ne": ""},
            },
            {"_id": 0},
        ).limit(limit)
        return list(cursor)

    @staticmethod
    def update_ai_reviews_and_summary(
        internal_id: str,
        reviews: list[dict[str, Any]],
        summary: str
    ) -> bool:
        """Update document with generated reviews and AI summary, logging the pipeline step."""
        collection = DocumentModel.get_collection()
        now = datetime.utcnow()

        step_log_entry = {
            "step": DocumentModel.STEP_REVIEWS_SUMMARY,
            "timestamp": now,
            "status": "success",
        }

        result = collection.update_one(
            {"internal_id": internal_id},
            {
                "$set": {
                    "ai_generated_content.reviews": reviews,
                    "ai_generated_content.reviews_summary": summary,
                },
                "$addToSet": {"pipeline_metadata.steps_completed": DocumentModel.STEP_REVIEWS_SUMMARY},
                "$push": {"pipeline_metadata.steps_log": step_log_entry},
            }
        )

        if result.matched_count == 0:
            LOGGER.warning("Document not found for AI update: internal_id=%s", internal_id)
            return False

        LOGGER.info("Document updated with AI reviews & summary: internal_id=%s", internal_id)
        return True

    @staticmethod
    def update_ai_content(
        internal_id: str,
        title: str,
        short_description: str,
        full_text: str,
        seo: dict[str, str]
    ) -> bool:
        """Update document with AI generated content, logging the pipeline step."""
        collection = DocumentModel.get_collection()
        now = datetime.utcnow()

        step_log_entry = {
            "step": DocumentModel.STEP_AI_ENRICHMENT,
            "timestamp": now,
            "status": "success",
        }

        result = collection.update_one(
            {"internal_id": internal_id},
            {
                "$set": {
                    "ai_generated_content.title": title,
                    "ai_generated_content.short_description": short_description,
                    "ai_generated_content.full_text": full_text,
                    "ai_generated_content.seo": seo,
                },
                "$addToSet": {"pipeline_metadata.steps_completed": DocumentModel.STEP_AI_ENRICHMENT},
                "$push": {"pipeline_metadata.steps_log": step_log_entry},
            }
        )

        if result.matched_count == 0:
            LOGGER.warning("Document not found for AI enrichment: internal_id=%s", internal_id)
            return False

        LOGGER.info("Document updated with AI content: internal_id=%s", internal_id)
        return True


    def insert(self) -> str:
        """Insert document into MongoDB and return internal_id."""
        collection = self.get_collection()
        doc = self.to_dict()
        result = collection.insert_one(doc)
        LOGGER.info(
            "Document inserted: internal_id=%s source=%s",
            self.internal_id,
            self.source_file,
        )
        return self.internal_id

    @classmethod
    def insert_many(cls, raw_records: list[dict[str, Any]], source_file: str) -> dict[str, list[str]]:
        product_to_internal_ids: dict[str, list[str]] = {}

        for row_index, raw_record in enumerate(raw_records, start=1):
            model = cls(raw_data=raw_record, source_file=source_file)
            internal_id = model.insert()

            product_id = cls._raw_product_id(raw_record) or f"row-{row_index}"
            product_to_internal_ids.setdefault(product_id, []).append(internal_id)

        return product_to_internal_ids

    @staticmethod
    def update_after_cleaning(
        internal_id: str,
        processed_record: dict[str, Any],
    ) -> bool:
        """Update a single document after normalization with processed_data and CLEANING step_log."""
        collection = DocumentModel.get_collection()
        now = datetime.utcnow()

        step_log_entry = {
            "step": DocumentModel.STEP_CLEANING,
            "timestamp": now,
            "status": "success",
        }

        result = collection.update_one(
            {"internal_id": internal_id},
            {
                "$set": {
                    "status": DocumentModel.STATUS_CLEANED,
                    "processed_data": processed_record,
                    "ai_generated_content": DocumentModel._default_ai_generated_content(),
                },
                "$addToSet": {"pipeline_metadata.steps_completed": DocumentModel.STEP_CLEANING},
                "$push": {"pipeline_metadata.steps_log": step_log_entry},
            },
        )

        if result.matched_count == 0:
            LOGGER.warning("Document not found for update: internal_id=%s", internal_id)
            return False

        LOGGER.info(
            "Document updated after cleaning: internal_id=%s",
            internal_id,
        )
        return True

    @staticmethod
    def mark_cleaning_dropped(internal_id: str, reason: str = "Record dropped during normalization") -> bool:
        collection = DocumentModel.get_collection()
        now = datetime.utcnow()

        step_log_entry = {
            "step": DocumentModel.STEP_CLEANING,
            "timestamp": now,
            "status": "failed",
            "reason": reason,
        }

        result = collection.update_one(
            {"internal_id": internal_id},
            {
                "$set": {"status": DocumentModel.STATUS_DROPPED},
                "$addToSet": {"pipeline_metadata.steps_completed": DocumentModel.STEP_CLEANING},
                "$push": {"pipeline_metadata.steps_log": step_log_entry},
            },
        )

        if result.matched_count == 0:
            LOGGER.warning("Document not found for dropped update: internal_id=%s", internal_id)
            return False

        LOGGER.info("Document marked dropped after cleaning: internal_id=%s", internal_id)
        return True

    @staticmethod
    def log_cms_export(internal_id: str, platform: str = "wordpress") -> bool:
        collection = DocumentModel.get_collection()
        now = datetime.utcnow()

        step_log_entry = {
            "step": DocumentModel.STEP_CMS_EXPORT,
            "timestamp": now,
            "status": "success",
            "platform": platform,
        }

        result = collection.update_one(
            {"internal_id": internal_id},
            {
                "$addToSet": {"pipeline_metadata.steps_completed": DocumentModel.STEP_CMS_EXPORT},
                "$push": {"pipeline_metadata.steps_log": step_log_entry},
                "$set": {
                    "pipeline_metadata.wp_sync.last_attempt": now,
                },
            },
        )

        if result.matched_count == 0:
            LOGGER.warning("Document not found for CMS export log: internal_id=%s", internal_id)
            return False

        return True

    @staticmethod
    def update_wp_sync_status(
        internal_id: str,
        synced: bool,
        wp_post_id: int | None = None,
        error: str | None = None,
    ) -> bool:
        collection = DocumentModel.get_collection()
        now = datetime.utcnow()
        step_status = "success" if synced else "failed"

        step_log_entry = {
            "step": DocumentModel.STEP_WP_SYNC,
            "timestamp": now,
            "status": step_status,
            "wp_post_id": wp_post_id,
        }
        if error:
            step_log_entry["reason"] = error

        update_ops: dict[str, Any] = {
            "$set": {
                "pipeline_metadata.wp_sync.synced": synced,
                "pipeline_metadata.wp_sync.last_attempt": now,
                "pipeline_metadata.wp_sync.wp_post_id": wp_post_id,
            },
            "$push": {"pipeline_metadata.steps_log": step_log_entry},
        }
        if synced:
            update_ops["$addToSet"] = {"pipeline_metadata.steps_completed": DocumentModel.STEP_WP_SYNC}

        result = collection.update_one({"internal_id": internal_id}, update_ops)

        if result.matched_count == 0:
            LOGGER.warning("Document not found for WP sync update: internal_id=%s", internal_id)
            return False

        return True
