"""
api/routes/ingest.py
POST /api/v1/ingest — Asynchronous PDF upload and background processing.
GET /api/v1/ingest/status/{task_id} — Poll ingestion progress.

FIX: Uses run_in_threadpool for all CPU-heavy blocking calls (BART, PyMuPDF)
within the async background task. This allows the event loop to remain free 
to respond to the initial POST and subsequent status polling.
"""
import logging
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from config.settings import get_settings
from database.repository import create_ingest_task, get_ingest_task, update_ingest_task
from database.schemas import IngestResponse, IngestStatusResponse
from ingestion.chunker import chunk_blocks
from ingestion.classifier import classify_chunks
from ingestion.metadata_builder import build_metadata_for_all_chunks
from ingestion.pdf_loader import load_pdf
from retrieval.bm25_retriever import build_bm25_retriever, invalidate_bm25_index
from vectorstore.chroma_store import get_chroma_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["Ingestion"])

MAX_PDF_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
UPLOAD_DIR = Path("uploads")


def _rebuild_bm25_background() -> None:
    """Internal task: rebuild BM25 index after ingestion."""
    try:
        invalidate_bm25_index()
        chroma_store = get_chroma_store()
        all_docs = chroma_store.get_all_documents()
        settings = get_settings()
        build_bm25_retriever(all_docs, top_k=settings.top_k_retrieval, force_rebuild=True)
    except Exception as exc:
        logger.error("Background BM25 rebuild failed: %s", exc)


async def run_ingestion_pipeline_task(task_id: str, file_path: Path, source_document: str):
    """
    Background worker (Async) that runs the ingestion pipeline.
    Offloads blocking CPU work to threads using run_in_threadpool.
    """
    start_ts = time.monotonic()
    warnings: List[str] = []
    
    try:
        # ── Step 1: Load PDF (Offload to thread) ──────────────────────────────
        await update_ingest_task(task_id, status="processing", step="Extracting text structure...", progress=10)
        blocks = await run_in_threadpool(load_pdf, file_path)
        if not blocks:
            raise ValueError("No text could be extracted from this PDF.")

        # ── Step 2: Chunk (Offload to thread) ─────────────────────────────────
        await update_ingest_task(task_id, step="Chunking sections...", progress=30)
        settings = get_settings()
        raw_chunks = await run_in_threadpool(chunk_blocks, blocks=blocks)
        if not raw_chunks:
            raise ValueError("No valid chunks produced.")

        # ── Step 3: Classify (CPU Heavy - Offload to thread) ──────────────────
        await update_ingest_task(task_id, step="Classifying subjects (BART AI)...", progress=50)
        classified_chunks = await run_in_threadpool(classify_chunks, raw_chunks)
        flagged = sum(1 for c in classified_chunks if c.get("flagged_for_review"))
        if flagged:
            warnings.append(f"{flagged} chunks had low confidence.")

        # ── Step 4: Build metadata ────────────────────────────────────────────
        await update_ingest_task(task_id, step="Enriching metadata...", progress=70)
        enriched_chunks = await run_in_threadpool(build_metadata_for_all_chunks, classified_chunks, source_document)

        # ── Step 5: Convert & Embed (CPU Heavy - Offload to thread) ───────────
        await update_ingest_task(task_id, step="Generating embeddings & saving...", progress=85)
        # Convert to Documents
        from langchain_core.documents import Document
        documents = [Document(page_content=c["text"], metadata=c["metadata"]) for c in enriched_chunks]
        
        chroma_store = get_chroma_store()
        # Chroma operations are blocking in current implementation, offload them
        await run_in_threadpool(chroma_store.delete_by_source, source_document) 
        upserted = await run_in_threadpool(chroma_store.upsert, documents)

        # ── Step 6: Scheduled BM25 rebuild ────────────────────────────────────
        await run_in_threadpool(_rebuild_bm25_background)

        # ── Done ──────────────────────────────────────────────────────────────
        subject_distribution: Dict[str, int] = {}
        for chunk in enriched_chunks:
            s = chunk["metadata"].get("subject", "General")
            subject_distribution[s] = subject_distribution.get(s, 0) + 1

        ingestion_time_ms = int((time.monotonic() - start_ts) * 1000)
        result = IngestResponse(
            status="success",
            chunks_created=upserted,
            subject_distribution=subject_distribution,
            ingestion_time_ms=ingestion_time_ms,
            warnings=warnings
        )
        
        await update_ingest_task(task_id, status="completed", step="Done", progress=100, result=result.dict())
        logger.info("Ingestion complete for %s (Task: %s)", source_document, task_id)

    except Exception as exc:
        logger.error("Ingestion failed for %s: %s", source_document, exc)
        await update_ingest_task(task_id, status="failed", error_message=str(exc))
    finally:
        if file_path.exists():
            file_path.unlink()


@router.post("/ingest")
async def start_ingestion(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
) -> Dict[str, str]:
    """Start an asynchronous ingestion task."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    contents = await file.read()
    if len(contents) > MAX_PDF_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File too large.")

    source_document = Path(file.filename).name
    task_id = str(uuid.uuid4())
    
    file_path = UPLOAD_DIR / f"{task_id}_{source_document}"
    with open(file_path, "wb") as f:
        f.write(contents)

    await create_ingest_task(task_id, source_document)
    
    # Run in background
    background_tasks.add_task(run_ingestion_pipeline_task, task_id, file_path, source_document)
    
    return {"task_id": task_id, "status": "queued"}


@router.get("/ingest/status/{task_id}", response_model=IngestStatusResponse)
async def get_status(task_id: str) -> IngestStatusResponse:
    """Get the current status of an ingestion task."""
    task = await get_ingest_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    
    return IngestStatusResponse(
        task_id=task["task_id"],
        status=task["status"],
        step=task["step"],
        progress=task["progress"],
        result=task.get("result"),
        error_message=task.get("error_message")
    )
