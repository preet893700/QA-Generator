"""
services/question_generator.py
Top-level orchestration service: input → RAG → validate → dedup →
faithfulness → save to MongoDB. Handles "mixed" question types.
"""
import logging
import time
from typing import Any, Dict, List, Tuple, Union

from config.settings import get_settings
from database.repository import get_existing_question_texts, save_questions
from rag.rag_pipeline import run_rag_pipeline
from services.deduplicator import deduplicate_questions
from services.faithfulness_checker import check_faithfulness
from services.validator import (
    DescriptiveQuestion,
    MCQQuestion,
    validate_questions_with_report,
)

logger = logging.getLogger(__name__)


def _build_generation_warnings(
    requested_count: int,
    raw_generated: int,
    validated_count: int,
    retrieval_metadata: Dict[str, Any],
) -> List[str]:
    """Summarize weak spots in the generation pipeline for UI transparency."""
    warnings: List[str] = []
    if raw_generated < requested_count:
        warnings.append(
            f"LLM returned {raw_generated} questions for a request of {requested_count}."
        )
    if validated_count < raw_generated:
        warnings.append(
            f"{raw_generated - validated_count} generated questions failed schema validation."
        )

    chunks = retrieval_metadata.get("chunks", [])
    if chunks and len(chunks) < 5:
        warnings.append(
            f"Only {len(chunks)} retrieval chunks were sent to the generator."
        )

    rerank_scores = [
        float(chunk.get("rerank_score", 0.0))
        for chunk in chunks
        if chunk.get("rerank_score") is not None
    ]
    if rerank_scores and max(rerank_scores) < 3.0:
        warnings.append(
            "Retrieved context had weak rerank relevance, so topic drift is more likely."
        )
    return warnings


def _question_to_db_dict(
    q: Union[MCQQuestion, DescriptiveQuestion],
    subject: str,
    topic: str,
    source_document: str,
    retrieval_chunks: List[str],
    model_used: str,
    rerank_scores: List[float],
    generation_latency_ms: int,
) -> Dict[str, Any]:
    """Convert a validated Pydantic question to a MongoDB-ready dict."""
    base: Dict[str, Any] = {
        "question_text": q.question,
        "type": q.type,
        "difficulty": q.difficulty,
        "bloom_level": q.bloom_level,
        "subject": subject,
        "topic": topic,
        "tags": q.tags,
        "source_document": source_document,
        "retrieval_chunks": retrieval_chunks,
        "faithfulness_score": 1.0,  # passed faithfulness check
        "review_status": "pending",
        "generation_metadata": {
            "model_used": model_used,
            "retrieval_scores": [],
            "rerank_scores": rerank_scores,
            "generation_latency_ms": generation_latency_ms,
        },
    }

    if isinstance(q, MCQQuestion):
        base["options"] = q.options.model_dump()
        base["answer"] = q.answer
        base["explanation"] = q.explanation
        base["expected_answer_points"] = None
        base["model_answer"] = None
    else:  # DescriptiveQuestion
        base["options"] = None
        base["answer"] = None
        base["explanation"] = None
        base["expected_answer_points"] = q.expected_answer_points
        base["model_answer"] = q.model_answer

    return base


