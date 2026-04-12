from __future__ import annotations

import logging
from functools import lru_cache

from config import get_env_value
from pymongo import MongoClient
from pymongo.database import Database

LOGGER = logging.getLogger(__name__)

DEFAULT_MONGO_URI = "mongodb://localhost:27017"
DEFAULT_DATABASE_NAME = "bd2_team_06"
DEFAULT_COLLECTION_NAME = "feedProdotti"


def _get_mongo_uri() -> str:
    return get_env_value("MONGO_URI", DEFAULT_MONGO_URI)


def _get_database_name() -> str:
    return get_env_value("MONGO_DB_NAME", DEFAULT_DATABASE_NAME)


def _get_collection_name() -> str:
    return get_env_value("MONGO_COLLECTION_NAME", DEFAULT_COLLECTION_NAME)


@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    return MongoClient(_get_mongo_uri(), serverSelectionTimeoutMS=5000)


def get_database() -> Database:
    return get_client()[_get_database_name()]


def initialize_database() -> Database:
    database = get_database()
    get_client().admin.command("ping")

    collection_name = _get_collection_name()
    if collection_name not in database.list_collection_names():
        database.create_collection(collection_name)
        LOGGER.info(
            "MongoDB initialized: database=%s collection=%s",
            database.name,
            collection_name,
        )
    else:
        LOGGER.info(
            "MongoDB already initialized: database=%s collection=%s",
            database.name,
            collection_name,
        )

    return database