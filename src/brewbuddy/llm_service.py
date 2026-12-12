"""Shared Groq LLM integration for baseline and optimized assistants.

Uses identical generation settings for both versions. Token counts come from
provider usage metadata only (never estimated from answer length).
"""

from __future__ import annotations

import random
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    Groq,
    NotFoundError,
    RateLimitError,
)

from brewbuddy import config

# Transient failures we retry. Auth / not-found / bad-request are not retried.
_RETRYABLE = (APIConnectionError, APITimeoutError, RateLimitError)


@dataclass
class LLMResult:
    """Normalized LLM call outcome."""

    answer: str
    input_tokens: Optional[int]
    output_tokens: Optional[int]
    cached_tokens: Optional[int]
    finish_reason: Optional[str]
    truncated: bool
    llm_calls: int
    retry_attempts: int
    status: str  # ok | error | empty | truncated | missing_usage
    error: Optional[str] = None
    model: str = ""
    latency_s: float = 0.0
    raw_usage: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class LLMConfigError(RuntimeError):
    """Missing or invalid LLM configuration."""


class LLMService:
    """Thin Groq chat-completions wrapper with bounded application retries."""

    def __init__(
        self,
        *,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        reasoning_effort: Optional[str] = None,
        max_completion_tokens: Optional[int] = None,
        max_retries: int = 3,
        timeout_s: float = 60.0,
    ) -> None:
        self.api_key = api_key if api_key is not None else config.GROQ_API_KEY
        self.model = model or config.GROQ_MODEL
        self.temperature = (
            config.GROQ_TEMPERATURE if temperature is None else temperature
        )
        self.reasoning_effort = reasoning_effort or config.GROQ_REASONING_EFFORT
        self.max_completion_tokens = (
            config.GROQ_MAX_COMPLETION_TOKENS
            if max_completion_tokens is None
            else max_completion_tokens
        )
        self.max_retries = max_retries
        self.timeout_s = timeout_s
        self._client: Optional[Groq] = None

    def _ensure_client(self) -> Groq:
        if not self.api_key or not str(self.api_key).strip():
            raise LLMConfigError(
                "GROQ_API_KEY is missing. Copy .env.example to .env and set the key."
            )
        if self._client is None:
            # Disable SDK retries so application-level retries are not duplicated.
            self._client = Groq(
                api_key=self.api_key.strip(),
                max_retries=0,
                timeout=self.timeout_s,
            )
        return self._client

    def _extract_usage(self, response: Any) -> tuple[
        Optional[int], Optional[int], Optional[int], dict[str, Any]
    ]:
        usage = getattr(response, "usage", None)
        if usage is None:
            return None, None, None, {}

        raw: dict[str, Any] = {}
        if hasattr(usage, "model_dump"):
            raw = usage.model_dump()
        elif isinstance(usage, dict):
            raw = dict(usage)

        prompt = getattr(usage, "prompt_tokens", None)
        completion = getattr(usage, "completion_tokens", None)
        if prompt is None and isinstance(raw, dict):
            prompt = raw.get("prompt_tokens")
        if completion is None and isinstance(raw, dict):
            completion = raw.get("completion_tokens")

        # Groq CompletionUsage in SDK 0.33.0 has no cached_tokens field.
        # Inspect nested details if a future SDK adds them.
        cached: Optional[int] = None
        details = getattr(usage, "prompt_tokens_details", None)
        if details is not None:
            cached = getattr(details, "cached_tokens", None)
        if cached is None and isinstance(raw, dict):
            nested = raw.get("prompt_tokens_details") or {}
            if isinstance(nested, dict):
                cached = nested.get("cached_tokens")
            cached = raw.get("cached_tokens", cached)

        return prompt, completion, cached, raw

    def _retry_after_seconds(self, exc: Exception, attempt: int) -> float:
        """Honor Retry-After when present; otherwise exponential backoff + jitter."""
        header_val: Optional[str] = None
        response = getattr(exc, "response", None)
        if response is not None:
            headers = getattr(response, "headers", None) or {}
            try:
                header_val = headers.get("retry-after") or headers.get("Retry-After")
            except Exception:
                header_val = None
        if header_val:
            try:
                return max(0.0, float(header_val))
            except ValueError:
                pass
        base = min(2 ** attempt, 30)
        return base + random.uniform(0, 0.5)

    def complete(self, system: str, user: str) -> LLMResult:
        """Call Groq chat completions and return a normalized result."""
        started = time.perf_counter()
        llm_calls = 0
        retry_attempts = 0
        last_error: Optional[str] = None

        try:
            client = self._ensure_client()
        except LLMConfigError as exc:
            return LLMResult(
                answer="",
                input_tokens=None,
                output_tokens=None,
                cached_tokens=None,
                finish_reason=None,
                truncated=False,
                llm_calls=0,
                retry_attempts=0,
                status="error",
                error=str(exc),
                model=self.model,
                latency_s=round(time.perf_counter() - started, 4),
            )

        for attempt in range(self.max_retries + 1):
            try:
                llm_calls += 1
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    temperature=self.temperature,
                    max_completion_tokens=self.max_completion_tokens,
                    reasoning_effort=self.reasoning_effort,
                    # Do not return internal reasoning traces to callers.
                    include_reasoning=False,
                )

                choice = response.choices[0] if response.choices else None
                if choice is None:
                    return LLMResult(
                        answer="",
                        input_tokens=None,
                        output_tokens=None,
                        cached_tokens=None,
                        finish_reason=None,
                        truncated=False,
                        llm_calls=llm_calls,
                        retry_attempts=retry_attempts,
                        status="empty",
                        error="Provider returned no choices.",
                        model=self.model,
                        latency_s=round(time.perf_counter() - started, 4),
                    )

                message = choice.message
                answer = (getattr(message, "content", None) or "").strip()
                finish_reason = getattr(choice, "finish_reason", None)
                truncated = finish_reason == "length"

                prompt_tokens, completion_tokens, cached_tokens, raw_usage = (
                    self._extract_usage(response)
                )

                if not answer:
                    status = "truncated" if truncated else "empty"
                    return LLMResult(
                        answer="",
                        input_tokens=prompt_tokens,
                        output_tokens=completion_tokens,
                        cached_tokens=cached_tokens,
                        finish_reason=finish_reason,
                        truncated=truncated,
                        llm_calls=llm_calls,
                        retry_attempts=retry_attempts,
                        status=status,
                        error=(
                            "Completion truncated before a usable final answer."
                            if truncated
                            else "Provider returned an empty answer."
                        ),
                        model=self.model,
                        latency_s=round(time.perf_counter() - started, 4),
                        raw_usage=raw_usage,
                    )

                if prompt_tokens is None or completion_tokens is None:
                    status = "missing_usage"
                    error = "Provider response missing token usage metadata."
                elif truncated:
                    status = "truncated"
                    error = "finish_reason=length; answer may be incomplete."
                else:
                    status = "ok"
                    error = None

                return LLMResult(
                    answer=answer,
                    input_tokens=prompt_tokens,
                    output_tokens=completion_tokens,
                    cached_tokens=cached_tokens,
                    finish_reason=finish_reason,
                    truncated=truncated,
                    llm_calls=llm_calls,
                    retry_attempts=retry_attempts,
                    status=status,
                    error=error,
                    model=self.model,
                    latency_s=round(time.perf_counter() - started, 4),
                    raw_usage=raw_usage,
                )

            except AuthenticationError as exc:
                return LLMResult(
                    answer="",
                    input_tokens=None,
                    output_tokens=None,
                    cached_tokens=None,
                    finish_reason=None,
                    truncated=False,
                    llm_calls=llm_calls,
                    retry_attempts=retry_attempts,
                    status="error",
                    error=f"Invalid or unauthorized Groq API key: {exc}",
                    model=self.model,
                    latency_s=round(time.perf_counter() - started, 4),
                )
            except NotFoundError as exc:
                return LLMResult(
                    answer="",
                    input_tokens=None,
                    output_tokens=None,
                    cached_tokens=None,
                    finish_reason=None,
                    truncated=False,
                    llm_calls=llm_calls,
                    retry_attempts=retry_attempts,
                    status="error",
                    error=f"Unsupported or unknown model '{self.model}': {exc}",
                    model=self.model,
                    latency_s=round(time.perf_counter() - started, 4),
                )
            except _RETRYABLE as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt >= self.max_retries:
                    break
                retry_attempts += 1
                sleep_s = self._retry_after_seconds(exc, attempt)
                # Retry wait is included in end-to-end latency by design.
                time.sleep(sleep_s)
                continue
            except APIStatusError as exc:
                # Non-retryable HTTP errors (4xx other than rate limit, etc.).
                return LLMResult(
                    answer="",
                    input_tokens=None,
                    output_tokens=None,
                    cached_tokens=None,
                    finish_reason=None,
                    truncated=False,
                    llm_calls=llm_calls,
                    retry_attempts=retry_attempts,
                    status="error",
                    error=f"Groq API error ({getattr(exc, 'status_code', '?')}): {exc}",
                    model=self.model,
                    latency_s=round(time.perf_counter() - started, 4),
                )
            except Exception as exc:  # noqa: BLE001 — surface unexpected failures
                return LLMResult(
                    answer="",
                    input_tokens=None,
                    output_tokens=None,
                    cached_tokens=None,
                    finish_reason=None,
                    truncated=False,
                    llm_calls=llm_calls,
                    retry_attempts=retry_attempts,
                    status="error",
                    error=f"Unexpected LLM failure: {type(exc).__name__}: {exc}",
                    model=self.model,
                    latency_s=round(time.perf_counter() - started, 4),
                )

        return LLMResult(
            answer="",
            input_tokens=None,
            output_tokens=None,
            cached_tokens=None,
            finish_reason=None,
            truncated=False,
            llm_calls=llm_calls,
            retry_attempts=retry_attempts,
            status="error",
            error=f"Exhausted retries ({self.max_retries}). Last error: {last_error}",
            model=self.model,
            latency_s=round(time.perf_counter() - started, 4),
        )


_default_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Process-wide shared service instance."""
    global _default_service
    if _default_service is None:
        _default_service = LLMService()
    return _default_service


def call_llm(system: str, user: str) -> tuple[str, Optional[int], Optional[int]]:
    """Baseline-compatible helper: (answer, input_tokens, output_tokens).

    Raises RuntimeError on hard failures so baseline.py can record status.
    Prefer LLMService.complete() when full metrics are needed.
    """
    result = get_llm_service().complete(system, user)
    if result.status == "error" and not result.answer:
        raise RuntimeError(result.error or "LLM call failed")
    return result.answer, result.input_tokens, result.output_tokens
