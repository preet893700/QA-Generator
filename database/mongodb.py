"""
database/mongodb.py
Async MongoDB connection management via motor.
Provides a singleton AsyncIOMotorClient and db accessor.
"""
import logging
from typing import Optional

import motor.motor_asyncio
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, IndexModel

from config.settings import get_settings

logger = logging.getLogger(__name__)

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None


async def connect_to_mongo() -> None:
    """
    Establish the async MongoDB connection and ensure indexes exist.
    Call this once at application startup (FastAPI lifespan).
    """
    global _client, _db
    settings = get_settings()

    logger.info("Connecting to MongoDB at %s ...", settings.mongodb_uri)
    _client = AsyncIOMotorClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=5000,
    )
    _db = _client[settings.mongodb_db_name]

    # Verify connectivity
    await _client.admin.command("ping")
    logger.info("MongoDB connected. Database: %s", settings.mongodb_db_name)

    await _ensure_indexes()


async def close_mongo_connection() -> None:
    """Close the MongoDB client. Call at application shutdown."""
    global _client, _db
    if _client:
        _client.close()
        _client = None
        _db = None
        logger.info("MongoDB connection closed.")


def get_db() -> AsyncIOMotorDatabase:
    """Return the active database instance."""
    if _db is None:
        raise RuntimeError(
            "MongoDB is not connected. Call connect_to_mongo() first."
        )
    return _db


async def _ensure_indexes() -> None:
    """Create all required indexes on both collections."""
    db = get_db()

    # ── raw_questions indexes ─────────────────────────────────────────────────
    raw_col = db["raw_questions"]
    await raw_col.create_indexes([
        IndexModel(
            [("subject", ASCENDING), ("topic", ASCENDING), ("review_status", ASCENDING)],
            name="idx_subject_topic_status",
        ),
        IndexModel(
            [("created_at", DESCENDING)],
            name="idx_created_at_desc",
        ),
    ])

    # ── question_bank indexes ─────────────────────────────────────────────────
    bank_col = db["question_bank"]
    await bank_col.create_indexes([
        IndexModel(
            [("subject", ASCENDING), ("difficulty", ASCENDING), ("bloom_level", ASCENDING)],
            name="idx_subject_difficulty_bloom",
        ),
        IndexModel(
            [("approved_at", DESCENDING)],
            name="idx_approved_at_desc",
        ),
    ])

    logger.info("MongoDB indexes ensured on raw_questions and question_bank.")


async def ping_mongodb() -> bool:
    """Health check: returns True if MongoDB is reachable."""
    global _client
    if _client is None:
        return False
    try:
        await _client.admin.command("ping")
        return True
    except Exception:
        return False
