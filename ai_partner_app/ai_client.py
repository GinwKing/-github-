"""OpenAI-compatible chat client with friendly error messages."""

from __future__ import annotations

from typing import Any, Iterable

from openai import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenAI,
    PermissionDeniedError,
    RateLimitError,
)

from .config import AppConfig


def create_client(config: AppConfig) -> OpenAI:
    """Create a client lazily so the app can start before configuration exists."""
    return OpenAI(
        api_key=config.api_key.strip(),
        base_url=config.base_url.strip(),
        timeout=60.0,
        max_retries=1,
    )


def stream_chat(config: AppConfig, messages: Iterable[dict[str, str]]) -> Iterable[str]:
    """Stream assistant text chunks from an OpenAI-compatible API."""
    request: dict[str, Any] = {
        "model": config.model.strip(),
        "messages": list(messages),
        "stream": True,
    }
    if config.enable_thinking:
        request["reasoning_effort"] = "high"
        request["extra_body"] = {"thinking": {"type": "enabled"}}

    response = create_client(config).chat.completions.create(**request)

    for chunk in response:
        choices = getattr(chunk, "choices", None)
        if not choices:
            continue
        delta = getattr(choices[0], "delta", None)
        if delta is None:
            continue
        content = getattr(delta, "content", None)
        if content:
            yield content


def _clean_message(exc: Exception) -> str:
    message = getattr(exc, "message", None) or str(exc)
    message = " ".join(str(message).split())
    return message[:300]


def friendly_error(exc: Exception) -> str:
    """Map SDK exceptions to actionable Chinese messages."""
    if isinstance(exc, AuthenticationError):
        return "API Key 无效或未被授权，请检查密钥是否正确、是否过期。"
    if isinstance(exc, PermissionDeniedError):
        return "没有访问该模型或接口的权限，请检查密钥权限和模型名称。"
    if isinstance(exc, NotFoundError):
        return "接口地址或模型名称不正确。请确认接口是 OpenAI 兼容格式，并检查模型名。"
    if isinstance(exc, RateLimitError):
        return "请求过于频繁或账户额度不足，请稍后再试或更换密钥。"
    if isinstance(exc, APITimeoutError):
        return "请求超时，请检查网络或稍后重试。"
    if isinstance(exc, APIConnectionError):
        return "无法连接到接口地址，请检查网络、代理设置和 API 接口链接。"
    if isinstance(exc, BadRequestError):
        return f"接口拒绝了请求参数：{_clean_message(exc)}。请检查模型名，必要时关闭“推理/思考模式”。"
    if isinstance(exc, APIStatusError):
        return f"接口返回 HTTP {exc.status_code}：{_clean_message(exc)}"
    if isinstance(exc, APIError):
        return f"接口调用失败：{_clean_message(exc)}"
    return f"发生未知错误：{_clean_message(exc)}"
