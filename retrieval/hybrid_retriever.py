"""
retrieval/hybrid_retriever.py
Hybrid retrieval: BM25 (weight 0.4) + ChromaDB vector (weight 0.6).
Uses Reciprocal Rank Fusion (RRF) to merge results — no dependency
on langchain.retrievers.EnsembleRetriever (unstable import path across versions).
"""
import logging
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document

from config.settings import get_settings
from retrieval.bm25_retriever import build_bm25_retriever, get_bm25_retriever
from vectorstore.chroma_store import get_chroma_store

logger = logging.getLogger(__name__)

# Standard RRF constant from the Cormack et al. paper
_RRF_K = 60


def _matches_filters(doc: Document, filters: Optional[Dict[str, Any]]) -> bool:
    """Apply exact-match metadata filters to a retrieved document."""
    if not filters:
        return True
    metadata = doc.metadata or {}
    return all(metadata.get(key) == value for key, value in filters.items())


def _reciprocal_rank_fusion(
    ranked_lists: List[List[Document]],
    weights: List[float],
    top_k: int,
) -> List[Document]:
    """
    Merge multiple ranked document lists using Weighted Reciprocal Rank Fusion.

    RRF score = sum_i( weight_i / (k + rank_i) )

    Documents are identified by a fingerprint of their first 200 chars.

    Args:
        ranked_lists: One list per retriever, each pre-sorted by relevance.
        weights:      One weight per retriever (should sum to 1.0).
        top_k:        Max documents to return after merge.

    Returns:
        Merged, deduplicated, RRF-scored Document list (descending score).
    """
    scores: Dict[str, float] = {}
    docs_by_key: Dict[str, Document] = {}

    for ranked_list, weight in zip(ranked_lists, weights):
        for rank, doc in enumerate(ranked_list, start=1):
            key = doc.page_content[:200]
            rrf_contribution = weight / (_RRF_K + rank)
            scores[key] = scores.get(key, 0.0) + rrf_contribution
            if key not in docs_by_key:
                docs_by_key[key] = doc

    sorted_keys = sorted(scores, key=scores.__getitem__, reverse=True)
    result: List[Document] = []
    for key in sorted_keys[:top_k]:
        doc = docs_by_key[key]
        doc.metadata["rrf_score"] = round(scores[key], 6)
        result.append(doc)

    return result


def hybrid_search(
    query: str,
    filters: Optional[Dict[str, Any]] = None,
    top_k: int = 10,
) -> List[Document]:
    """
    Run hybrid BM25 + vector search and merge via Weighted RRF.

    - BM25 searches the full corpus (no metadata filtering at BM25 level).
    - ChromaDB vector search applies metadata pre-filtering.
    - Results are merged using Weighted RRF and deduplicated.

    Args:
        query:   The search query string.
        filters: Optional metadata filters applied to ChromaDB side only.
        top_k:   How many candidates each retriever should fetch.

    Returns:
        List of LangChain Documents ordered by RRF score (descending),
        deduplicated, max top_k items.
    """
    settings = get_settings()
    bm25_weight = settings.bm25_weight
    vector_weight = settings.vector_weight

    # ── BM25 retrieval ────────────────────────────────────────────────────────
    bm25_candidate_k = max(top_k, top_k * 5)
    bm25_retriever = get_bm25_retriever(top_k=bm25_candidate_k)
    if bm25_retriever is None:
        logger.warning("BM25 index not initialised — rebuilding from ChromaDB corpus.")
        chroma_store = get_chroma_store()
        all_docs = chroma_store.get_all_documents()
        bm25_retriever = build_bm25_retriever(
            all_docs,
            top_k=bm25_candidate_k,
            force_rebuild=True,
        )

    bm25_retriever.k = bm25_candidate_k
    bm25_docs: List[Document] = []
    try:
        bm25_docs = [
            doc
            for doc in bm25_retriever.invoke(query)
            if _matches_filters(doc, filters)
        ][:top_k]
    except Exception as exc:
        logger.warning("BM25 retrieval failed: %s", exc)

    # ── ChromaDB vector retrieval (with metadata filter) ──────────────────────
    chroma_store = get_chroma_store()
    vector_docs: List[Document] = []
    try:
        vector_docs = chroma_store.filtered_search(
            query=query,
            filters=filters,
            top_k=top_k,
        )
    except Exception as exc:
        logger.warning("ChromaDB vector retrieval failed: %s", exc)

    logger.debug(
        "BM25: %d docs | Vector: %d docs | filters=%s",
        len(bm25_docs), len(vector_docs), filters,
    )

    # If one source is empty, return the other directly
    if not bm25_docs and not vector_docs:
        return []
    if not bm25_docs:
        return vector_docs[:top_k]
    if not vector_docs:
        return bm25_docs[:top_k]

    # ── Weighted RRF merge ────────────────────────────────────────────────────
    merged = _reciprocal_rank_fusion(
        ranked_lists=[bm25_docs, vector_docs],
        weights=[bm25_weight, vector_weight],
        top_k=top_k,
    )

    logger.info(
        "Hybrid RRF: BM25(%d) + Vector(%d) → %d merged (query='%s...', filters=%s)",
        len(bm25_docs), len(vector_docs), len(merged), query[:50], filters,
    )
    return merged
