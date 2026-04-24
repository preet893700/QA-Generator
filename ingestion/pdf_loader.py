"""
ingestion/pdf_loader.py
Structure-aware PDF extraction using PyMuPDF (fitz).
Detects headings, paragraphs, bold terms, formulas.
"""
import logging
from pathlib import Path
from typing import List, Dict, Any

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

# Threshold multipliers for structural classification
HEADING_FONT_RATIO = 1.2   # font_size > body_avg * 1.2 → heading
MONO_FONT_KEYWORDS = {"courier", "mono", "typewriter", "code", "consolas", "inconsolata"}


def _is_monospace(font_name: str) -> bool:
    """Heuristic: check if a font name suggests monospace / code."""
    font_lower = font_name.lower()
    return any(kw in font_lower for kw in MONO_FONT_KEYWORDS)


def _classify_block_type(
    block_text: str,
    font_size: float,
    is_bold: bool,
    is_mono: bool,
    body_font_size: float,
) -> str:
    """
    Classify a text block into structural types.

    Returns one of: 'heading', 'formula', 'paragraph'
    """
    if is_mono or any(ch in block_text for ch in ["∫", "∑", "∂", "√", "≈", "±"]):
        return "formula"
    if font_size >= body_font_size * HEADING_FONT_RATIO or (is_bold and font_size >= body_font_size):
        return "heading"
    return "paragraph"


def _estimate_body_font_size(page: fitz.Page) -> float:
    """
    Estimate the most common (body) font size on a page by frequency analysis.
    """
    font_sizes: Dict[float, int] = {}
    blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]
    for block in blocks:
        if block.get("type") != 0:  # skip images
            continue
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                size = round(span.get("size", 0), 1)
                font_sizes[size] = font_sizes.get(size, 0) + len(span.get("text", ""))
    if not font_sizes:
        return 12.0
    return max(font_sizes, key=font_sizes.get)


def load_pdf(file_path: str | Path) -> List[Dict[str, Any]]:
    """
    Load a PDF and extract structured text blocks.

    Returns:
        List of dicts with keys:
            text       (str)   — block text
            page_num   (int)   — 1-indexed page number
            block_type (str)   — 'heading' | 'paragraph' | 'formula'
            font_size  (float) — dominant font size in block
            is_bold    (bool)  — whether block is predominantly bold
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    logger.info("Opening PDF: %s", file_path.name)
    doc = fitz.open(str(file_path))
    results: List[Dict[str, Any]] = []

    scanned_pages = 0

    for page_idx in range(len(doc)):
        page = doc[page_idx]
        page_num = page_idx + 1

        # Detect scanned / image-only pages
        raw_text = page.get_text("text").strip()
        image_list = page.get_images(full=True)
        if not raw_text and image_list:
            scanned_pages += 1
            logger.warning(
                "Page %d appears to be scanned/image-only — text extraction skipped.",
                page_num,
            )
            continue

        body_font_size = _estimate_body_font_size(page)
        blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]

        # Sort blocks top-to-bottom, left-to-right (handles multi-column)
        blocks = sorted(blocks, key=lambda b: (round(b["bbox"][1] / 20), b["bbox"][0]))

        for block in blocks:
            if block.get("type") != 0:  # skip image blocks
                continue

            block_lines: List[str] = []
            dominant_size = body_font_size
            sizes: List[float] = []
            bold_chars = 0
            total_chars = 0
            is_mono = False

            for line in block.get("lines", []):
                line_text = ""
                for span in line.get("spans", []):
                    span_text = span.get("text", "").strip()
                    if not span_text:
                        continue
                    line_text += span_text + " "
                    sizes.append(span.get("size", body_font_size))
                    flags = span.get("flags", 0)
                    # flag bit 4 = bold, bit 1 = italic
                    if flags & (1 << 4):
                        bold_chars += len(span_text)
                    total_chars += len(span_text)
                    font_name = span.get("font", "")
                    if _is_monospace(font_name):
                        is_mono = True

                if line_text.strip():
                    block_lines.append(line_text.strip())

            if not block_lines:
                continue

            block_text = " ".join(block_lines).strip()
            if not block_text:
                continue

            if sizes:
                dominant_size = max(set(sizes), key=sizes.count)

            is_bold = total_chars > 0 and (bold_chars / total_chars) > 0.5

            block_type = _classify_block_type(
                block_text, dominant_size, is_bold, is_mono, body_font_size
            )

            results.append(
                {
                    "text": block_text,
                    "page_num": page_num,
                    "block_type": block_type,
                    "font_size": dominant_size,
                    "is_bold": is_bold,
                }
            )

    if scanned_pages:
        logger.warning(
            "%d/%d pages were scanned/image-only and could not be extracted.",
            scanned_pages,
            len(doc),
        )

    doc.close()

    logger.info(
        "Extracted %d text blocks from '%s'.", len(results), file_path.name
    )
    return results
