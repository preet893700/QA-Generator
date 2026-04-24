"""
retrieval/retrieval_pipeline.py
Full retrieval pipeline:
  1. Build metadata filter from user inputs
  2. Hybrid search (BM25 + vector)
  3. Fallback filter relaxation if insufficient results
  4. CrossEncoder reranking
  5. Return top-k chunks with full metadata
"""
import logging
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document

from config.settings import get_settings
from retrieval.hybrid_retriever import hybrid_search
from retrieval.reranker import rerank_documents

logger = logging.getLogger(__name__)


class RetrievalError(Exception):
    """Raised when the retrieval pipeline cannot find sufficient context."""


def _build_metadata_filter(
    subject: str,
    difficulty: Optional[str] = None,
    bloom_level: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Build a ChromaDB-compatible metadata filter dict.
    Always includes subject; optionally adds difficulty and bloom_level.
    """
    filters: Dict[str, Any] = {"subject": subject}
    if difficulty:
        filters["difficulty_hint"] = difficulty.lower()
    if bloom_level:
        filters["bloom_level"] = bloom_level
    return filters


def _bloom_level_from_question_type(question_type: str) -> Optional[str]:
    """
    Heuristic: map question type to an appropriate Bloom level filter.
    MCQ → can be any level (no filter)
    Descriptive → prefer Understand / Analyze
    """
    if question_type.lower() == "descriptive":
        return None  # we won't pre-filter; reranker handles quality
    return None


def run_retrieval_pipeline(
    query: str,
    subject: str,
    difficulty: Optional[str] = None,
    question_type: Optional[str] = None,
    top_k_retrieval: Optional[int] = None,
    top_k_rerank: Optional[int] = None,
) -> List[Document]:
    """
    Execute the full retrieval pipeline with filter-relaxation fallback.

    Pipeline:
    ─────────────────────────────────────────────────────────────────
    Attempt 1: subject + difficulty + bloom_level filter
    Attempt 2: subject + difficulty (relax bloom)
    Attempt 3: subject only (relax difficulty)
    Attempt 4: no filter (last resort — still reranks by subject query)
    ─────────────────────────────────────────────────────────────────
    Each attempt: hybrid search → check count → rerank → return top-k

    Args:
        query:           The semantic search query (usually topic + difficulty).
        subject:         Exact subject label to filter by.
        difficulty:      Optional difficulty hint ("easy"|"medium"|"hard").
        question_type:   Question type for bloom level inference.
        top_k_retrieval: Candidates before reranking (default from settings).
        top_k_rerank:    Final results after reranking (default from settings).

    Returns:
        Top-k reranked Document list.

    Raises:
        RetrievalError: If no sufficient context can be found.
    """
    settings = get_settings()
    k_retrieval = top_k_retrieval or settings.top_k_retrieval
    k_rerank = top_k_rerank or settings.top_k_after_rerank
    min_results = settings.min_retrieval_results

    bloom_level = _bloom_level_from_question_type(question_type or "")

    # ── Attempt 1: Full filter (subject + difficulty + bloom) ─────────────────
    filters = _build_metadata_filter(subject, difficulty, bloom_level)
    logger.info("Retrieval attempt 1 — filters: %s", filters)
    docs = hybrid_search(query=query, filters=filters, top_k=k_retrieval)

    if len(docs) >= min_results:
        logger.info("Attempt 1 succeeded: %d docs retrieved.", len(docs))
        return rerank_documents(query, docs, top_k=k_rerank)

    # ── Attempt 2: Relax bloom_level ──────────────────────────────────────────
    if bloom_level:
        filters2 = _build_metadata_filter(subject, difficulty, bloom_level=None)
        logger.warning(
            "Attempt 1 returned %d docs (< %d). Attempt 2 — relaxing bloom. filters: %s",
            len(docs), min_results, filters2,
        )
        docs = hybrid_search(query=query, filters=filters2, top_k=k_retrieval)
        if len(docs) >= min_results:
            logger.info("Attempt 2 succeeded: %d docs.", len(docs))
            return rerank_documents(query, docs, top_k=k_rerank)

    # ── Attempt 3: Relax difficulty ───────────────────────────────────────────
    if difficulty:
        filters3 = _build_metadata_filter(subject, difficulty=None, bloom_level=None)
        logger.warning(
            "Attempt 2 returned %d docs. Attempt 3 — subject-only filter: %s",
            len(docs), filters3,
        )
        docs = hybrid_search(query=query, filters=filters3, top_k=k_retrieval)
        if len(docs) >= min_results:
            logger.info("Attempt 3 succeeded: %d docs.", len(docs))
            return rerank_documents(query, docs, top_k=k_rerank)

    # ── Attempt 4: No filter (full corpus BM25 + vector, rerank by query) ────
    logger.warning(
        "Attempt 3 returned %d docs. Attempt 4 — no metadata filter (last resort).",
        len(docs),
    )
    docs = hybrid_search(query=query, filters=None, top_k=k_retrieval)
    if len(docs) >= min_results:
        logger.info("Attempt 4 (no filter) succeeded: %d docs.", len(docs))
        return rerank_documents(query, docs, top_k=k_rerank)

    # ── All attempts failed ───────────────────────────────────────────────────
    logger.error(
        "All retrieval attempts failed for subject='%s', query='%s'. "
        "Last doc count: %d",
        subject, query, len(docs),
    )
    raise RetrievalError(
        f"Insufficient context retrieved for subject='{subject}', query='{query}'. "
        f"Only {len(docs)} documents found (minimum required: {min_results}). "
        "Please ingest more documents for this subject."
    )
