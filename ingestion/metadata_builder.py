"""
ingestion/metadata_builder.py
Builds the full metadata dict per chunk, including Bloom level
and difficulty heuristics derived from chunk text.
"""
import logging
import re
from datetime import datetime, timezone
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

# ── Bloom Level Keyword Heuristics ────────────────────────────────────────────
BLOOM_RULES: List[Dict[str, Any]] = [
    {
        "level": "Analyze",
        "keywords": ["compare", "analyze", "analyse", "evaluate", "derive", "differentiate",
                     "distinguish", "critique", "assess", "contrast", "examine", "investigate"],
    },
    {
        "level": "Apply",
        "keywords": ["calculate", "solve", "use", "apply", "demonstrate", "implement",
                     "compute", "determine", "find", "prove", "show", "construct"],
    },
    {
        "level": "Understand",
        "keywords": ["explain", "describe", "summarize", "summarise", "interpret",
                     "classify", "discuss", "illustrate", "paraphrase", "outline"],
    },
    {
        "level": "Remember",
        "keywords": ["define", "list", "name", "state", "recall", "identify",
                     "label", "recognize", "recognise", "match", "select"],
    },
]

# ── Difficulty Heuristics ─────────────────────────────────────────────────────
HARD_PATTERNS = [
    r"\d+\s*[=+\-×÷*/^]\s*\d+",  # arithmetic expressions
    r"∫|∑|∂|∇|∆|√",              # math symbols
    r"\b(?:derive|derivation|proof|theorem|lemma|corollary)\b",
    r"[a-zA-Z]\s*=\s*[a-zA-Z0-9\s()+\-*/^]+",  # variable equations
]

EASY_PATTERNS = [
    r"\b(?:define|definition|is called|is known as|refers to|means)\b",
    r"\b(?:list|name|state|identify|what is|who is)\b",
    r"\b(?:example|for instance|e\.g\.)\b",
]

CHUNK_TYPE_KEYWORDS: Dict[str, List[str]] = {
    "formula":   ["equation", "formula", "expression", "=", "∫", "∑", "∂", "∇"],
    "definition": ["defined as", "is called", "definition", "refers to", "known as", "means"],
    "example":   ["for example", "for instance", "e.g.", "such as", "consider", "illustration"],
    "theorem":   ["theorem", "lemma", "corollary", "proof", "proposition", "axiom"],
}


def _detect_bloom_level(text: str) -> str:
    """Detect Bloom taxonomy level using keyword matching (highest match wins)."""
    text_lower = text.lower()
    for rule in BLOOM_RULES:           # Ordered Analyze → Remember (highest first)
        for kw in rule["keywords"]:
            if re.search(r"\b" + re.escape(kw) + r"\b", text_lower):
                return rule["level"]
    return "Remember"                  # Default to lowest level


def _detect_difficulty(text: str) -> str:
    """Detect difficulty using pattern heuristics."""
    for pattern in HARD_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return "hard"
    for pattern in EASY_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return "easy"
    return "medium"


def _detect_chunk_type(text: str, block_type: str = "paragraph") -> str:
    """Detect semantic chunk type from content."""
    if block_type == "formula":
        return "formula"
    text_lower = text.lower()
    for chunk_type, keywords in CHUNK_TYPE_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            return chunk_type
    return "general"


def _estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token."""
    return max(1, len(text) // 4)


def build_metadata(
    chunk_text: str,
    source_document: str,
    subject_label: str,
    classification_confidence: float,
    parent_heading: str,
    section_index: int,
    chunk_index: int,
    page_range: str,
    block_type: str = "paragraph",
) -> Dict[str, Any]:
    """
    Build the full metadata schema for a single chunk.

    Returns:
        dict with all fields per the specification.
    """
    bloom_level = _detect_bloom_level(chunk_text)
    difficulty_hint = _detect_difficulty(chunk_text)
    chunk_type = _detect_chunk_type(chunk_text, block_type)
    token_count = _estimate_tokens(chunk_text)
    ingestion_timestamp = datetime.now(timezone.utc).isoformat()

    metadata = {
        "source_document": source_document,
        "subject": subject_label,
        "classification_confidence": round(classification_confidence, 4),
        "chapter_heading": parent_heading,
        "chunk_type": chunk_type,
        "bloom_level": bloom_level,
        "difficulty_hint": difficulty_hint,
        "page_range": page_range,
        "chunk_index": chunk_index,
        "section_index": section_index,
        "token_count": token_count,
        "ingestion_timestamp": ingestion_timestamp,
    }

    logger.debug(
        "Metadata built for chunk [%d/%d]: subject=%s, bloom=%s, difficulty=%s",
        section_index,
        chunk_index,
        subject_label,
        bloom_level,
        difficulty_hint,
    )
    return metadata


def build_metadata_for_all_chunks(
    classified_chunks: List[Dict[str, Any]],
    source_document: str,
) -> List[Dict[str, Any]]:
    """
    Build metadata for all chunks in one pass.

    Each chunk dict in classified_chunks must contain:
        text, parent_heading, section_index, chunk_index,
        page_range, subject_label, classification_confidence

    Mutates each dict in-place, adding a 'metadata' key.

    Returns:
        The enriched list of chunk dicts.
    """
    for chunk in classified_chunks:
        chunk["metadata"] = build_metadata(
            chunk_text=chunk["text"],
            source_document=source_document,
            subject_label=chunk.get("subject_label", "General"),
            classification_confidence=chunk.get("classification_confidence", 0.0),
            parent_heading=chunk.get("parent_heading", ""),
            section_index=chunk.get("section_index", 0),
            chunk_index=chunk.get("chunk_index", 0),
            page_range=chunk.get("page_range", ""),
            block_type=chunk.get("block_type", "paragraph"),
        )
    logger.info("Built metadata for %d chunks.", len(classified_chunks))
    return classified_chunks
