"""
api/routes/questions.py
GET  /api/v1/questions       — Paginated list from raw_questions
GET  /api/v1/questions/bank  — Paginated list from question_bank
PATCH /api/v1/questions/{id}/approve — Move to question_bank
PATCH /api/v1/questions/{id}/reject  — Mark rejected
"""
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from database.repository import (
    approve_question,
    get_bank_questions,
    get_bank_stats,
    get_questions,
    reject_question,
)
from database.schemas import QuestionListResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/questions", tags=["Questions"])


@router.get("", response_model=QuestionListResponse)
async def list_questions(
    subject: Optional[str] = Query(None),
    topic: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None, pattern="^(easy|medium|hard)$"),
    review_status: Optional[str] = Query("pending", pattern="^(pending|approved|rejected)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> QuestionListResponse:
    """Return a paginated list of questions from raw_questions."""
    result = await get_questions(
        subject=subject,
        topic=topic,
        difficulty=difficulty,
        review_status=review_status,
        page=page,
        page_size=page_size,
    )
    return QuestionListResponse(**result)


@router.get("/bank", response_model=QuestionListResponse)
async def list_bank_questions(
    subject: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None, pattern="^(easy|medium|hard)$"),
    bloom_level: Optional[str] = Query(None),
    question_type: Optional[str] = Query(None, pattern="^(MCQ|descriptive)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> QuestionListResponse:
    """Return a paginated list of approved questions from question_bank."""
    result = await get_bank_questions(
        subject=subject,
        difficulty=difficulty,
        bloom_level=bloom_level,
        question_type=question_type,
        page=page,
        page_size=page_size,
    )
    return QuestionListResponse(**result)


@router.get("/bank/stats")
async def bank_stats():
    """Return aggregated statistics from the question_bank."""
    return await get_bank_stats()


@router.patch("/{question_id}/approve")
async def approve(question_id: str):
    """Move a question from raw_questions to question_bank."""
    success = await approve_question(question_id)
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"Question '{question_id}' not found or already processed.",
        )
    return {"status": "approved", "question_id": question_id}


@router.patch("/{question_id}/reject")
async def reject(question_id: str):
    """Mark a question as rejected in raw_questions."""
    success = await reject_question(question_id)
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"Question '{question_id}' not found.",
        )
    return {"status": "rejected", "question_id": question_id}
