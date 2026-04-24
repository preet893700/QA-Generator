"""
services/validator.py
Pydantic validation of raw LLM JSON output for both MCQ and Descriptive questions.
"""
import logging
from typing import Any, Dict, List, Literal, Optional, Tuple, Union

from pydantic import BaseModel, Field, field_validator, model_validator

logger = logging.getLogger(__name__)

VALID_DIFFICULTIES = {"easy", "medium", "hard"}
VALID_BLOOM_LEVELS = {"Remember", "Understand", "Apply", "Analyze"}


# ─────────────────────────────────────────────────────────────────────────────
# Pydantic Models
# ─────────────────────────────────────────────────────────────────────────────

class MCQOptions(BaseModel):
    A: str
    B: str
    C: str
    D: str


class MCQQuestion(BaseModel):
    type: Literal["MCQ"]
    question: str = Field(..., min_length=10)
    options: MCQOptions
    answer: str
    explanation: Optional[str] = None
    difficulty: str
    bloom_level: str
    tags: List[str] = Field(default_factory=list)

    @field_validator("answer")
    @classmethod
    def answer_must_be_valid_option(cls, v: str) -> str:
        if v.upper() not in {"A", "B", "C", "D"}:
            raise ValueError(f"Answer '{v}' must be one of A, B, C, D.")
        return v.upper()

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v: str) -> str:
        v_lower = v.lower()
        if v_lower not in VALID_DIFFICULTIES:
            logger.warning("Invalid difficulty '%s' — defaulting to 'medium'.", v)
            return "medium"
        return v_lower

    @field_validator("bloom_level")
    @classmethod
    def validate_bloom(cls, v: str) -> str:
        # Normalise capitalisation
        v_cap = v.capitalize()
        if v_cap not in VALID_BLOOM_LEVELS:
            logger.warning("Invalid bloom_level '%s' — defaulting to 'Understand'.", v)
            return "Understand"
        return v_cap

    @field_validator("tags", mode="before")
    @classmethod
    def ensure_tags_list(cls, v: Any) -> List[str]:
        if isinstance(v, str):
            return [v]
        if v is None:
            return []
        return v


class DescriptiveQuestion(BaseModel):
    type: Literal["descriptive"]
    question: str = Field(..., min_length=10)
    expected_answer_points: List[str] = Field(default_factory=list)
    model_answer: Optional[str] = None
    difficulty: str
    bloom_level: str
    marks: int = Field(default=5, ge=1, le=20)
    tags: List[str] = Field(default_factory=list)

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v: str) -> str:
        v_lower = v.lower()
        if v_lower not in VALID_DIFFICULTIES:
            logger.warning("Invalid difficulty '%s' — defaulting to 'medium'.", v)
            return "medium"
        return v_lower

    @field_validator("bloom_level")
    @classmethod
    def validate_bloom(cls, v: str) -> str:
        v_cap = v.capitalize()
        if v_cap not in VALID_BLOOM_LEVELS:
            logger.warning("Invalid bloom_level '%s' — defaulting to 'Understand'.", v)
            return "Understand"
        return v_cap

    @field_validator("tags", mode="before")
    @classmethod
    def ensure_tags_list(cls, v: Any) -> List[str]:
        if isinstance(v, str):
            return [v]
        if v is None:
            return []
        return v

    @field_validator("expected_answer_points", mode="before")
    @classmethod
    def ensure_points_list(cls, v: Any) -> List[str]:
        if v is None:
            return []
        if isinstance(v, str):
            return [v]
        return v


# ─────────────────────────────────────────────────────────────────────────────
# Validation Functions
# ─────────────────────────────────────────────────────────────────────────────

