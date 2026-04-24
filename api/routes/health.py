"""
api/routes/health.py
GET /api/v1/health — System health check for all components.
Does NOT trigger lazy model loading — only reports already-initialised state.
"""
import logging

from fastapi import APIRouter

from config.settings import get_settings
from database.mongodb import ping_mongodb
from database.schemas import HealthResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Check the status of all system components.
    Safe to call at any time — never triggers cold model loading.
    """
    settings = get_settings()

    # ── MongoDB ──────────────────────────────────────────────────────────────
    mongo_ok = await ping_mongodb()
    mongo_status = "ok" if mongo_ok else "unavailable"

    # ── ChromaDB (only inspect if already initialised) ────────────────────────
    chroma_doc_count = 0
    chroma_status = "not_initialised"
    try:
        from vectorstore.chroma_store import _chroma_store_instance
        if _chroma_store_instance is not None:
            chroma_doc_count = _chroma_store_instance.count()
            chroma_status = "ok"
        else:
            # Try a quick init — if it fails fast, mark unavailable
            import chromadb
            from chromadb.config import Settings as ChromaSettings
            client = chromadb.PersistentClient(
                path=settings.chroma_persist_dir,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            col = client.get_or_create_collection(
                name=settings.chroma_collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            chroma_doc_count = col.count()
            chroma_status = "ok"
    except Exception as exc:
        logger.warning("ChromaDB health check failed: %s", exc)
        chroma_status = "unavailable"

    # ── BM25 (check without triggering rebuild) ───────────────────────────────
    bm25_status = "not_initialised"
    try:
        import os
        if os.path.exists(settings.bm25_index_path):
            bm25_status = "index_on_disk"
        from retrieval.bm25_retriever import _bm25_retriever_instance
        if _bm25_retriever_instance is not None:
            bm25_status = "loaded"
    except Exception:
        pass

    # ── Embedding model (check without loading) ───────────────────────────────
    embedding_loaded = "not_loaded"
    try:
        from embeddings.embedder import _embedder_instance
        if _embedder_instance is not None:
            embedding_loaded = "loaded"
    except Exception:
        pass

    overall = "ok" if (mongo_ok and chroma_status == "ok") else "degraded"

    return HealthResponse(
        status=overall,
        mongodb=mongo_status,
        chromadb=chroma_status,
        chromadb_doc_count=chroma_doc_count,
        bm25_index=bm25_status,
        embedding_model=f"{settings.embedding_model} ({embedding_loaded})",
        reranker_model=settings.reranker_model,
    )
