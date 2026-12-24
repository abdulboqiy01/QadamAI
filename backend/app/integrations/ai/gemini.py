"""Google Gemini через официальный SDK google-genai (generate_content)."""

import asyncio
import logging
import time
from collections.abc import AsyncIterator
from copy import copy

from google import genai
from google.genai import errors, types

from app.integrations.ai.base import (
    AIBlockedError,
    AIConfigurationError,
    AIError,
    AIRateLimitError,
    AIResponseError,
    AITimeoutError,
    AITransientError,
    ChatTurn,
    SearchError,
)

try:
    import httpx

    _NETWORK: tuple = (httpx.TransportError,)
except ImportError:  # pragma: no cover
    _NETWORK = ()
try:
    import httpx2

    _NETWORK += (httpx2.TransportError,)
except ImportError:  # pragma: no cover
    pass


def map_error(exc: Exception) -> AIError:
    if isinstance(exc, AIError):
        return exc
    if isinstance(exc, errors.APIError):
        code = exc.code or 0
        if code == 429:
            return AIRateLimitError("Gemini: превышен лимит запросов")
        if code in (408, 504):
            return AITimeoutError("Gemini: тайм-аут")
        if code >= 500:
            return AITransientError(f"Gemini: ошибка сервера {code}")
        if code in (401, 403, 404):
            return AIConfigurationError(f"Gemini отклонил ключ или модель (HTTP {code})")
        return AIError(f"Gemini: ошибка запроса {code}")
    if isinstance(exc, TimeoutError) or "Timeout" in type(exc).__name__:
        return AITimeoutError("Gemini: тайм-аут")
    if isinstance(exc, (ConnectionError, OSError, *_NETWORK)):
        return AITransientError("Gemini: сетевая ошибка")
    return AIError(f"Gemini: {type(exc).__name__}")


class GeminiProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float,
        max_output_tokens: int,
        *,
        fallback_model: str = "",
    ):
        if not api_key:
            raise AIConfigurationError("GEMINI_API_KEY не задан")
        self.model = model
        self._retry_at = 0.0
        self._first_timeout = min(12.0, timeout / 3)
        self._fallback = None
        self.max_output_tokens = max_output_tokens
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=int(timeout * 1000),
                retry_options=types.HttpRetryOptions(attempts=1),  # повторы — в AIService
            ),
        )

        if fallback_model and fallback_model != model:
            alternate = copy(self)
            alternate.model = fallback_model
            self._fallback = alternate

    def _defer_primary(self):
        self._retry_at = time.monotonic() + 300
        logging.getLogger(__name__).warning(
            "Gemini failover: %s -> %s", self.model, self._fallback.model
        )

    @staticmethod
    def _contents(turns: list[ChatTurn]) -> list[types.Content]:
        return [
            types.Content(
                role="model" if t.role == "assistant" else "user",
                parts=[types.Part(text=t.content)]
                + (
                    [types.Part.from_bytes(mime_type=t.attachment[0], data=t.attachment[1])]
                    if t.attachment
                    else []
                ),
            )
            for t in turns
        ]

    def _config(self, system: str, json_schema: dict | None = None):
        # temperature/top_p не задаются: для Gemini 3.x они не рекомендуются.
        extra = {}
        if json_schema is not None:
            extra = {"response_mime_type": "application/json", "response_json_schema": json_schema}
        if self.model.removeprefix("models/").startswith(("gemini-2.0-", "gemini-2.5-")):
            from app.core.config import settings

            extra.update(
                temperature=settings.ai_temperature,
                top_p=settings.ai_top_p,
                top_k=settings.ai_top_k,
            )
        return types.GenerateContentConfig(
            system_instruction=system, max_output_tokens=self.max_output_tokens, **extra
        )

    @staticmethod
    def _check_blocked(response) -> None:
        feedback = getattr(response, "prompt_feedback", None)
        if feedback is not None and feedback.block_reason:
            raise AIBlockedError("Запрос отклонён фильтрами безопасности")
        for candidate in response.candidates or []:
            reason = getattr(candidate.finish_reason, "name", "")
            if reason in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION"):
                raise AIBlockedError("Ответ отклонён фильтрами безопасности")

    async def generate(self, system, turns, *, json_schema=None) -> str:
        if not self._fallback:
            return await self._generate(system, turns, json_schema=json_schema)
        if time.monotonic() >= self._retry_at:
            try:
                async with asyncio.timeout(self._first_timeout):
                    return await self._generate(system, turns, json_schema=json_schema)
            except AIRateLimitError:
                raise
            except (AITransientError, TimeoutError):
                self._defer_primary()
        return await self._fallback._generate(system, turns, json_schema=json_schema)

    async def _generate(self, system, turns, *, json_schema=None) -> str:
        try:
            config = self._config(system, json_schema)
            if turns[-1].research:
                config.tools = [types.Tool(google_search=types.GoogleSearch())]
            response = await self._client.aio.models.generate_content(
                model=self.model, contents=self._contents(turns), config=config
            )
            self._check_blocked(response)
            text = (response.text or "").strip()
            if not any(c.isalnum() for c in text):
                raise AIResponseError("Invalid response")
            if turns[-1].research:
                import re
                from urllib.parse import urlsplit

                meta = response.candidates[0].grounding_metadata if response.candidates else None
                urls = []
                if meta and meta.web_search_queries:
                    for chunk in meta.grounding_chunks or []:
                        url = chunk.web.uri if chunk.web else None
                        if (
                            url
                            and url.startswith("https://")
                            and urlsplit(url).hostname
                            and url not in urls
                        ):
                            urls.append(url)
                if not urls or not meta.grounding_supports:
                    raise SearchError("No verified search results")
                text = re.sub(r"https?://\S+", "", text).strip() + "\n\n" + "\n".join(urls[:6])
        except Exception as exc:
            raise map_error(exc) from exc
        if not text:
            raise AIResponseError("Gemini вернул пустой ответ")
        return text

    async def stream(self, system, turns) -> AsyncIterator[str]:
        if not self._fallback:
            async for chunk in self._stream(system, turns):
                yield chunk
            return
        if time.monotonic() >= self._retry_at:
            source = self._stream(system, turns)
            try:
                async with asyncio.timeout(self._first_timeout):
                    first = await anext(source)
            except AIRateLimitError:
                raise
            except (AITransientError, TimeoutError, StopAsyncIteration):
                self._defer_primary()
            else:
                yield first
                async for chunk in source:
                    yield chunk
                return
        async for chunk in self._fallback._stream(system, turns):
            yield chunk

    async def _stream(self, system, turns) -> AsyncIterator[str]:
        try:
            chunks = await self._client.aio.models.generate_content_stream(
                model=self.model, contents=self._contents(turns), config=self._config(system)
            )
            async for chunk in chunks:
                self._check_blocked(chunk)
                if chunk.text:
                    yield chunk.text
        except Exception as exc:
            raise map_error(exc) from exc

    async def close(self) -> None:
        await self._client.aio.aclose()
