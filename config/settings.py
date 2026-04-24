"""
config/settings.py
Pydantic BaseSettings — loads all config from .env file.
"""
from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── LLM ──────────────────────────────────────────────────────────────────
    groq_api_key: str = Field(..., env="GROQ_API_KEY")
    groq_model: str = Field("llama-3.1-8b-instant", env="GROQ_MODEL")

    # ── MongoDB ───────────────────────────────────────────────────────────────
    mongodb_uri: str = Field("mongodb://localhost:27017", env="MONGODB_URI")
    mongodb_db_name: str = Field("question_gen_db", env="MONGODB_DB_NAME")

    # ── ChromaDB ──────────────────────────────────────────────────────────────
    chroma_persist_dir: str = Field("./chroma_db", env="CHROMA_PERSIST_DIR")
    chroma_collection_name: str = Field("knowledge_base", env="CHROMA_COLLECTION_NAME")

    # ── Embeddings ────────────────────────────────────────────────────────────
    embedding_model: str = Field(
        "sentence-transformers/all-MiniLM-L6-v2", env="EMBEDDING_MODEL"
    )
    embedding_cache_dir: str = Field("./embedding_cache", env="EMBEDDING_CACHE_DIR")

    # ── Reranker ──────────────────────────────────────────────────────────────
    reranker_model: str = Field(
        "cross-encoder/ms-marco-MiniLM-L-6-v2", env="RERANKER_MODEL"
    )

    # ── Classifier ────────────────────────────────────────────────────────────
    classifier_model: str = Field(
        "facebook/bart-large-mnli", env="CLASSIFIER_MODEL"
    )

    # ── FastAPI ───────────────────────────────────────────────────────────────
    fastapi_host: str = Field("0.0.0.0", env="FASTAPI_HOST")
    fastapi_port: int = Field(8000, env="FASTAPI_PORT")

    # ── Retrieval ─────────────────────────────────────────────────────────────
    top_k_retrieval: int = Field(10, env="TOP_K_RETRIEVAL")
    top_k_after_rerank: int = Field(3, env="TOP_K_AFTER_RERANK")
    min_retrieval_results: int = Field(2, env="MIN_RETRIEVAL_RESULTS")
    bm25_weight: float = Field(0.4, env="BM25_WEIGHT")
    vector_weight: float = Field(0.6, env="VECTOR_WEIGHT")

    # ── Guardrails ────────────────────────────────────────────────────────────
    dedup_similarity_threshold: float = Field(0.85, env="DEDUP_SIMILARITY_THRESHOLD")
    faithfulness_check_enabled: bool = Field(True, env="FAITHFULNESS_CHECK_ENABLED")
    min_chunk_tokens: int = Field(100, env="MIN_CHUNK_TOKENS")
    max_chunk_tokens: int = Field(600, env="MAX_CHUNK_TOKENS")
    chunk_overlap_tokens: int = Field(150, env="CHUNK_OVERLAP_TOKENS")

    # ── BM25 Persistence ──────────────────────────────────────────────────────
    bm25_index_path: str = Field("./bm25_index.pkl", env="BM25_INDEX_PATH")

    def get_api_base_url(self) -> str:
        """
        Produce a valid base URL for client-side API calls.
        If host is 0.0.0.0 (bind all), use 127.0.0.1 for the actual connection.
        """
        host = self.fastapi_host
        if host == "0.0.0.0":
            host = "127.0.0.1"
        return f"http://{host}:{self.fastapi_port}"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore"
    }


@lru_cache()
def get_settings() -> Settings:
    """Return a cached singleton Settings instance."""
    return Settings()
