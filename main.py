"""
main.py
FastAPI application entry point.
Registers all routers and manages MongoDB lifespan.
"""
import logging
import sys
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import generate, health, ingest, questions
from config.settings import get_settings
from database.mongodb import close_mongo_connection, connect_to_mongo

# ── Logging Configuration ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


# ── Lifespan (startup / shutdown) ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle: connect DB on startup, close on shutdown."""
    logger.info("Application starting up...")
    await connect_to_mongo()
    logger.info("Startup complete.")
    yield
    logger.info("Application shutting down...")
    await close_mongo_connection()
    logger.info("Shutdown complete.")


# ── FastAPI App ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="School Question Generator API",
    description=(
        "Production-ready RAG-based question generation system for schools. "
        "Upload PDFs → Generate MCQ/Descriptive questions → Review & Approve → Export."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register Routers ──────────────────────────────────────────────────────────
app.include_router(health.router)
app.include_router(ingest.router)
app.include_router(generate.router)
app.include_router(questions.router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "service": "School Question Generator API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


# ── Entry Point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "main:app",
        host=settings.fastapi_host,
        port=settings.fastapi_port,
        reload=False,
        log_level="info",
    )
