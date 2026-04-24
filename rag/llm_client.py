"""
rag/llm_client.py
Groq LLM client with tenacity retry (rate limits, timeouts, JSON parse errors).
Strips markdown fences from output and auto-repairs malformed JSON.
"""
import json
import logging
import re
import time
from typing import Any, Dict, Optional

from groq import Groq, RateLimitError, APITimeoutError, APIStatusError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    before_sleep_log,
    RetryError,
)

from config.settings import get_settings

logger = logging.getLogger(__name__)

_groq_client: Optional[Groq] = None


def get_groq_client() -> Groq:
    """Return a cached Groq client."""
    global _groq_client
    if _groq_client is None:
        settings = get_settings()
        _groq_client = Groq(api_key=settings.groq_api_key)
        logger.info("Groq client initialised (model: %s).", settings.groq_model)
    return _groq_client


def _strip_markdown_fences(text: str) -> str:
    """Remove ```json ... ``` or ``` ... ``` fences if present."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _extract_json_from_text(text: str) -> str:
    """
    Try to extract a JSON object from text that may have surrounding prose.
    Finds the first '{' and the matching '}' via bracket counting.
    """
    start = text.find("{")
    if start == -1:
        return text  # No JSON found — will fail downstream

    depth = 0
    for i, ch in enumerate(text[start:], start=start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return text[start:]  # Truncated — return what we have


@retry(
    retry=retry_if_exception_type((RateLimitError, APITimeoutError, APIStatusError, json.JSONDecodeError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=False,
)
def _call_groq_with_retry(messages: list, model: str, temperature: float = 0.3) -> str:
    """
    Make a Groq API call with tenacity retry on rate limits and timeouts.
    Returns the raw response text.
    """
    client = get_groq_client()
    start_ts = time.monotonic()

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=4096,
    )

    latency_ms = int((time.monotonic() - start_ts) * 1000)
    raw_text = response.choices[0].message.content or ""
    logger.info("Groq responded in %dms (%d chars).", latency_ms, len(raw_text))
    return raw_text


def call_llm(
    messages: list,
    temperature: float = 0.3,
) -> Dict[str, Any]:
    """
    Call the Groq LLM, parse JSON response, and handle repair on failure.

    Args:
        messages:    List of message dicts for the chat completion API.
        temperature: Sampling temperature (lower = more deterministic).

    Returns:
        Parsed JSON dict.

    Raises:
        ValueError: If JSON cannot be parsed after all retries.
    """
    settings = get_settings()
    model = settings.groq_model

    try:
        raw_text = _call_groq_with_retry(messages, model, temperature)
    except RetryError as exc:
        logger.error("All Groq retry attempts exhausted: %s", exc)
        raise ValueError("LLM call failed after all retries.") from exc

    # ── Try to parse JSON ─────────────────────────────────────────────────────
    cleaned = _strip_markdown_fences(raw_text)
    extracted = _extract_json_from_text(cleaned)

    try:
        return json.loads(extracted)
    except json.JSONDecodeError as first_err:
        logger.warning("Initial JSON parse failed: %s. Attempting repair...", first_err)

        # ── JSON repair attempt via LLM ───────────────────────────────────────
        repair_messages = [
            {
                "role": "user",
                "content": (
                    "The following text is supposed to be valid JSON but has a syntax error. "
                    "Fix it and return ONLY the corrected JSON, no explanation:\n\n"
                    f"{extracted}"
                ),
            }
        ]
        try:
            repaired_raw = _call_groq_with_retry(repair_messages, model, temperature=0.0)
            repaired_cleaned = _strip_markdown_fences(repaired_raw)
            repaired_extracted = _extract_json_from_text(repaired_cleaned)
            result = json.loads(repaired_extracted)
            logger.info("JSON repair succeeded.")
            return result
        except (json.JSONDecodeError, RetryError, Exception) as repair_err:
            logger.error(
                "JSON repair also failed.\nOriginal: %s\nRepair error: %s",
                raw_text[:500],
                repair_err,
            )
            raise ValueError(
                f"LLM returned unparseable JSON after repair attempt. "
                f"Raw (first 300 chars): {raw_text[:300]}"
            ) from repair_err


def call_llm_plain(prompt: str, temperature: float = 0.0) -> str:
    """
    Call the Groq LLM with a plain string prompt (for yes/no checks etc.).

    Returns:
        Raw string response (not JSON-parsed).
    """
    settings = get_settings()
    messages = [{"role": "user", "content": prompt}]
    try:
        return _call_groq_with_retry(messages, settings.groq_model, temperature)
    except RetryError as exc:
        logger.error("Plain LLM call failed: %s", exc)
        return ""
