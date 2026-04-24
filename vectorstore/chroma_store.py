"""
vectorstore/chroma_store.py
Persistent ChromaDB setup with cosine similarity, metadata filtering,
upsert, filtered search, and source deletion.
"""
import logging
import uuid
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
# langchain-chroma is the actively maintained successor to langchain_community.vectorstores.Chroma
try:
    from langchain_chroma import Chroma
except ImportError:
    from langchain_community.vectorstores import Chroma  # fallback for older installs
from langchain_core.documents import Document

from config.settings import get_settings
from embeddings.embedder import get_embedder

logger = logging.getLogger(__name__)

_chroma_store_instance: Optional["ChromaStore"] = None


class ChromaStore:
    """
    Wrapper around ChromaDB providing:
    - Persistent storage at configured path
    - Cosine similarity
    - Metadata-filtered vector search
    - Upsert and delete operations
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._persist_dir = settings.chroma_persist_dir
        self._collection_name = settings.chroma_collection_name
        self._embedder = get_embedder()

        logger.info(
            "Initialising ChromaDB at '%s', collection '%s'.",
            self._persist_dir,
            self._collection_name,
        )

        self._client = chromadb.PersistentClient(
            path=self._persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )

        # Ensure collection exists with cosine similarity
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        # LangChain Chroma wrapper for retriever compatibility
        self._langchain_store = Chroma(
            client=self._client,
            collection_name=self._collection_name,
            embedding_function=self._embedder,
        )

        logger.info(
            "ChromaDB ready. Documents in collection: %d",
            self._collection.count(),
        )

    # ── Public API ────────────────────────────────────────────────────────────

    def upsert(self, documents: List[Document]) -> int:
        """
        Upsert a list of LangChain Documents into ChromaDB.
        Generates deterministic IDs from source + section + chunk indices
        to allow idempotent re-ingestion.

        Returns:
            Number of documents upserted.
        """
        if not documents:
            return 0

        texts: List[str] = []
        embeddings: List[List[float]] = []
        metadatas: List[Dict[str, Any]] = []
        ids: List[str] = []

        batch_texts = [doc.page_content for doc in documents]
        batch_embeddings = self._embedder.embed_documents(batch_texts)

        for doc, embedding in zip(documents, batch_embeddings):
            meta = doc.metadata.copy()
            # Sanitise metadata: ChromaDB only supports str/int/float/bool
            sanitised_meta = {
                k: (str(v) if not isinstance(v, (str, int, float, bool)) else v)
                for k, v in meta.items()
            }

            # Deterministic ID to allow idempotent upserts
            id_source = (
                f"{meta.get('source_document', 'unknown')}_"
                f"{meta.get('section_index', 0)}_"
                f"{meta.get('chunk_index', 0)}"
            )
            doc_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, id_source))

            texts.append(doc.page_content)
            embeddings.append(embedding)
            metadatas.append(sanitised_meta)
            ids.append(doc_id)

        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

        logger.info("Upserted %d documents into ChromaDB.", len(documents))
        return len(documents)

    def filtered_search(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = 10,
    ) -> List[Document]:
        """
        Perform a vector similarity search with optional metadata pre-filtering.

        Args:
            query:   The query string to embed and search.
            filters: ChromaDB `where` clause dict, e.g. {"subject": "Physics"}
            top_k:   Number of results to return.

        Returns:
            List of LangChain Documents ordered by similarity.
        """
        query_embedding = self._embedder.embed_query(query)

        where_clause = self._build_where_clause(filters)

        query_kwargs: Dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": min(top_k, max(1, self._collection.count())),
            "include": ["documents", "metadatas", "distances"],
        }
        if where_clause:
            query_kwargs["where"] = where_clause

        try:
            results = self._collection.query(**query_kwargs)
        except Exception as exc:
            logger.error("ChromaDB query failed: %s", exc)
            return []

        documents: List[Document] = []
        for text, meta, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            doc = Document(
                page_content=text,
                metadata={
                    **meta,
                    "vector_score": float(1.0 - distance),  # cosine similarity
                },
            )
            documents.append(doc)

        logger.debug(
            "ChromaDB returned %d results for query (filters=%s).",
            len(documents),
            filters,
        )
        return documents

    def delete_by_source(self, source_document: str) -> int:
        """Delete all chunks from a specific source document."""
        try:
            existing = self._collection.get(
                where={"source_document": source_document},
                include=["documents"],
            )
            ids_to_delete = existing["ids"]
            if ids_to_delete:
                self._collection.delete(ids=ids_to_delete)
                logger.info(
                    "Deleted %d chunks for source '%s'.",
                    len(ids_to_delete),
                    source_document,
                )
            return len(ids_to_delete)
        except Exception as exc:
            logger.error("Failed to delete by source '%s': %s", source_document, exc)
            return 0

    def get_langchain_retriever(
        self,
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = 10,
    ):
        """
        Return a LangChain VectorStoreRetriever with optional metadata filtering.
        NOTE: hybrid_retriever.py uses filtered_search() directly rather than this
        retriever, so this method exists only for optional LangChain chain compatibility.
        """
        search_kwargs: Dict[str, Any] = {"k": top_k}
        where_clause = self._build_where_clause(filters)
        if where_clause:
            search_kwargs["filter"] = where_clause

        return self._langchain_store.as_retriever(
            search_type="similarity",
            search_kwargs=search_kwargs,
        )

    def get_all_documents(self) -> List[Document]:
        """Retrieve all documents — used to build the BM25 index."""
        try:
            data = self._collection.get(include=["documents", "metadatas"])
            docs: List[Document] = []
            for text, meta in zip(data["documents"], data["metadatas"]):
                docs.append(Document(page_content=text, metadata=meta or {}))
            return docs
        except Exception as exc:
            logger.error("Failed to fetch all documents: %s", exc)
            return []

    def count(self) -> int:
        return self._collection.count()

    # ── Internal helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _build_where_clause(
        filters: Optional[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        """
        Build a ChromaDB-compatible where clause from a filters dict.
        Supports single-key and multi-key ($and) filters.
        """
        if not filters:
            return None

        clean = {k: v for k, v in filters.items() if v is not None}
        if not clean:
            return None

        if len(clean) == 1:
            key, val = next(iter(clean.items()))
            return {key: {"$eq": val}}

        # Multiple filters → use $and
        return {
            "$and": [{k: {"$eq": v}} for k, v in clean.items()]
        }


def get_chroma_store() -> ChromaStore:
    """Return the singleton ChromaStore instance."""
    global _chroma_store_instance
    if _chroma_store_instance is None:
        _chroma_store_instance = ChromaStore()
    return _chroma_store_instance
