"""Custom exception hierarchy for ToneMirror LLM integration.

All LLM-related exceptions inherit from LLMError so callers can catch
the base class for broad error handling or specific subclasses for
fine-grained control.
"""

from __future__ import annotations


class LLMError(Exception):
    """Base class for all LLM-related errors."""

    def __init__(self, message: str, *, raw_output: str | None = None) -> None:
        super().__init__(message)
        self.raw_output = raw_output


class LLMConfigurationError(LLMError):
    """Raised when LLM configuration is invalid or incomplete at startup."""


class LLMRequestError(LLMError):
    """Raised when an HTTP request to the LLM API fails (non-timeout)."""

    def __init__(self, message: str, *, status_code: int | None = None, **kw) -> None:
        super().__init__(message, **kw)
        self.status_code = status_code


class LLMTimeoutError(LLMError):
    """Raised when an LLM API request times out."""


class LLMResponseFormatError(LLMError):
    """Raised when the LLM returns a response that cannot be parsed as JSON
    or does not match the expected structure."""


class LLMValidationError(LLMError):
    """Raised when the parsed LLM output fails Pydantic validation
    or business-rule checks (e.g. invalid risk positions)."""
