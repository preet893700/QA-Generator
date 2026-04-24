"""
api/dependencies.py
FastAPI dependency injection: shared instances injected via Depends().
"""
from functools import lru_cache
from embeddings.embedder import get_embedder, HFEmbedder
from vectorstore.chroma_store import get_chroma_store, ChromaStore
from database.mongodb import get_db
from motor.motor_asyncio import AsyncIOMotorDatabase


def get_embedder_dep() -> HFEmbedder:
    """Dependency: return singleton HFEmbedder."""
    return get_embedder()


def get_chroma_dep() -> ChromaStore:
    """Dependency: return singleton ChromaStore."""
    return get_chroma_store()


async def get_db_dep() -> AsyncIOMotorDatabase:
    """Dependency: return active MongoDB database."""
    return get_db()
