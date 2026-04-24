"""
services/deduplicator.py
Semantic deduplication: computes cosine similarity between new questions
and existing questions in MongoDB to reject near-duplicates before saving.
"""
import logging
from typing import Any, Dict, List, Tuple, Union

import numpy as np

from embeddings.embedder import get_embedder
from services.validator import MCQQuestion, DescriptiveQuestion

logger = logging.getLogger(__name__)


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two 1-D normalised vectors."""
    # Vectors from HFEmbedder are already L2-normalised
    dot = float(np.dot(a, b))
    return max(0.0, min(1.0, dot))  # Clamp to [0, 1]


def deduplicate_questions(
    new_questions: List[Union[MCQQuestion, DescriptiveQuestion]],
    existing_question_texts: List[str],
    threshold: float = 0.85,
) -> Tuple[List[Union[MCQQuestion, DescriptiveQuestion]], List[Dict[str, Any]]]:
    """
    Filter out new questions that are semantically too similar to existing ones.

    Algorithm:
    1. Embed all new question texts and all existing question texts.
    2. For each new question, compute cosine similarity against every existing.
    3. If max similarity > threshold → reject as duplicate.

    Args:
        new_questions:           Validated question objects to check.
        existing_question_texts: Question texts already in the DB for this topic.
        threshold:               Similarity threshold above which = duplicate.

    Returns:
        Tuple of:
          - unique_questions: Questions that passed dedup.
          - rejected_log:     List of dicts describing each rejection with scores.
    """
    if not new_questions:
        return [], []

    embedder = get_embedder()

    new_texts = [q.question for q in new_questions]
    new_embeddings: np.ndarray = embedder.embed_texts_numpy(new_texts)

    unique_questions: List[Union[MCQQuestion, DescriptiveQuestion]] = []
    rejected_log: List[Dict[str, Any]] = []

    if not existing_question_texts:
        # No existing questions — all are unique
        logger.info("No existing questions for dedup comparison — all %d accepted.", len(new_questions))
        return list(new_questions), []

    existing_embeddings: np.ndarray = embedder.embed_texts_numpy(existing_question_texts)

    for i, (question, new_emb) in enumerate(zip(new_questions, new_embeddings)):
        max_sim = 0.0
        most_similar_text = ""

        for j, exist_emb in enumerate(existing_embeddings):
            sim = _cosine_similarity(new_emb, exist_emb)
            if sim > max_sim:
                max_sim = sim
                most_similar_text = existing_question_texts[j]

        if max_sim >= threshold:
            logger.warning(
                "Duplicate rejected (sim=%.3f ≥ %.2f): '%s...'",
                max_sim, threshold, question.question[:80],
            )
            rejected_log.append({
                "rejected_question": question.question,
                "similarity_score": round(max_sim, 4),
                "matched_existing": most_similar_text[:120],
            })
        else:
            unique_questions.append(question)

    logger.info(
        "Deduplication: %d accepted, %d rejected (threshold=%.2f).",
        len(unique_questions), len(rejected_log), threshold,
    )
    return unique_questions, rejected_log
