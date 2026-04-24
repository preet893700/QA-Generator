"""
database/repository.py
Async CRUD operations for raw_questions and question_bank collections.
All operations use motor (async) — no synchronous pymongo calls.
"""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from database.mongodb import get_db

logger = logging.getLogger(__name__)


def _serialize_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Convert ObjectId fields to strings for JSON serialisation."""
    if doc is None:
        return {}
    if "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


# ─────────────────────────────────────────────────────────────────────────────
# raw_questions CRUD
# ─────────────────────────────────────────────────────────────────────────────

async def save_questions(questions: List[Dict[str, Any]]) -> List[str]:
    """
    Insert a batch of question documents into raw_questions.

    Returns:
        List of inserted document ID strings.
    """
    db: AsyncIOMotorDatabase = get_db()
    col = db["raw_questions"]

    if not questions:
        return []

    for q in questions:
        q.setdefault("review_status", "pending")
        q.setdefault("created_at", datetime.utcnow())
        q.pop("_id", None)  # Let MongoDB generate _id

    result = await col.insert_many(questions)
    inserted_ids = [str(oid) for oid in result.inserted_ids]
    logger.info("Saved %d questions to raw_questions.", len(inserted_ids))
    return inserted_ids


async def get_questions(
    subject: Optional[str] = None,
    topic: Optional[str] = None,
    difficulty: Optional[str] = None,
    review_status: Optional[str] = "pending",
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    """
    Paginated fetch from raw_questions with optional filters.

    Returns:
        Dict with keys: questions (list), total, page, page_size, total_pages.
    """
    db: AsyncIOMotorDatabase = get_db()
    col = db["raw_questions"]

    query: Dict[str, Any] = {}
    if subject:
        query["subject"] = subject
    if topic:
        query["topic"] = {"$regex": topic, "$options": "i"}
    if difficulty:
        query["difficulty"] = difficulty
    if review_status:
        query["review_status"] = review_status

    total = await col.count_documents(query)
    skip = (page - 1) * page_size

    cursor = col.find(query).sort("created_at", -1).skip(skip).limit(page_size)
    docs = [_serialize_doc(doc) async for doc in cursor]

    return {
        "questions": docs,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


async def get_question_by_id(question_id: str) -> Optional[Dict[str, Any]]:
    """Fetch a single question from raw_questions by string ID."""
    db: AsyncIOMotorDatabase = get_db()
    try:
        oid = ObjectId(question_id)
    except Exception:
        return None
    doc = await db["raw_questions"].find_one({"_id": oid})
    return _serialize_doc(doc) if doc else None


async def approve_question(question_id: str) -> bool:
    """
    Move a question from raw_questions to question_bank.
    Updates review_status in raw_questions and inserts a copy into question_bank.

    Returns:
        True if successful, False if question not found.
    """
    db: AsyncIOMotorDatabase = get_db()
    raw_col = db["raw_questions"]
    bank_col = db["question_bank"]

    try:
        oid = ObjectId(question_id)
    except Exception:
        logger.error("Invalid ObjectId: %s", question_id)
        return False

    doc = await raw_col.find_one({"_id": oid})
    if not doc:
        logger.warning("Question %s not found in raw_questions.", question_id)
        return False

    if doc.get("review_status") != "pending":
        logger.warning(
            "Question %s is already processed with status=%s.",
            question_id,
            doc.get("review_status"),
        )
        return False

    existing_bank_doc = await bank_col.find_one({"raw_question_id": str(oid)})
    if existing_bank_doc:
        logger.warning(
            "Question %s already exists in question_bank as raw_question_id=%s.",
            question_id,
            existing_bank_doc.get("raw_question_id"),
        )
        return False

    now = datetime.utcnow()

    # Update status in raw_questions
    await raw_col.update_one(
        {"_id": oid},
        {"$set": {"review_status": "approved", "reviewed_at": now}},
    )

    # Insert into question_bank (fresh _id, mark approved)
    bank_doc = dict(doc)
    bank_doc.pop("_id", None)
    bank_doc["review_status"] = "approved"
    bank_doc["reviewed_at"] = now
    bank_doc["approved_at"] = now
    bank_doc["raw_question_id"] = str(oid)

    await bank_col.insert_one(bank_doc)
    logger.info("Question %s approved and moved to question_bank.", question_id)
    return True


async def reject_question(question_id: str) -> bool:
    """
    Mark a question as rejected in raw_questions.

    Returns:
        True if found and updated, False otherwise.
    """
    db: AsyncIOMotorDatabase = get_db()
    try:
        oid = ObjectId(question_id)
    except Exception:
        return False

    result = await db["raw_questions"].update_one(
        {"_id": oid},
        {"$set": {"review_status": "rejected", "reviewed_at": datetime.utcnow()}},
    )
    if result.matched_count == 0:
        return False
    logger.info("Question %s rejected.", question_id)
    return True


async def get_existing_question_texts(subject: str, topic: str) -> List[str]:
    """
    Fetch question texts from raw_questions for deduplication comparison.
    Returns question_text strings for same subject+topic (non-rejected).
    """
    db: AsyncIOMotorDatabase = get_db()
    col = db["raw_questions"]
    query = {
        "subject": subject,
        "topic": {"$regex": topic, "$options": "i"},
        "review_status": {"$ne": "rejected"},
    }
    cursor = col.find(query, {"question_text": 1})
    texts: List[str] = []
    async for doc in cursor:
        text = doc.get("question_text", "")
        if text:
            texts.append(text)
    return texts


# ─────────────────────────────────────────────────────────────────────────────
# question_bank CRUD
# ─────────────────────────────────────────────────────────────────────────────

async def get_bank_questions(
    subject: Optional[str] = None,
    difficulty: Optional[str] = None,
    bloom_level: Optional[str] = None,
    question_type: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    """
    Paginated fetch from question_bank with multi-field filters.
    """
    db: AsyncIOMotorDatabase = get_db()
    col = db["question_bank"]

    query: Dict[str, Any] = {}
    if subject:
        query["subject"] = subject
    if difficulty:
        query["difficulty"] = difficulty
    if bloom_level:
        query["bloom_level"] = bloom_level
    if question_type:
        query["type"] = question_type
    if date_from or date_to:
        date_filter: Dict[str, Any] = {}
        if date_from:
            date_filter["$gte"] = date_from
        if date_to:
            date_filter["$lte"] = date_to
        query["approved_at"] = date_filter

    total = await col.count_documents(query)
    skip = (page - 1) * page_size
    cursor = col.find(query).sort("approved_at", -1).skip(skip).limit(page_size)
    docs = [_serialize_doc(doc) async for doc in cursor]

    return {
        "questions": docs,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


async def get_bank_stats() -> Dict[str, Any]:
    """
    Aggregate statistics from question_bank:
    total, by subject, by difficulty, by type.
    """
    db: AsyncIOMotorDatabase = get_db()
    col = db["question_bank"]

    total = await col.count_documents({})

    pipeline_subject = [{"$group": {"_id": "$subject", "count": {"$sum": 1}}}]
    pipeline_difficulty = [{"$group": {"_id": "$difficulty", "count": {"$sum": 1}}}]
    pipeline_type = [{"$group": {"_id": "$type", "count": {"$sum": 1}}}]

    by_subject: Dict[str, int] = {}
    async for doc in col.aggregate(pipeline_subject):
        by_subject[doc["_id"] or "Unknown"] = doc["count"]

    by_difficulty: Dict[str, int] = {}
    async for doc in col.aggregate(pipeline_difficulty):
        by_difficulty[doc["_id"] or "Unknown"] = doc["count"]

    by_type: Dict[str, int] = {}
    async for doc in col.aggregate(pipeline_type):
        by_type[doc["_id"] or "Unknown"] = doc["count"]

    return {
        "total": total,
        "by_subject": by_subject,
        "by_difficulty": by_difficulty,
        "by_type": by_type,
    }


# ─────────────────────────────────────────────────────────────────────────────
# ingestion_tasks CRUD
# ─────────────────────────────────────────────────────────────────────────────

async def create_ingest_task(task_id: str, filename: str) -> bool:
    """Initialize a record for a new ingestion job."""
    db: AsyncIOMotorDatabase = get_db()
    col = db["ingestion_tasks"]
    task = {
        "task_id": task_id,
        "filename": filename,
        "status": "queued",
        "step": "Starting...",
        "progress": 0,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    await col.insert_one(task)
    return True


async def update_ingest_task(
    task_id: str,
    status: Optional[str] = None,
    step: Optional[str] = None,
    progress: Optional[int] = None,
    result: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
) -> bool:
    """Update progress or final result of an ingestion job."""
    db: AsyncIOMotorDatabase = get_db()
    col = db["ingestion_tasks"]

    update_fields: Dict[str, Any] = {"updated_at": datetime.utcnow()}
    if status:
        update_fields["status"] = status
    if step:
        update_fields["step"] = step
    if progress is not None:
        update_fields["progress"] = progress
    if result:
        update_fields["result"] = result
    if error_message:
        update_fields["error_message"] = error_message

    await col.update_one({"task_id": task_id}, {"$set": update_fields})
    return True


async def get_ingest_task(task_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve an ingestion task by its unique task_id."""
    db: AsyncIOMotorDatabase = get_db()
    col = db["ingestion_tasks"]
    doc = await col.find_one({"task_id": task_id})
    return _serialize_doc(doc) if doc else None
