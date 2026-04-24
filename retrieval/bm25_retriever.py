"""
retrieval/bm25_retriever.py
BM25 retriever backed by rank_bm25.  Persists the index to disk
so it survives restarts, and rebuilds automatically on new ingestion.
"""
import logging
import os
import pickle
from typing import List, Optional

from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document

from config.settings import get_settings

logger = logging.getLogger(__name__)

_bm25_retriever_instance: Optional[BM25Retriever] = None


def _load_index_from_disk(index_path: str) -> Optional[BM25Retriever]:
    """Load a pickled BM25Retriever from disk if it exists."""
    if not os.path.exists(index_path):
        return None
    try:
        with open(index_path, "rb") as f:
            retriever: BM25Retriever = pickle.load(f)
        logger.info("BM25 index loaded from disk: %s", index_path)
        return retriever
    except Exception as exc:
        logger.warning("Failed to load BM25 index from disk (%s): %s", index_path, exc)
        return None


def _save_index_to_disk(retriever: BM25Retriever, index_path: str) -> None:
    """Persist a BM25Retriever to disk via pickle."""
    try:
        with open(index_path, "wb") as f:
            pickle.dump(retriever, f)
        logger.info("BM25 index saved to disk: %s", index_path)
    except Exception as exc:
        logger.error("Failed to save BM25 index to disk: %s", exc)


def build_bm25_retriever(
    documents: List[Document],
    top_k: int = 10,
    force_rebuild: bool = False,
) -> BM25Retriever:
    """
    Build (or reload) a BM25Retriever from a list of LangChain Documents.

    - If a persisted index exists and force_rebuild=False, loads from disk.
    - Otherwise, builds fresh from `documents` and saves to disk.

    Args:
        documents:     Full corpus of documents (from ChromaDB get_all_documents).
        top_k:         Number of results to return per query.
        force_rebuild: Force index rebuild even if a cached version exists.

    Returns:
        A configured BM25Retriever.
    """
    global _bm25_retriever_instance
    settings = get_settings()
    index_path = settings.bm25_index_path

    if not force_rebuild:
        cached = _load_index_from_disk(index_path)
        if cached is not None:
            cached.k = top_k
            _bm25_retriever_instance = cached
            return cached

    if not documents:
        logger.warning("No documents provided for BM25 index — returning empty retriever.")
        # Return an empty retriever with a dummy document to avoid downstream errors
        dummy = Document(page_content="placeholder", metadata={})
        retriever = BM25Retriever.from_documents([dummy], k=top_k)
        _bm25_retriever_instance = retriever
        return retriever

    logger.info("Building BM25 index from %d documents...", len(documents))
    retriever = BM25Retriever.from_documents(documents, k=top_k)
    retriever.k = top_k
    _save_index_to_disk(retriever, index_path)
    _bm25_retriever_instance = retriever
    logger.info("BM25 index built successfully.")
    return retriever


def get_bm25_retriever(top_k: int = 10) -> Optional[BM25Retriever]:
    """
    Return the in-memory BM25 retriever if already built, else load from disk.
    Returns None if neither is available (index not yet initialised).
    """
    global _bm25_retriever_instance
    if _bm25_retriever_instance is not None:
        _bm25_retriever_instance.k = top_k
        return _bm25_retriever_instance

    settings = get_settings()
    cached = _load_index_from_disk(settings.bm25_index_path)
    if cached is not None:
        cached.k = top_k
        _bm25_retriever_instance = cached
    return cached


def invalidate_bm25_index() -> None:
    """
    Remove the persisted BM25 index from disk (called before rebuild).
    """
    global _bm25_retriever_instance
    _bm25_retriever_instance = None
    settings = get_settings()
    if os.path.exists(settings.bm25_index_path):
        os.remove(settings.bm25_index_path)
        logger.info("BM25 index invalidated.")
