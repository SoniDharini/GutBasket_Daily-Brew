"""Unit tests for shared Groq LLM service (mocked — no live API calls)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from groq import APIConnectionError, APITimeoutError, AuthenticationError, RateLimitError

from brewbuddy.llm_service import LLMConfigError, LLMService, call_llm


def _fake_response(
    *,
    content: str = "Hello from Brew Buddy",
    finish_reason: str = "stop",
    prompt_tokens: int | None = 100,
    completion_tokens: int | None = 20,
    include_usage: bool = True,
):
    usage = None
    if include_usage:
        usage = SimpleNamespace(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=(prompt_tokens or 0) + (completion_tokens or 0),
            model_dump=lambda: {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": (prompt_tokens or 0) + (completion_tokens or 0),
            },
        )
    message = SimpleNamespace(content=content, reasoning=None)
    choice = SimpleNamespace(message=message, finish_reason=finish_reason)
    return SimpleNamespace(choices=[choice], usage=usage)


def _service_with_mock_client(mock_create) -> LLMService:
    svc = LLMService(api_key="test-key", max_retries=2, model="openai/gpt-oss-20b")
    client = MagicMock()
    client.chat.completions.create = mock_create
    svc._client = client
    return svc


def test_complete_success_uses_provider_tokens() -> None:
    mock_create = MagicMock(return_value=_fake_response())
    svc = _service_with_mock_client(mock_create)
    result = svc.complete("system", "user question")

    assert result.status == "ok"
    assert result.answer == "Hello from Brew Buddy"
    assert result.input_tokens == 100
    assert result.output_tokens == 20
    assert result.llm_calls == 1
    assert result.retry_attempts == 0
    assert result.finish_reason == "stop"
    assert result.truncated is False
    kwargs = mock_create.call_args.kwargs
    assert kwargs["model"] == "openai/gpt-oss-20b"
    assert kwargs["temperature"] == 0.2
    assert kwargs["reasoning_effort"] == "low"
    assert kwargs["max_completion_tokens"] == 1024
    assert kwargs["include_reasoning"] is False


def test_missing_api_key() -> None:
    svc = LLMService(api_key="")
    result = svc.complete("s", "u")
    assert result.status == "error"
    assert result.llm_calls == 0
    assert "GROQ_API_KEY" in (result.error or "")


def test_authentication_error_not_retried() -> None:
    mock_create = MagicMock(
        side_effect=AuthenticationError(
            "bad key", response=MagicMock(status_code=401), body=None
        )
    )
    svc = _service_with_mock_client(mock_create)
    result = svc.complete("s", "u")
    assert result.status == "error"
    assert result.llm_calls == 1
    assert "API key" in (result.error or "")


def test_rate_limit_retries_then_succeeds() -> None:
    response = MagicMock()
    response.headers = {"retry-after": "0"}
    rate_err = RateLimitError("slow down", response=response, body=None)
    mock_create = MagicMock(
        side_effect=[rate_err, _fake_response(content="Recovered")]
    )
    svc = _service_with_mock_client(mock_create)
    result = svc.complete("s", "u")
    assert result.status == "ok"
    assert result.answer == "Recovered"
    assert result.llm_calls == 2
    assert result.retry_attempts == 1


def test_timeout_exhausted_retries() -> None:
    mock_create = MagicMock(side_effect=APITimeoutError(request=MagicMock()))
    svc = LLMService(api_key="test-key", max_retries=1)
    client = MagicMock()
    client.chat.completions.create = mock_create
    svc._client = client

    with patch("brewbuddy.llm_service.time.sleep", return_value=None):
        result = svc.complete("s", "u")

    assert result.status == "error"
    assert result.llm_calls == 2  # initial + 1 retry
    assert result.retry_attempts == 1
    assert "Exhausted retries" in (result.error or "")


def test_connection_error_retry() -> None:
    mock_create = MagicMock(
        side_effect=[
            APIConnectionError(request=MagicMock(), message="network"),
            _fake_response(),
        ]
    )
    svc = _service_with_mock_client(mock_create)
    with patch("brewbuddy.llm_service.time.sleep", return_value=None):
        result = svc.complete("s", "u")
    assert result.status == "ok"
    assert result.retry_attempts == 1


def test_empty_answer() -> None:
    mock_create = MagicMock(return_value=_fake_response(content="  "))
    svc = _service_with_mock_client(mock_create)
    result = svc.complete("s", "u")
    assert result.status == "empty"


def test_truncated_answer() -> None:
    mock_create = MagicMock(
        return_value=_fake_response(content="Partial...", finish_reason="length")
    )
    svc = _service_with_mock_client(mock_create)
    result = svc.complete("s", "u")
    assert result.status == "truncated"
    assert result.truncated is True


def test_missing_usage_metadata() -> None:
    mock_create = MagicMock(
        return_value=_fake_response(include_usage=False, content="Answer")
    )
    svc = _service_with_mock_client(mock_create)
    result = svc.complete("s", "u")
    assert result.status == "missing_usage"
    assert result.input_tokens is None
    assert result.output_tokens is None
    assert result.answer == "Answer"


def test_call_llm_tuple_helper() -> None:
    mock_create = MagicMock(return_value=_fake_response())
    svc = _service_with_mock_client(mock_create)
    with patch("brewbuddy.llm_service.get_llm_service", return_value=svc):
        answer, tin, tout = call_llm("sys", "user")
    assert answer == "Hello from Brew Buddy"
    assert tin == 100
    assert tout == 20


def test_ensure_client_raises_without_key() -> None:
    svc = LLMService(api_key="   ")
    with pytest.raises(LLMConfigError):
        svc._ensure_client()


def test_sdk_client_disables_duplicate_retries() -> None:
    with patch("brewbuddy.llm_service.Groq") as groq_cls:
        groq_cls.return_value = MagicMock()
        svc = LLMService(api_key="abc")
        svc._ensure_client()
        assert groq_cls.call_args.kwargs["max_retries"] == 0
