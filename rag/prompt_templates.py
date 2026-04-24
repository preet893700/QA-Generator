"""
rag/prompt_templates.py
Strict MCQ and Descriptive prompt templates for LangChain.
Outputs are constrained to JSON-only — no preamble, no markdown.
"""
from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate

# ─────────────────────────────────────────────────────────────────────────────
# MCQ GENERATION TEMPLATE
# ─────────────────────────────────────────────────────────────────────────────

MCQ_SYSTEM_PROMPT = """\
You are an expert educational assessment designer specialising in {subject}. \
Your job is to create high-quality multiple choice questions strictly based \
on the provided context. You must follow all rules below without exception.

STRICT RULES:
1. Use ONLY information present in the provided context. Never hallucinate.
2. Every question must test a specific concept, not vague general knowledge.
3. All 4 options must be plausible — wrong answers must be common \
misconceptions or close alternatives, NOT obviously wrong.
4. The correct answer must be unambiguously derivable from the context.
5. Vary question stems — avoid starting every question with "What is".
6. Never generate duplicate or near-duplicate questions.
7. Difficulty MUST match the requested level: {difficulty}
8. Output ONLY valid JSON. No explanation. No preamble. No markdown fences.

OUTPUT FORMAT (strict JSON, no deviations):
{{
  "questions": [
    {{
      "type": "MCQ",
      "question": "...",
      "options": {{
        "A": "...",
        "B": "...",
        "C": "...",
        "D": "..."
      }},
      "answer": "A",
      "explanation": "Brief explanation referencing the context",
      "difficulty": "easy|medium|hard",
      "bloom_level": "Remember|Understand|Apply|Analyze",
      "tags": ["topic1", "topic2"]
    }}
  ]
}}\
"""

MCQ_HUMAN_PROMPT = """\
CONTEXT (use ONLY this):
{context}

TASK:
Generate {num_questions} MCQ questions.
Subject: {subject}
Topic focus: {topic}
Difficulty: {difficulty}
Source: {source_documents}

Remember: Every question must be directly traceable to the context above.\
"""

MCQ_PROMPT = ChatPromptTemplate.from_messages([
    SystemMessagePromptTemplate.from_template(MCQ_SYSTEM_PROMPT),
    HumanMessagePromptTemplate.from_template(MCQ_HUMAN_PROMPT),
])

# ─────────────────────────────────────────────────────────────────────────────
# DESCRIPTIVE QUESTION GENERATION TEMPLATE
# ─────────────────────────────────────────────────────────────────────────────

DESCRIPTIVE_SYSTEM_PROMPT = """\
You are an expert educational assessment designer specialising in {subject}. \
Your job is to create high-quality descriptive questions that require detailed \
written answers. Follow all rules strictly.

STRICT RULES:
1. Use ONLY information present in the provided context.
2. Questions must require multi-sentence answers — not one-word responses.
3. Align every question to a specific Bloom's taxonomy level.
4. Vary question types: explain, compare, analyse, derive, evaluate.
5. Include expected answer keywords to guide evaluation.
6. Difficulty MUST match: {difficulty}
7. Output ONLY valid JSON. No explanation. No preamble. No markdown fences.

OUTPUT FORMAT (strict JSON):
{{
  "questions": [
    {{
      "type": "descriptive",
      "question": "...",
      "expected_answer_points": ["point 1", "point 2", "point 3"],
      "model_answer": "Full model answer based on context",
      "difficulty": "easy|medium|hard",
      "bloom_level": "Understand|Apply|Analyze",
      "marks": 5,
      "tags": ["topic1", "topic2"]
    }}
  ]
}}\
"""

DESCRIPTIVE_HUMAN_PROMPT = """\
CONTEXT (use ONLY this):
{context}

TASK:
Generate {num_questions} descriptive questions.
Subject: {subject}
Topic focus: {topic}
Difficulty: {difficulty}
Source: {source_documents}

Ensure questions require detailed responses and test deep understanding.\
"""

DESCRIPTIVE_PROMPT = ChatPromptTemplate.from_messages([
    SystemMessagePromptTemplate.from_template(DESCRIPTIVE_SYSTEM_PROMPT),
    HumanMessagePromptTemplate.from_template(DESCRIPTIVE_HUMAN_PROMPT),
])


def get_prompt(question_type: str) -> ChatPromptTemplate:
    """
    Return the appropriate ChatPromptTemplate for the given question type.

    Args:
        question_type: "MCQ" or "descriptive"

    Returns:
        ChatPromptTemplate

    Raises:
        ValueError: For unsupported question types.
    """
    q = question_type.lower()
    if q == "mcq":
        return MCQ_PROMPT
    elif q in ("descriptive", "desc"):
        return DESCRIPTIVE_PROMPT
    else:
        raise ValueError(
            f"Unknown question type: '{question_type}'. Use 'MCQ' or 'descriptive'."
        )
