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
    MAX_EXPORT_BATCH_LIMIT = 100
    STATUS_INGESTED = "INGESTED"
    STATUS_CLEANED = "CLEANED"
    STEP_INGESTION = "INGESTION"
    STEP_CLEANING = "CLEANING"
    STEP_REVIEWS_SUMMARY = "REVIEWS_SUMMARY"
    STEP_AI_ENRICHMENT = "AI_ENRICHMENT"
    STEP_IMAGE_ENRICHMENT = "IMAGE_ENRICHMENT"
    STEP_CMS_EXPORT_PREPARATION = "CMS_EXPORT_PREPARATION"
    STEP_CMS_SYNC = "CMS_SYNC"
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
                "ai_generated_content.title": 1,
                "ai_generated_content.images": 1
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
    
    @staticmethod
    def update_ai_images(
        internal_id: str,
        image_data: dict[str, Any]
    ) -> bool:
        collection = DocumentModel.get_collection()
        now = datetime.utcnow()

        step_log_entry = {
            "step": DocumentModel.STEP_IMAGE_ENRICHMENT,
            "timestamp": now,
            "status": "success",
        }

        result = collection.update_one(
            {"internal_id": internal_id},
            {
                "$push": {
                    "ai_generated_content.images": image_data,
                    "pipeline_metadata.steps_log": step_log_entry
                },
                "$addToSet": {"pipeline_metadata.steps_completed": DocumentModel.STEP_IMAGE_ENRICHMENT}
            }
        )

        if result.matched_count == 0:
            LOGGER.warning("Document not found for image update: internal_id=%s", internal_id)
            return False

        LOGGER.info("Document updated with new AI image: internal_id=%s", internal_id)
        return True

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
    def update_product_main_image(internal_id: str, image_url: str) -> bool:
        collection = DocumentModel.get_collection()
        result = collection.update_one(
            {"internal_id": internal_id},
            {"$set": {"processed_data.productImage": image_url}}
        )
        return result.matched_count > 0

    @staticmethod
    def remove_gallery_image(internal_id: str, image_id: str | None, image_url: str) -> bool:
        collection = DocumentModel.get_collection()
        
        match_query = {"id": image_id} if image_id else {"url": image_url}
        
        result = collection.update_one(
            {"internal_id": internal_id},
            {"$pull": {"ai_generated_content.images": match_query}}
        )
        return result.modified_count > 0

    @staticmethod
    def get_document_for_wordpress_export(internal_id: str) -> dict[str, Any] | None:
        collection = DocumentModel.get_collection()
        return collection.find_one(
            {"internal_id": internal_id, "status": DocumentModel.STATUS_CLEANED},
            {
                "_id": 0,
                "internal_id": 1,
                "processed_data": 1,
                "ai_generated_content": 1,
            },
        )

    @staticmethod
    def get_documents_for_wordpress_export(limit: int = 20) -> list[dict[str, Any]]:
        if limit <= 0 or limit > DocumentModel.MAX_EXPORT_BATCH_LIMIT:
            raise ValueError(f"limit must be between 1 and {DocumentModel.MAX_EXPORT_BATCH_LIMIT}")

        collection = DocumentModel.get_collection()
        cursor = collection.find(
            {
                "status": DocumentModel.STATUS_CLEANED,
                "$or": [
                    {"ai_generated_content.title": {"$exists": True, "$ne": ""}},
                    {"ai_generated_content.short_description": {"$exists": True, "$ne": ""}},
                    {"ai_generated_content.full_text": {"$exists": True, "$ne": ""}},
                ],
            },
            {
                "_id": 0,
                "internal_id": 1,
                "processed_data": 1,
                "ai_generated_content": 1,
            },
        ).limit(limit)
        return list(cursor)

    @staticmethod
    def mark_wordpress_export_preparation(
        internal_id: str,
        payload_hash: str,
        trace_count: int,
    ) -> bool:
        collection = DocumentModel.get_collection()
        now = datetime.utcnow()

        step_log_entry = {
            "step": DocumentModel.STEP_CMS_EXPORT_PREPARATION,
            "timestamp": now,
            "status": "success",
            "target": "wordpress",
            "trace_count": trace_count,
            "payload_hash": payload_hash,
        }

        result = collection.update_one(
            {"internal_id": internal_id},
            {
                "$set": {
                    "pipeline_metadata.wp_sync.last_prepared_payload_hash": payload_hash,
                    "pipeline_metadata.wp_sync.last_prepared_at": now,
                },
                "$addToSet": {
                    "pipeline_metadata.steps_completed": DocumentModel.STEP_CMS_EXPORT_PREPARATION
                },
                "$push": {"pipeline_metadata.steps_log": step_log_entry},
            },
        )

        if result.matched_count == 0:
            LOGGER.warning("Document not found for CMS export prep: internal_id=%s", internal_id)
            return False

        LOGGER.info("Document marked CMS export prepared: internal_id=%s", internal_id)
        return True

    @staticmethod
    def mark_wordpress_sync_result(
        internal_id: str,
        *,
        synced: bool,
        payload_hash: str,
        wp_post_id: int | None = None,
        error_message: str | None = None,
    ) -> bool:
        collection = DocumentModel.get_collection()
        now = datetime.utcnow()

        step_log_entry = {
            "step": DocumentModel.STEP_CMS_SYNC,
            "timestamp": now,
            "status": "success" if synced else "failed",
            "target": "wordpress",
            "payload_hash": payload_hash,
            "wp_post_id": wp_post_id,
        }
        if error_message:
            step_log_entry["error"] = error_message

        update_set: dict[str, Any] = {
            "pipeline_metadata.wp_sync.synced": synced,
            "pipeline_metadata.wp_sync.last_attempt": now,
            "pipeline_metadata.wp_sync.wp_post_id": wp_post_id,
            "pipeline_metadata.wp_sync.last_error": error_message or None,
        }
        if synced:
            update_set["pipeline_metadata.wp_sync.last_synced_at"] = now

        result = collection.update_one(
            {"internal_id": internal_id},
            {
                "$set": update_set,
                "$addToSet": {
                    "pipeline_metadata.steps_completed": DocumentModel.STEP_CMS_SYNC
                },
                "$push": {"pipeline_metadata.steps_log": step_log_entry},
            },
        )

        if result.matched_count == 0:
            LOGGER.warning("Document not found for CMS sync result: internal_id=%s", internal_id)
            return False

        LOGGER.info(
            "Document marked CMS sync result: internal_id=%s synced=%s wp_post_id=%s",
            internal_id,
            synced,
            wp_post_id,
        )
        return True
