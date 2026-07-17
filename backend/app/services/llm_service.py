"""LLM service: OpenAI-compatible chat completions client."""

import json

import httpx
from pydantic import BaseModel, ValidationError

from app.config import settings
from app.logging_config import get_logger
from app.prompts.analysis_prompt import build_analysis_prompt
from app.prompts.rewrite_prompt import build_rewrite_prompt
from app.prompts.review_prompt import build_review_prompt
from app.schemas.analyze import AnalysisResult
from app.schemas.rewrite import RewriteResult
from app.utils.json_utils import extract_json_from_text

logger = get_logger(__name__)


class LLMClient:
    """Async HTTP client for OpenAI-compatible chat completions API."""

    def __init__(self) -> None:
        self._base_url = settings.LLM_BASE_URL
        self._api_key = settings.LLM_API_KEY
        self._model = settings.LLM_MODEL
        self._timeout = settings.LLM_TIMEOUT

    async def call_llm(
        self,
        messages: list[dict[str, str]],
        response_model: type[BaseModel] | None = None,
    ) -> dict | str:
        """Send a chat completion request and return the parsed response.

        Args:
            messages: List of chat messages in OpenAI format.
            response_model: Optional Pydantic model for JSON validation.

        Returns:
            Parsed dict if response_model provided, otherwise raw text.

        Raises:
            RuntimeError: If the API call fails after retry.
        """
        url = f"{self._base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": messages,
            "temperature": 0.3,
        }

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            # First attempt
            response_text = await self._make_request(client, url, headers, payload)

            if response_model:
                try:
                    data = extract_json_from_text(response_text)
                    return response_model.model_validate(data).model_dump()
                except (ValueError, ValidationError) as e:
                    logger.warning("LLM response validation failed, sending repair request: %s", e)
                    # Send repair request
                    repair_messages = messages + [
                        {"role": "assistant", "content": response_text},
                    ] + build_review_prompt(response_text)
                    response_text = await self._make_request(client, url, headers, {
                        **payload,
                        "messages": repair_messages,
                    })
                    try:
                        data = extract_json_from_text(response_text)
                        return response_model.model_validate(data).model_dump()
                    except (ValueError, ValidationError) as e2:
                        raise RuntimeError(f"LLM response failed validation after repair: {e2}")

            return response_text

    async def _make_request(
        self,
        client: httpx.AsyncClient,
        url: str,
        headers: dict,
        payload: dict,
    ) -> str:
        """Make a single HTTP request and extract the assistant's reply."""
        try:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            logger.error("LLM API HTTP error: %d (model=%s)", e.response.status_code, self._model)
            raise RuntimeError(f"LLM API returned {e.response.status_code}") from e
        except httpx.RequestError as e:
            logger.error("LLM API request error: %s", e)
            raise RuntimeError(f"LLM API request failed: {e}") from e


_client = LLMClient()


async def analyze_with_llm(
    text: str,
    scene: str,
    audience: str,
    relationship: str,
) -> AnalysisResult:
    """Run analysis using the LLM backend."""
    messages = build_analysis_prompt(text, scene, audience, relationship)
    result_data = await _client.call_llm(messages, response_model=AnalysisResult)
    return AnalysisResult.model_validate(result_data)


async def rewrite_with_llm(
    text: str,
    analysis: AnalysisResult,
    mode: str,
) -> RewriteResult:
    """Run rewrite using the LLM backend."""
    messages = build_rewrite_prompt(text, analysis, mode)
    result_data = await _client.call_llm(messages, response_model=RewriteResult)
    return RewriteResult.model_validate(result_data)
