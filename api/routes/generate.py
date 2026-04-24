"""
api/routes/generate.py
POST /api/v1/generate — Generate questions via RAG pipeline.
"""
import logging

from fastapi import APIRouter, HTTPException

from database.schemas import GenerateRequest, GenerateResponse
from services.question_generator import generate_questions

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["Generation"])


@router.post("/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest) -> GenerateResponse:
    """
    Generate questions via the full RAG pipeline.

    Accepts:
        subject, topic, difficulty, num_questions, question_type

    Returns:
        Generated questions (pending review), retrieval metadata, counts.
    """
    logger.info(
        "Generate request: subject=%s, topic=%s, difficulty=%s, type=%s, n=%d",
        request.subject,
        request.topic,
        request.difficulty,
        request.question_type,
        request.num_questions,
    )

    try:
        result = await generate_questions(
            subject=request.subject,
            topic=request.topic,
            difficulty=request.difficulty,
            num_questions=request.num_questions,
            question_type=request.question_type,
        )
    except ValueError as exc:
        # RetrievalError or validation error — 422
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.exception("Unexpected error during generation: %s", exc)
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(exc)}")

    return GenerateResponse(
        questions=result["questions"],
        retrieval_metadata=result["retrieval_metadata"],
        generation_id=result["generation_id"],
        total_generated=result["total_generated"],
        raw_generated=result["raw_generated"],
        validated_count=result["validated_count"],
        total_saved=result["total_saved"],
        dedup_rejected=result["dedup_rejected"],
        faithfulness_rejected=result["faithfulness_rejected"],
        validation_rejected=result["validation_rejected"],
        warnings=result["warnings"],
        discarded_questions=result["discarded_questions"],
    )
