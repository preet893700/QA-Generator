"""
ingestion/classifier.py
Zero-shot subject classification using facebook/bart-large-mnli.
Classifies at chunk level in batches for performance.
"""
import logging
from typing import List, Dict, Any, Optional

from transformers import pipeline

from config.settings import get_settings

logger = logging.getLogger(__name__)

CANDIDATE_LABELS = [
    "Physics",
    "Chemistry",
    "Biology",
    "Mathematics",
    "History",
    "Geography",
    "Computer Science",
    "Economics",
    "General",
]

LOW_CONFIDENCE_THRESHOLD = 0.6
_classifier_instance: Optional[Any] = None


def get_classifier() -> Any:
    """Return a cached zero-shot classification pipeline."""
    global _classifier_instance
    if _classifier_instance is None:
        settings = get_settings()
        logger.info("Loading classifier model: %s", settings.classifier_model)
        _classifier_instance = pipeline(
            "zero-shot-classification",
            model=settings.classifier_model,
            device=-1,  # CPU; set 0 for GPU
        )
        logger.info("Classifier model loaded successfully.")
    return _classifier_instance


def classify_chunks(
    chunks: List[Dict[str, Any]],
    batch_size: int = 8,
) -> List[Dict[str, Any]]:
    """
    Classify each chunk's subject using zero-shot classification.

    Adds to each chunk dict:
        subject_label            (str)
        classification_confidence (float)
        flagged_for_review       (bool)  — True if confidence < threshold

    Args:
        chunks:     List of chunk dicts with at least a 'text' key.
        batch_size: How many chunks to classify per pipeline call.

    Returns:
        The same list with subject fields added in-place.
    """
    if not chunks:
        return chunks

    classifier = get_classifier()
    texts = [c["text"][:512] for c in chunks]  # Truncate to avoid OOM

    logger.info("Classifying %d chunks (batch_size=%d)...", len(texts), batch_size)

    results: List[Dict[str, Any]] = []
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i : i + batch_size]
        try:
            batch_results = classifier(
                batch_texts,
                candidate_labels=CANDIDATE_LABELS,
                multi_label=False,
            )
            # pipeline returns a single dict for single input, list for multiple
            if isinstance(batch_results, dict):
                batch_results = [batch_results]
            results.extend(batch_results)
        except Exception as exc:
            logger.error("Classification batch %d failed: %s", i // batch_size, exc)
            # Fill with fallback values for failed batch
            for _ in batch_texts:
                results.append(
                    {"labels": ["General"], "scores": [0.0]}
                )

    for chunk, result in zip(chunks, results):
        top_label: str = result["labels"][0]
        top_score: float = float(result["scores"][0])

        if top_score < LOW_CONFIDENCE_THRESHOLD:
            logger.debug(
                "Low confidence (%.2f) for chunk starting: '%s...' → labelled General",
                top_score,
                chunk["text"][:60],
            )
            chunk["subject_label"] = "General"
            chunk["classification_confidence"] = top_score
            chunk["flagged_for_review"] = True
        else:
            chunk["subject_label"] = top_label
            chunk["classification_confidence"] = top_score
            chunk["flagged_for_review"] = False

    subject_counts: Dict[str, int] = {}
    for c in chunks:
        label = c["subject_label"]
        subject_counts[label] = subject_counts.get(label, 0) + 1

    logger.info("Classification complete. Subject distribution: %s", subject_counts)
    return chunks
