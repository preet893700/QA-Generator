"""
rag/rag_pipeline.py
Orchestrates: retrieval → context building → prompt formatting →
LLM call → JSON parsing → returns raw question dicts.
"""
import logging
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document

from config.settings import get_settings
from rag.llm_client import call_llm
from rag.prompt_templates import get_prompt
from retrieval.retrieval_pipeline import run_retrieval_pipeline

logger = logging.getLogger(__name__)


def _build_context(documents: List[Document]) -> str:
    """
    Concatenate retrieved documents into a single formatted context string,
    each chunk annotated with its source and page range.
    """
    parts: List[str] = []
    for i, doc in enumerate(documents, start=1):
        meta = doc.metadata
        heading = meta.get("chapter_heading", "")
        page_range = meta.get("page_range", "")
        source = meta.get("source_document", "")
        annotation = f"[Chunk {i}"
        if heading:
            annotation += f" | {heading}"
        if page_range:
            annotation += f" | pp.{page_range}"
        if source:
            annotation += f" | {source}"
        annotation += "]"
        parts.append(f"{annotation}\n{doc.page_content}")
    return "\n\n".join(parts)


def _build_source_summary(documents: List[Document]) -> str:
    """Build a comma-separated list of unique source documents."""
    sources = {doc.metadata.get("source_document", "Unknown") for doc in documents}
    return ", ".join(sorted(sources))


def run_rag_pipeline(
    subject: str,
    topic: str,
    difficulty: str,
    num_questions: int,
    question_type: str,  # "MCQ" | "descriptive"
    extra_query_context: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Full RAG pipeline for one question type.

    Steps:
    1. Build semantic query from topic + subject + difficulty.
    2. Retrieve and rerank context chunks.
    3. Build context string.
    4. Format prompt.
    5. Call LLM via Groq.
    6. Parse and return JSON.

    Args:
        subject:              Subject label (e.g. "Physics").
        topic:                Specific topic (e.g. "Newton's Laws of Motion").
        difficulty:           "easy" | "medium" | "hard".
        num_questions:        How many questions to generate.
        question_type:        "MCQ" or "descriptive".
        extra_query_context:  Optional additional query text to improve retrieval.

    Returns:
        Dict with keys:
            questions          (list of raw question dicts from LLM)
            retrieval_metadata (dict of chunk info, scores)
            context            (str — the context sent to the LLM)
    """
    settings = get_settings()

    # ── Step 1: Build retrieval query ─────────────────────────────────────────
    query = f"{topic} {subject} {difficulty}"
    if extra_query_context:
        query = f"{query} {extra_query_context}"

    logger.info(
        "RAG pipeline start: subject=%s, topic=%s, difficulty=%s, type=%s, n=%d",
        subject, topic, difficulty, question_type, num_questions,
    )

    # ── Step 2: Retrieve and rerank ───────────────────────────────────────────
    docs = run_retrieval_pipeline(
        query=query,
        subject=subject,
        difficulty=difficulty,
        question_type=question_type,
        top_k_retrieval=settings.top_k_retrieval,
        top_k_rerank=settings.top_k_after_rerank,
    )

    logger.info("Retrieved %d chunks after reranking.", len(docs))

    # ── Step 3: Build context ─────────────────────────────────────────────────
    context = _build_context(docs)
    source_summary = _build_source_summary(docs)

    # ── Step 4: Format prompt ─────────────────────────────────────────────────
    prompt_template = get_prompt(question_type)
    prompt_messages = prompt_template.format_messages(
        subject=subject,
        topic=topic,
        difficulty=difficulty,
        num_questions=num_questions,
        context=context,
        source_documents=source_summary,
    )

    # Convert LangChain messages to Groq's dict format
    groq_messages = [
        {"role": msg.type if msg.type != "human" else "user", "content": msg.content}
        for msg in prompt_messages
    ]
    # LangChain returns 'system' type for SystemMessage — Groq expects 'system'
    # Fix: map 'ai' → 'assistant' if needed
    for m in groq_messages:
        if m["role"] == "ai":
            m["role"] = "assistant"
        elif m["role"] not in ("system", "user", "assistant"):
            m["role"] = "user"

    # ── Step 5: Call LLM ──────────────────────────────────────────────────────
    logger.info("Calling Groq LLM for %d %s questions...", num_questions, question_type)
    llm_response = call_llm(groq_messages, temperature=0.4)

    # ── Step 6: Extract questions list ───────────────────────────────────────
    questions_raw = llm_response.get("questions", [])
    if not isinstance(questions_raw, list):
        questions_raw = []

    # ── Build retrieval metadata ──────────────────────────────────────────────
    retrieval_metadata = {
        "num_chunks_retrieved": len(docs),
        "chunks": [
            {
                "source": doc.metadata.get("source_document", ""),
                "heading": doc.metadata.get("chapter_heading", ""),
                "page_range": doc.metadata.get("page_range", ""),
                "rerank_score": doc.metadata.get("rerank_score", 0.0),
                "vector_score": doc.metadata.get("vector_score", 0.0),
                "subject": doc.metadata.get("subject", ""),
                "chunk_index": doc.metadata.get("chunk_index", 0),
            }
            for doc in docs
        ],
        "query_used": query,
        "source_documents": source_summary,
    }

    logger.info(
        "RAG pipeline complete: %d raw questions returned.", len(questions_raw)
    )

    return {
        "questions": questions_raw,
        "retrieval_metadata": retrieval_metadata,
        "context": context,
        "retrieved_docs": docs,
    }
