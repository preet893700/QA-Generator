"""
embeddings/embedder.py
HuggingFace sentence-transformer embedder with caching and batching.
Exposed as a singleton and as a LangChain-compatible Embeddings object.
"""
import logging
import os
from typing import List, Optional

import numpy as np
from langchain_core.embeddings import Embeddings
from sentence_transformers import SentenceTransformer

from config.settings import get_settings

logger = logging.getLogger(__name__)

_embedder_instance: Optional["HFEmbedder"] = None


class HFEmbedder(Embeddings):
    """
    LangChain-compatible HuggingFace embedder backed by SentenceTransformer.
    Singleton — call get_embedder() instead of instantiating directly.
    """

    def __init__(self, model_name: str, cache_dir: str, batch_size: int = 32) -> None:
        self._model_name = model_name
        self._batch_size = batch_size
        os.makedirs(cache_dir, exist_ok=True)
        logger.info("Loading embedding model: %s (cache: %s)", model_name, cache_dir)
        self._model = SentenceTransformer(model_name, cache_folder=cache_dir)
        logger.info("Embedding model loaded. Dimension: %d", self._model.get_sentence_embedding_dimension())

    # ── LangChain Embeddings interface ────────────────────────────────────────

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of document strings in batches."""
        if not texts:
            return []
        logger.debug("Embedding %d documents in batches of %d.", len(texts), self._batch_size)
        embeddings: List[List[float]] = []
        for i in range(0, len(texts), self._batch_size):
            batch = texts[i : i + self._batch_size]
            batch_embeddings = self._model.encode(
                batch,
                batch_size=self._batch_size,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
            embeddings.extend(batch_embeddings.tolist())
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        """Embed a single query string."""
        embedding: np.ndarray = self._model.encode(
            text,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        return embedding.tolist()

    # ── Direct numpy access ───────────────────────────────────────────────────

    def embed_texts_numpy(self, texts: List[str]) -> np.ndarray:
        """Return raw numpy array of embeddings (for cosine similarity ops)."""
        if not texts:
            return np.empty((0, self._model.get_sentence_embedding_dimension()))
        return self._model.encode(
            texts,
            batch_size=self._batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

    @property
    def dimension(self) -> int:
        return self._model.get_sentence_embedding_dimension()

    @property
    def model_name(self) -> str:
        return self._model_name


def get_embedder() -> HFEmbedder:
    """Return the singleton HFEmbedder instance."""
    global _embedder_instance
    if _embedder_instance is None:
        settings = get_settings()
        _embedder_instance = HFEmbedder(
            model_name=settings.embedding_model,
            cache_dir=settings.embedding_cache_dir,
        )
    return _embedder_instance
