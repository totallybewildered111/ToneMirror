"""LLM model listing service.

Fetches available models from OpenAI-compatible /models endpoint
using temporary configuration.
"""

from __future__ import annotations

import httpx

from app.logging_config import get_logger
from app.schemas.llm_settings import ModelInfo, ModelListRequest, ModelListResult

logger = get_logger(__name__)

# Maximum models to return to avoid frontend lag
_MAX_MODELS = 200


async def list_models(req: ModelListRequest) -> ModelListResult:
    """Fetch available models from the provider's /models endpoint.

    If no API key is provided in the request, falls back to the stored
    encrypted key from the secret storage service.
    """
    base_url = req.base_url.rstrip("/")

    # Resolve API key: use stored key if not provided in request
    api_key = req.api_key
    if not api_key:
        try:
            from app.services.secret_storage_service import get_secret_service
            api_key = get_secret_service().load_api_key()
        except Exception:
            pass
    api_key = api_key or "ollama"

    headers = {
        "Authorization": f"Bearer {api_key}",
    }

    try:
        async with httpx.AsyncClient(
            base_url=base_url,
            timeout=httpx.Timeout(30.0, connect=10.0),
            follow_redirects=False,
        ) as client:
            resp = await client.get("/models", headers=headers)
    except httpx.ConnectError:
        return ModelListResult(
            success=False,
            message="无法连接到目标服务，请检查 Base URL。",
            warnings=["连接失败"],
        )
    except httpx.TimeoutException:
        return ModelListResult(
            success=False,
            message="请求超时，请检查网络连接。",
            warnings=["超时"],
        )
    except Exception as exc:
        return ModelListResult(
            success=False,
            message=f"请求失败: {type(exc).__name__}",
        )

    if resp.status_code == 401:
        return ModelListResult(
            success=False,
            message="认证失败，请检查 API Key。",
        )

    if resp.status_code == 404:
        return ModelListResult(
            success=False,
            message="当前服务未提供兼容的模型列表接口，你仍然可以手动输入模型名称。",
            warnings=["404 on /models endpoint"],
        )

    if resp.status_code != 200:
        return ModelListResult(
            success=False,
            message=f"服务商返回异常状态码 {resp.status_code}。",
        )

    try:
        data = resp.json()
    except Exception:
        return ModelListResult(
            success=False,
            message="服务返回了非 JSON 响应。",
        )

    # Parse OpenAI-compatible model list
    raw_models = data.get("data", [])
    if not isinstance(raw_models, list):
        return ModelListResult(
            success=False,
            message="模型列表格式异常。",
        )

    models: list[ModelInfo] = []
    for item in raw_models[:_MAX_MODELS]:
        if isinstance(item, dict):
            model_id = item.get("id", "")
            if model_id:
                models.append(ModelInfo(
                    id=model_id,
                    label=model_id,
                    owned_by=item.get("owned_by", ""),
                    recommended=False,
                ))
        elif isinstance(item, str):
            models.append(ModelInfo(id=item, label=item))

    # Sort alphabetically
    models.sort(key=lambda m: m.id.lower())

    return ModelListResult(
        success=True,
        models=models,
        message=f"成功获取 {len(models)} 个模型。" if models else "模型列表为空。",
    )
