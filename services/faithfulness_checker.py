"""
services/faithfulness_checker.py
Checks whether generated questions are answerable from the retrieved context
using a batched LLM yes/no probe via Groq to avoid rate limits and improve speed.
"""
import logging
import re
from typing import Any, Dict, List, Tuple, Union

from config.settings import get_settings
from rag.llm_client import call_llm_plain
from services.validator import MCQQuestion, DescriptiveQuestion

logger = logging.getLogger(__name__)

BATCH_FAITHFULNESS_PROMPT_TEMPLATE = """\
You are an academic auditor evaluating whether a set of questions can be answered using ONLY the provided context.

CONTEXT:
{context}

QUESTIONS TO EVALUATE:
{questions_list}

Task: For each question, determine if it is answerable using ONLY the information in the context above.
Respond with a list of "yes" or "no" corresponding to each question number.

Example Output Format:
1. yes
2. no
3. yes

Your response must contain ONLY the numbered list. No preamble.\
"""


def check_faithfulness(
    questions: List[Union[MCQQuestion, DescriptiveQuestion]],
    context: str,
    enabled: bool = True,
) -> Tuple[List[Union[MCQQuestion, DescriptiveQuestion]], List[Dict[str, Any]]]:
    """
    Filter questions to only those answerable from the retrieved context using a batched approach.

    Returns:
        Tuple of:
          - faithful_questions: Questions that passed the check.
          - discarded_log:      Details of discarded questions.
    """
    settings = get_settings()
    if not enabled or not settings.faithfulness_check_enabled:
        logger.info("Faithfulness check disabled — returning all %d questions.", len(questions))
        return list(questions), []

    if not questions:
        return [], []

    # ── Step 1: Format questions for batching ────────────────────────────────
    formatted_questions = "\n".join([f"{i+1}. {q.question}" for i, q in enumerate(questions)])
    
    prompt = BATCH_FAITHFULNESS_PROMPT_TEMPLATE.format(
        context=context[:4000],  # Increased limit for batching
        questions_list=formatted_questions,
    )

    # ── Step 2: Call LLM once for the whole batch ─────────────────────────────
    try:
        logger.info("Running batched faithfulness check for %d questions...", len(questions))
        raw_response = call_llm_plain(prompt, temperature=0.0)
        
        # Parse numbered list like "1. yes", "2. no"
        # Matches "1. yes", "1. Yes", "1: yes", etc.
        results = re.findall(r"(\d+)[.:]\s*(yes|no)", raw_response.lower())
        
        # Convert to map {index: bool}
        results_map = {int(idx) - 1: (val == "yes") for idx, val in results}
        
    except Exception as exc:
        logger.error("Batched faithfulness probe failed: %s. Assuming all faithful.", exc)
        return list(questions), []

    # ── Step 3: Filter based on results ───────────────────────────────────────
    faithful: List[Union[MCQQuestion, DescriptiveQuestion]] = []
    discarded_log: List[Dict[str, Any]] = []

    for i, q in enumerate(questions):
        # Default to True if the LLM skipped a number or format was weird
        is_f = results_map.get(i, True)
        
        if is_f:
            faithful.append(q)
        else:
            logger.warning(
                "Question discarded (not faithful): '%s...'",
                q.question[:80],
            )
            discarded_log.append({
                "discarded_question": q.question,
                "reason": "LLM flagged as not supported by context",
            })

    passed_count = len(faithful)
    total_count = len(questions)
    rate = (passed_count / total_count) * 100 if total_count > 0 else 0
    
    logger.info("Faithfulness check: %d/%d passed (rate=%.1f%%).", passed_count, total_count, rate)
    
    return faithful, discarded_log
