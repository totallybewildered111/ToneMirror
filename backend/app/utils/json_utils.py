"""JSON extraction and parsing utilities for LLM output.

Handles the common failure modes of LLM JSON generation:
- Markdown code fences (```json ... ```)
- Leading/trailing whitespace and newlines
- Trailing commas before } or ]
- Control characters inside strings
- Partial JSON embedded in explanatory text
"""

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class LLMJSONError(Exception):
    """Raised when JSON cannot be extracted or validated from LLM output."""

    def __init__(self, message: str, raw_text: str | None = None) -> None:
        super().__init__(message)
        self.raw_text = raw_text


def _strip_code_fences(text: str) -> str:
    """Remove markdown code fences if present."""
    # Match ```json ... ``` or ``` ... ```
    match = re.search(r"```(?:json|JSON)?\s*\n?(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()


def _fix_trailing_commas(text: str) -> str:
    """Remove trailing commas before closing brackets/braces."""
    # ,] -> ]  and ,} -> }
    text = re.sub(r",\s*]", "]", text)
    text = re.sub(r",\s*}", "}", text)
    return text


def _fix_control_chars(text: str) -> str:
    """Remove unescaped control characters inside JSON strings."""
    # Replace literal newlines/tabs inside strings with escaped versions
    # This is a best-effort fix for common LLM output issues
    text = re.sub(r"(?<=\")\s*\n\s*(?=\")", "\\n", text)
    return text


def extract_json_from_text(text: str) -> dict | list:
    """Extract a JSON object or array from text that may contain other content.

    Handles these cases in order:
    1. Markdown code blocks (```json ... ```)
    2. Direct JSON parse of the full text
    3. Finding the outermost { } or [ ] boundaries
    4. Trailing comma repair + retry
    5. Raises LLMJSONError if all attempts fail

    Args:
        text: Raw text from LLM that should contain JSON.

    Returns:
        Parsed dict or list.

    Raises:
        LLMJSONError: If no valid JSON can be extracted.
    """
    if not text or not text.strip():
        raise LLMJSONError("Empty text provided", raw_text=text)

    original_text = text

    # Step 1: Strip code fences
    cleaned = _strip_code_fences(text)

    # Step 2: Try direct parse
    try:
        result = json.loads(cleaned)
        if isinstance(result, (dict, list)):
            return result
    except (json.JSONDecodeError, ValueError):
        pass

    # Step 3: Find JSON boundaries
    json_text = cleaned
    start_brace = cleaned.find("{")
    start_bracket = cleaned.find("[")

    # Determine which opening comes first
    if start_brace == -1 and start_bracket == -1:
        raise LLMJSONError("No JSON object or array found", raw_text=original_text)

    if start_brace != -1 and (start_bracket == -1 or start_brace < start_bracket):
        end = cleaned.rfind("}")
        if end > start_brace:
            json_text = cleaned[start_brace : end + 1]
    elif start_bracket != -1:
        end = cleaned.rfind("]")
        if end > start_bracket:
            json_text = cleaned[start_bracket : end + 1]

    try:
        result = json.loads(json_text)
        if isinstance(result, (dict, list)):
            return result
    except (json.JSONDecodeError, ValueError):
        pass

    # Step 4: Fix trailing commas and retry
    fixed = _fix_trailing_commas(json_text)
    try:
        result = json.loads(fixed)
        if isinstance(result, (dict, list)):
            return result
    except (json.JSONDecodeError, ValueError):
        pass

    # Step 5: Fix control chars and retry
    fixed2 = _fix_control_chars(fixed)
    try:
        result = json.loads(fixed2)
        if isinstance(result, (dict, list)):
            return result
    except (json.JSONDecodeError, ValueError):
        pass

    raise LLMJSONError(
        "Could not extract valid JSON from LLM output after all repair attempts",
        raw_text=original_text[:500],
    )


def safe_parse_json(text: str, model_class: type[T]) -> T:
    """Parse text as JSON and validate against a Pydantic model.

    Args:
        text: Raw text that should contain JSON.
        model_class: Pydantic model class to validate against.

    Returns:
        Validated Pydantic model instance.

    Raises:
        LLMJSONError: If JSON extraction or Pydantic validation fails.
    """
    data = extract_json_from_text(text)
    try:
        return model_class.model_validate(data)
    except ValidationError as e:
        raise LLMJSONError(
            f"Pydantic validation failed for {model_class.__name__}: {e}",
            raw_text=text[:500],
        ) from e