def validate_questions(
    raw_questions: List[Dict[str, Any]],
    expected_type: str,
    requested_difficulty: str,
) -> List[Union[MCQQuestion, DescriptiveQuestion]]:
    """
    Validate a list of raw question dicts against Pydantic models.

    - Skips (logs) invalid questions rather than failing the whole batch.
    - Enforces that difficulty matches the requested level.

    Args:
        raw_questions:        List of raw dicts from LLM JSON response.
        expected_type:        "MCQ" or "descriptive".
        requested_difficulty: The difficulty the user requested.

    Returns:
        List of validated Pydantic model instances.
    """
    validated: List[Union[MCQQuestion, DescriptiveQuestion]] = []
    skipped = 0
    q_type_lower = expected_type.lower()

    for i, raw in enumerate(raw_questions):
        if not isinstance(raw, dict):
            logger.warning("Question %d is not a dict — skipping.", i)
            skipped += 1
            continue

        # Normalise type field
        raw_type = str(raw.get("type", "")).lower()
        if raw_type not in ("mcq", "descriptive"):
            raw["type"] = expected_type.upper() if q_type_lower == "mcq" else "descriptive"
        elif raw_type == "mcq":
            raw["type"] = "MCQ"
        else:
            raw["type"] = "descriptive"

        try:
            if raw["type"] == "MCQ":
                q = MCQQuestion.model_validate(raw)
            else:
                q = DescriptiveQuestion.model_validate(raw)

            # Enforce difficulty alignment
            if q.difficulty != requested_difficulty.lower():
                logger.warning(
                    "Question %d difficulty mismatch: got '%s', expected '%s'. Overriding.",
                    i, q.difficulty, requested_difficulty,
                )
                q.difficulty = requested_difficulty.lower()

            validated.append(q)

        except Exception as exc:
            logger.warning(
                "Question %d failed validation: %s\nRaw: %s",
                i, exc, str(raw)[:200],
            )
            skipped += 1

    logger.info(
        "Validation: %d valid, %d skipped out of %d raw.",
        len(validated), skipped, len(raw_questions),
    )
    return validated


def validate_questions_with_report(
    raw_questions: List[Dict[str, Any]],
    expected_type: str,
    requested_difficulty: str,
) -> Tuple[List[Union[MCQQuestion, DescriptiveQuestion]], List[Dict[str, Any]]]:
    """
    Validate questions and also return per-question rejection details for the UI.
    """
    validated: List[Union[MCQQuestion, DescriptiveQuestion]] = []
    rejected_log: List[Dict[str, Any]] = []
    q_type_lower = expected_type.lower()

    for i, raw in enumerate(raw_questions):
        if not isinstance(raw, dict):
            logger.warning("Question %d is not a dict â€” skipping.", i)
            rejected_log.append(
                {
                    "stage": "validation",
                    "question_text": f"[Non-dict response at index {i}]",
                    "reason": "LLM returned an invalid question payload.",
                }
            )
            continue

        raw_type = str(raw.get("type", "")).lower()
        if raw_type not in ("mcq", "descriptive"):
            raw["type"] = expected_type.upper() if q_type_lower == "mcq" else "descriptive"
        elif raw_type == "mcq":
            raw["type"] = "MCQ"
        else:
            raw["type"] = "descriptive"

        try:
            if raw["type"] == "MCQ":
                q = MCQQuestion.model_validate(raw)
            else:
                q = DescriptiveQuestion.model_validate(raw)

            if q.difficulty != requested_difficulty.lower():
                logger.warning(
                    "Question %d difficulty mismatch: got '%s', expected '%s'. Overriding.",
                    i, q.difficulty, requested_difficulty,
                )
                q.difficulty = requested_difficulty.lower()

            validated.append(q)

        except Exception as exc:
            question_text = str(
                raw.get("question") or raw.get("question_text") or f"[Question {i + 1}]"
            )
            logger.warning(
                "Question %d failed validation: %s\nRaw: %s",
                i, exc, str(raw)[:200],
            )
            rejected_log.append(
                {
                    "stage": "validation",
                    "question_text": question_text,
                    "reason": f"Schema validation failed: {exc}",
                }
            )

    logger.info(
        "Validation: %d valid, %d skipped out of %d raw.",
        len(validated), len(rejected_log), len(raw_questions),
    )
    return validated, rejected_log