async def generate_questions(
    subject: str,
    topic: str,
    difficulty: str,
    num_questions: int,
    question_type: str,  # "MCQ" | "descriptive" | "mixed"
) -> Dict[str, Any]:
    """
    Full question generation pipeline with dedup and faithfulness guards.

    Args:
        subject:        e.g. "Physics"
        topic:          e.g. "Newton's Laws of Motion"
        difficulty:     "easy" | "medium" | "hard"
        num_questions:  Total questions to generate (1-20)
        question_type:  "MCQ" | "descriptive" | "mixed"

    Returns:
        Dict with:
            questions          – final saved question dicts (pending review)
            retrieval_metadata – chunk provenance info
            generation_id      – first inserted MongoDB ID
            total_generated    – from LLM
            total_saved        – after dedup + faithfulness
            dedup_rejected     – count of dedup rejections
            faithfulness_rejected – count of faithfulness rejections
    """
    settings = get_settings()
    start_ts = time.monotonic()

    # ── Determine split for "mixed" type ──────────────────────────────────────
    types_to_run: List[Tuple[str, int]] = []
    if question_type.lower() == "mixed":
        mcq_n = num_questions // 2
        desc_n = num_questions - mcq_n
        types_to_run = [("MCQ", mcq_n), ("descriptive", desc_n)]
    else:
        types_to_run = [(question_type, num_questions)]

    all_validated: List[Union[MCQQuestion, DescriptiveQuestion]] = []
    all_retrieval_meta: Dict[str, Any] = {}
    all_contexts: List[str] = []
    all_retrieved_docs_meta: List[Dict[str, Any]] = []
    validation_rejected_log: List[Dict[str, Any]] = []
    raw_generated_total = 0

    # ── Run RAG for each question type ────────────────────────────────────────
    for q_type, q_count in types_to_run:
        if q_count == 0:
            continue

        logger.info("Running RAG for type=%s, count=%d", q_type, q_count)
        rag_result = run_rag_pipeline(
            subject=subject,
            topic=topic,
            difficulty=difficulty,
            num_questions=q_count,
            question_type=q_type,
        )

        raw_questions = rag_result["questions"]
        raw_generated_total += len(raw_questions)
        context = rag_result["context"]
        retrieval_meta = rag_result["retrieval_metadata"]
        docs = rag_result["retrieved_docs"]

        all_contexts.append(context)
        all_retrieval_meta[q_type] = retrieval_meta
        all_retrieved_docs_meta.extend(retrieval_meta.get("chunks", []))

        # Validate
        validated, rejected_log = validate_questions_with_report(
            raw_questions,
            q_type,
            difficulty,
        )
        all_validated.extend(validated)
        validation_rejected_log.extend(rejected_log)

    total_generated = raw_generated_total
    validated_count = len(all_validated)
    combined_context = "\n\n".join(all_contexts)

    # ── Fetch existing for dedup ──────────────────────────────────────────────
    existing_texts = await get_existing_question_texts(subject, topic)

    # ── Deduplication ─────────────────────────────────────────────────────────
    unique_questions, dedup_rejected_log = deduplicate_questions(
        all_validated,
        existing_texts,
        threshold=settings.dedup_similarity_threshold,
    )
    dedup_rejected = len(dedup_rejected_log)

    # ── Faithfulness check ────────────────────────────────────────────────────
    faithful_questions, faith_discarded_log = check_faithfulness(
        unique_questions,
        combined_context,
        enabled=settings.faithfulness_check_enabled,
    )
    faithfulness_rejected = len(faith_discarded_log)
    warnings = _build_generation_warnings(
        requested_count=num_questions,
        raw_generated=raw_generated_total,
        validated_count=validated_count,
        retrieval_metadata=all_retrieval_meta.get("MCQ")
        or all_retrieval_meta.get("descriptive")
        or {},
    )

    discarded_questions: List[Dict[str, Any]] = []
    discarded_questions.extend(validation_rejected_log)
    discarded_questions.extend(
        {
            "stage": "deduplication",
            "question_text": item.get("rejected_question", ""),
            "reason": (
                "Too similar to an existing question "
                f"(similarity={item.get('similarity_score', 0.0)})."
            ),
            "matched_existing": item.get("matched_existing", ""),
        }
        for item in dedup_rejected_log
    )
    discarded_questions.extend(
        {
            "stage": "faithfulness",
            "question_text": item.get("discarded_question", ""),
            "reason": item.get("reason", "Not supported by retrieved context."),
        }
        for item in faith_discarded_log
    )

    if not faithful_questions:
        logger.warning("All questions were filtered out by dedup/faithfulness.")
        return {
            "questions": [],
            "retrieval_metadata": all_retrieval_meta,
            "generation_id": "",
            "total_generated": total_generated,
            "raw_generated": raw_generated_total,
            "validated_count": validated_count,
            "total_saved": 0,
            "dedup_rejected": dedup_rejected,
            "faithfulness_rejected": faithfulness_rejected,
            "validation_rejected": len(validation_rejected_log),
            "warnings": warnings,
            "discarded_questions": discarded_questions,
        }

    # ── Build DB dicts ────────────────────────────────────────────────────────
    latency_ms = int((time.monotonic() - start_ts) * 1000)
    source_docs = {
        chunk.get("source", "") for chunk in all_retrieved_docs_meta
    }
    source_document = ", ".join(s for s in source_docs if s)
    retrieval_chunk_ids = [
        str(chunk.get("chunk_index", "")) for chunk in all_retrieved_docs_meta
    ]
    rerank_scores = [
        float(chunk.get("rerank_score", 0.0)) for chunk in all_retrieved_docs_meta
    ]

    db_dicts: List[Dict[str, Any]] = [
        _question_to_db_dict(
            q=q,
            subject=subject,
            topic=topic,
            source_document=source_document,
            retrieval_chunks=retrieval_chunk_ids,
            model_used=settings.groq_model,
            rerank_scores=rerank_scores,
            generation_latency_ms=latency_ms,
        )
        for q in faithful_questions
    ]

    # ── Save to MongoDB ───────────────────────────────────────────────────────
    inserted_ids = await save_questions(db_dicts)
    generation_id = inserted_ids[0] if inserted_ids else ""

    # Attach _id to return dicts
    for d, oid in zip(db_dicts, inserted_ids):
        d["_id"] = oid

    logger.info(
        "Generation complete: %d generated → %d saved (dedup=%d, faith=%d) in %dms",
        total_generated, len(faithful_questions),
        dedup_rejected, faithfulness_rejected, latency_ms,
    )

    return {
        "questions": db_dicts,
        "retrieval_metadata": all_retrieval_meta,
        "generation_id": generation_id,
        "total_generated": total_generated,
        "raw_generated": raw_generated_total,
        "validated_count": validated_count,
        "total_saved": len(faithful_questions),
        "dedup_rejected": dedup_rejected,
        "faithfulness_rejected": faithfulness_rejected,
        "validation_rejected": len(validation_rejected_log),
        "warnings": warnings,
        "discarded_questions": discarded_questions,
    }
