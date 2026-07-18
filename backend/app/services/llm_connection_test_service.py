"""LLM connection test service.

Tests connectivity using temporary configuration without modifying
the active settings. Reports structured results with staged error diagnosis.
"""

from __future__ import annotations

import ipaddress
import re
import time
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.logging_config import get_logger
from app.schemas.llm_settings import ConnectionTestRequest, ConnectionTestResult

logger = get_logger(__name__)

# Private IP ranges for SSRF protection
_PRIVATE_RANGES = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def _is_private_url(url: str) -> bool:
    """Check if a URL points to a private/local address."""
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname or ""
        if hostname in ("localhost", "127.0.0.1", "::1"):
            return True
        try:
            ip = ipaddress.ip_address(hostname)
            return any(ip in net for net in _PRIVATE_RANGES)
        except ValueError:
            return False
    except Exception:
        return False


def _validate_request(req: ConnectionTestRequest) -> list[str]:
    """Validate the test request and return list of issues."""
    issues = []
    if not req.base_url:
        issues.append("Base URL 不能为空")
    if not req.model:
        issues.append("模型名称不能为空")
    if req.api_style not in ("chat_completions", "responses"):
        issues.append("API 风格不合法")
    # SSRF check
    if req.base_url and not settings.ALLOW_PRIVATE_LLM_ENDPOINTS:
        if _is_private_url(req.base_url):
            issues.append("不允许访问私有网络地址（可通过 ALLOW_PRIVATE_LLM_ENDPOINTS=true 解除限制）")
    # Ollama exception: allow no key for localhost
    is_local = _is_private_url(req.base_url) if req.base_url else False
    if not req.api_key and not is_local:
        issues.append("API Key 未提供")
    return issues


async def test_connection(req: ConnectionTestRequest) -> ConnectionTestResult:
    """Test LLM connection with the given temporary configuration.

    If no API key is provided in the request, falls back to the stored
    encrypted key from the secret storage service.
    """
    start = time.monotonic()

    # Resolve API key: use stored key if not provided in request
    if not req.api_key:
        try:
            from app.services.secret_storage_service import get_secret_service
            stored_key = get_secret_service().load_api_key()
            if stored_key:
                req = req.model_copy(update={"api_key": stored_key})
        except Exception:
            pass

    # Stage 1: Validation
    issues = _validate_request(req)
    if issues:
        return ConnectionTestResult(
            success=False,
            stage="validation",
            latency_ms=0,
            message="配置校验失败: " + "; ".join(issues),
            error_code="VALIDATION_FAILED",
            suggestions=issues,
        )

    base_url = req.base_url.rstrip("/")
    api_key = req.api_key or "ollama"
    model = req.model

    # Stage 2: Connectivity — try a lightweight model call
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    if req.api_style == "responses":
        payload = {
            "model": model,
            "input": [{"role": "user", "content": "Reply with exactly: OK"}],
            "temperature": 0,
            "max_output_tokens": 10,
        }
        endpoint = "/responses"
    else:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
            "temperature": 0,
            "max_tokens": 10,
        }
        endpoint = "/chat/completions"

    try:
        async with httpx.AsyncClient(
            base_url=base_url,
            timeout=httpx.Timeout(req.timeout_seconds, connect=10.0),
            follow_redirects=False,
            max_redirects=0,
        ) as client:
            try:
                resp = await client.post(endpoint, json=payload, headers=headers)
            except httpx.ConnectError as exc:
                latency = round((time.monotonic() - start) * 1000)
                return ConnectionTestResult(
                    success=False,
                    stage="connection",
                    latency_ms=latency,
                    message="无法连接到目标服务，请检查 Base URL 是否正确以及服务是否正在运行。",
                    error_code="CONNECTION_REFUSED",
                    suggestions=[
                        "确认 Base URL 是否正确",
                        "确认目标服务是否正在运行",
                        "如果是 Ollama，确认已执行 ollama serve",
                    ],
                )
            except httpx.TimeoutException:
                latency = round((time.monotonic() - start) * 1000)
                return ConnectionTestResult(
                    success=False,
                    stage="timeout",
                    latency_ms=latency,
                    message=f"连接超时（{req.timeout_seconds}秒），请检查网络或增加超时时间。",
                    error_code="TIMEOUT",
                    suggestions=["增加超时时间", "检查网络连接", "确认服务地址是否可达"],
                )

    except Exception as exc:
        latency = round((time.monotonic() - start) * 1000)
        return ConnectionTestResult(
            success=False,
            stage="unknown",
            latency_ms=latency,
            message=f"连接过程发生异常: {type(exc).__name__}",
            error_code="UNKNOWN_ERROR",
        )

    latency = round((time.monotonic() - start) * 1000)
    status = resp.status_code

    # Stage 3: Authentication check
    if status == 401:
        return ConnectionTestResult(
            success=False,
            stage="authentication",
            latency_ms=latency,
            http_status=status,
            message="认证失败，请检查 API Key。",
            error_code="AUTHENTICATION_FAILED",
            suggestions=[
                "确认 API Key 是否完整",
                "确认 Base URL 是否属于该服务商",
                "确认该 Key 是否具有模型访问权限",
            ],
        )

    if status == 403:
        return ConnectionTestResult(
            success=False,
            stage="authentication",
            latency_ms=latency,
            http_status=status,
            message="访问被拒绝，请检查 API Key 权限。",
            error_code="FORBIDDEN",
            suggestions=["确认 API Key 权限", "确认账号是否有访问该模型的权限"],
        )

    # Stage 4: Rate limit
    if status == 429:
        return ConnectionTestResult(
            success=False,
            stage="rate_limit",
            latency_ms=latency,
            http_status=status,
            message="请求频率超限，请稍后重试。",
            error_code="RATE_LIMITED",
            suggestions=["稍后重试", "检查账号的 API 调用配额"],
        )

    # Stage 5: Model not found
    if status == 404:
        return ConnectionTestResult(
            success=False,
            stage="model_not_found",
            latency_ms=latency,
            http_status=status,
            model=model,
            message="服务可以访问，但当前模型不可用。请检查模型名称或从模型列表中重新选择。",
            error_code="MODEL_NOT_FOUND",
            suggestions=[
                "检查模型名称拼写",
                "使用「获取模型列表」确认可用模型",
                "确认该服务商是否支持此模型",
            ],
        )

    # Stage 6: Other errors
    if status != 200:
        return ConnectionTestResult(
            success=False,
            stage="provider_error",
            latency_ms=latency,
            http_status=status,
            message=f"服务商返回异常状态码 {status}。",
            error_code="PROVIDER_ERROR",
        )

    # Stage 7: Parse response
    try:
        data = resp.json()
    except Exception:
        return ConnectionTestResult(
            success=False,
            stage="response_format",
            latency_ms=latency,
            http_status=status,
            message="服务返回了非 JSON 响应。",
            error_code="INVALID_RESPONSE_FORMAT",
        )

    # Success
    return ConnectionTestResult(
        success=True,
        stage="model_response",
        latency_ms=latency,
        http_status=status,
        model=model,
        api_style=req.api_style,
        message="连接成功，模型已返回有效响应。",
    )
