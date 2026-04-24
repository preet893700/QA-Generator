"""
ingestion/chunker.py
Hybrid chunking: heading-boundary structural splits + sliding window
for oversized sections. Respects sentence boundaries via NLTK.
"""
import logging
from typing import List, Dict, Any

import nltk
from langchain_core.documents import Document

logger = logging.getLogger(__name__)

# Ensure punkt tokenizer is available
try:
    nltk.data.find("tokenizers/punkt")
except LookupError:
    nltk.download("punkt", quiet=True)

try:
    nltk.data.find("tokenizers/punkt_tab")
except LookupError:
    nltk.download("punkt_tab", quiet=True)


def _estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 characters per token (GPT-style)."""
    return max(1, len(text) // 4)


def _split_into_sentences(text: str) -> List[str]:
    """Split text into sentences using NLTK sentence tokenizer."""
    try:
        return nltk.sent_tokenize(text)
    except Exception:
        # Fallback: split on '. '
        return [s.strip() for s in text.split(". ") if s.strip()]


def _sliding_window_split(
    text: str,
    window_tokens: int,
    overlap_tokens: int,
    min_tokens: int,
) -> List[str]:
    """
    Split text into overlapping windows at sentence boundaries.
    Never splits mid-sentence.
    """
    sentences = _split_into_sentences(text)
    chunks: List[str] = []
    current_sentences: List[str] = []
    current_tokens = 0

    i = 0
    while i < len(sentences):
        sentence = sentences[i]
        sentence_tokens = _estimate_tokens(sentence)

        if current_tokens + sentence_tokens > window_tokens and current_sentences:
            chunk_text = " ".join(current_sentences).strip()
            if _estimate_tokens(chunk_text) >= min_tokens:
                chunks.append(chunk_text)

            # Apply overlap: keep sentences from the end that sum to overlap_tokens
            overlap_sentences: List[str] = []
            overlap_count = 0
            for sent in reversed(current_sentences):
                sent_tok = _estimate_tokens(sent)
                if overlap_count + sent_tok > overlap_tokens:
                    break
                overlap_sentences.insert(0, sent)
                overlap_count += sent_tok

            current_sentences = overlap_sentences
            current_tokens = overlap_count
        else:
            current_sentences.append(sentence)
            current_tokens += sentence_tokens
            i += 1

    # Add remaining sentences as final chunk
    if current_sentences:
        remaining = " ".join(current_sentences).strip()
        if _estimate_tokens(remaining) >= min_tokens:
            chunks.append(remaining)

    return chunks


def chunk_blocks(
    blocks: List[Dict[str, Any]],
    max_tokens: int = 600,
    overlap_tokens: int = 150,
    min_tokens: int = 100,
) -> List[Dict[str, Any]]:
    """
    Chunk structured PDF blocks into LangChain Documents.

    Strategy:
    1. Group blocks under their nearest heading (structural chunking).
    2. If any section exceeds max_tokens, apply sliding window within it.
    3. Discard chunks below min_tokens.

    Args:
        blocks:         Extracted blocks from pdf_loader.load_pdf()
        max_tokens:     Max tokens per chunk before sliding window kicks in
        overlap_tokens: Overlap tokens for sliding window
        min_tokens:     Minimum viable chunk size

    Returns:
        List of dicts: {text, parent_heading, section_index, chunk_index,
                        page_range, pages}
    """
    if not blocks:
        return []

    # ── Phase 1: Group blocks into sections under headings ────────────────────
    sections: List[Dict[str, Any]] = []
    current_heading = "Introduction"
    current_blocks: List[Dict[str, Any]] = []

    for block in blocks:
        if block["block_type"] == "heading":
            if current_blocks:
                sections.append(
                    {"heading": current_heading, "blocks": current_blocks}
                )
            current_heading = block["text"].strip()
            current_blocks = []
        else:
            current_blocks.append(block)

    if current_blocks:
        sections.append({"heading": current_heading, "blocks": current_blocks})

    logger.debug("Identified %d structural sections.", len(sections))

    # ── Phase 2: Build chunks from sections ───────────────────────────────────
    raw_chunks: List[Dict[str, Any]] = []
    section_index = 0

    for section in sections:
        heading = section["heading"]
        blocks_in_section = section["blocks"]

        if not blocks_in_section:
            continue

        # Collect all text and page numbers
        section_text = " ".join(b["text"] for b in blocks_in_section)
        page_nums = sorted({b["page_num"] for b in blocks_in_section})
        page_range = (
            f"{page_nums[0]}"
            if len(page_nums) == 1
            else f"{page_nums[0]}-{page_nums[-1]}"
        )

        section_tokens = _estimate_tokens(section_text)

        if section_tokens <= max_tokens:
            # Single chunk for this entire section
            if section_tokens >= min_tokens:
                raw_chunks.append(
                    {
                        "text": section_text.strip(),
                        "parent_heading": heading,
                        "section_index": section_index,
                        "chunk_index": 0,
                        "page_range": page_range,
                        "pages": page_nums,
                    }
                )
        else:
            # Apply sliding window within this section
            sub_chunks = _sliding_window_split(
                section_text, max_tokens, overlap_tokens, min_tokens
            )
            for chunk_idx, sub_text in enumerate(sub_chunks):
                raw_chunks.append(
                    {
                        "text": sub_text.strip(),
                        "parent_heading": heading,
                        "section_index": section_index,
                        "chunk_index": chunk_idx,
                        "page_range": page_range,
                        "pages": page_nums,
                    }
                )

        section_index += 1

    logger.info(
        "Chunking complete: %d sections → %d chunks (min_tokens=%d).",
        len(sections),
        len(raw_chunks),
        min_tokens,
    )
    return raw_chunks


def chunks_to_documents(
    chunks: List[Dict[str, Any]],
    source_document: str,
) -> List[Document]:
    """
    Convert raw chunk dicts into LangChain Document objects.
    Metadata is attached but not fully built yet (classifier + metadata_builder
    will enrich them in the pipeline).
    """
    docs: List[Document] = []
    for chunk in chunks:
        doc = Document(
            page_content=chunk["text"],
            metadata={
                "source_document": source_document,
                "parent_heading": chunk["parent_heading"],
                "section_index": chunk["section_index"],
                "chunk_index": chunk["chunk_index"],
                "page_range": chunk["page_range"],
            },
        )
        docs.append(doc)
    return docs
