"""JSON extraction and parsing utilities for LLM output."""

import json
import re
from typing import Type, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


def extract_json_from_text(text: str) -> dict:
    """Extract JSON from text that may contain markdown code blocks or extra text."""
    # Try to find JSON in markdown code blocks
    code_block_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if code_block_match:
        try:
            return json.loads(code_block_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Try direct JSON parse
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    # Try to find JSON object boundaries
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not extract valid JSON from text")


def safe_parse_json(text: str, model_class: Type[T]) -> T:
    """Parse text as JSON and validate with a Pydantic model.

    Args:
        text: Raw text that should contain JSON.
        model_class: Pydantic model class to validate against.

    Returns:
        Validated Pydantic model instance.

    Raises:
        ValueError: If JSON cannot be extracted or validation fails.
    """
    data = extract_json_from_text(text)
    try:
        return model_class.model_validate(data)
    except ValidationError as e:
        raise ValueError(f"JSON validation failed: {e}")
