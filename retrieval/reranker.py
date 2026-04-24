"""
retrieval/reranker.py
CrossEncoder reranking using cross-encoder/ms-marco-MiniLM-L-6-v2.
Attaches rerank_score to each document's metadata.
"""
import logging
from typing import List, Optional, Tuple

from langchain_core.documents import Document
from sentence_transformers import CrossEncoder

from config.settings import get_settings

logger = logging.getLogger(__name__)

_reranker_instance: Optional[CrossEncoder] = None


def get_reranker() -> CrossEncoder:
    """Return a cached CrossEncoder reranker instance."""
    global _reranker_instance
    if _reranker_instance is None:
        settings = get_settings()
        logger.info("Loading reranker model: %s", settings.reranker_model)
        _reranker_instance = CrossEncoder(
            settings.reranker_model,
            max_length=512,
            device="cpu",
        )
        logger.info("Reranker model loaded.")
    return _reranker_instance


def rerank_documents(
    query: str,
    documents: List[Document],
    top_k: int = 3,
) -> List[Document]:
    """
    Rerank documents against a query using a CrossEncoder model.

    The CrossEncoder scores each (query, document) pair jointly,
    giving much better relevance judgment than bi-encoder cosine similarity.

    Args:
        query:     The original query string.
        documents: Candidate documents to rerank.
        top_k:     Number of top documents to return after reranking.

    Returns:
        Top-k documents sorted by descending rerank score,
        with 'rerank_score' added to each document's metadata.
    """
    if not documents:
        return []

    if len(documents) == 1:
        documents[0].metadata["rerank_score"] = 1.0
        return documents

    reranker = get_reranker()

    # Build (query, passage) pairs for the CrossEncoder
    pairs: List[Tuple[str, str]] = [
        (query, doc.page_content) for doc in documents
    ]

    try:
        scores: List[float] = reranker.predict(pairs).tolist()
    except Exception as exc:
        logger.error("CrossEncoder prediction failed: %s", exc)
        # Fallback: return top_k unchanged with placeholder scores
        for doc in documents:
            doc.metadata["rerank_score"] = 0.0
        return documents[:top_k]

    # Attach scores and sort descending
    scored_docs: List[Tuple[float, Document]] = []
    for score, doc in zip(scores, documents):
        doc.metadata["rerank_score"] = round(float(score), 4)
        scored_docs.append((score, doc))

    scored_docs.sort(key=lambda x: x[0], reverse=True)
    top_docs = [doc for _, doc in scored_docs[:top_k]]

    logger.info(
        "Reranking: %d candidates → top %d selected. Scores: %s",
        len(documents),
        len(top_docs),
        [round(s, 3) for s, _ in scored_docs[:top_k]],
    )
    return top_docs
