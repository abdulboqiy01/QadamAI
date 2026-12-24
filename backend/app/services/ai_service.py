"""Повторы, тайм-ауты, лимит контекста и проверка структурированных ответов."""
import asyncio
import logging
import random
from collections.abc import AsyncIterator
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.integrations.ai.base import (
    AIConfigurationError,
    AIError,
    AIProvider,
    AIResponseError,
    AITimeoutError,
    ChatTurn,
)

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


def trim_context(turns: list[ChatTurn], max_chars: int, max_messages: int) -> list[ChatTurn]:
    """Свежие сообщения в пределах бюджета. Последнее сохраняется всегда."""
    kept: list[ChatTurn] = []
    used = 0
    for turn in reversed(turns[-max_messages:]):
        if kept and used + len(turn.content) > max_chars:
            break
        kept.append(turn)
        used += len(turn.content)
    kept.reverse()
    while len(kept) > 1 and kept[0].role != "user":
        kept.pop(0)
    if kept and len(kept[-1].content) > max_chars:
        kept[-1] = ChatTurn(kept[-1].role, kept[-1].content[-max_chars:],
                            kept[-1].attachment, kept[-1].research)
    return kept


class AIService:
    def __init__(self, provider: AIProvider, *, max_retries: int = 3, timeout: float = 60,
                 max_context_chars: int = 24000, history_messages: int = 20,
                 base_delay: float = 1.0):
        self.provider = provider
        self.max_retries = max_retries
        self.timeout = timeout
        self.max_context_chars = max_context_chars
        self.history_messages = history_messages
        self.base_delay = base_delay

    def _trim(self, turns):
        return trim_context(turns, self.max_context_chars, self.history_messages)

    async def _backoff(self, attempt: int, exc: AIError) -> None:
        delay = min(self.base_delay * 2**attempt, 20) * (0.75 + random.random() / 2)
        log.warning("AI: %s, повтор %d через %.1f c", exc.code, attempt + 1, delay)
        await asyncio.sleep(delay)

    async def generate(self, system: str, turns: list[ChatTurn],
                       json_schema: dict | None = None, max_chars: int | None = None) -> str:
        turns = trim_context(turns, max_chars or self.max_context_chars, self.history_messages)
        for attempt in range(self.max_retries + 1):
            try:
                async with asyncio.timeout(self.timeout):
                    return await self.provider.generate(system, turns, json_schema=json_schema)
            except TimeoutError:
                error: AIError = AITimeoutError("Истекло время ожидания AI")
            except AIError as exc:
                error = exc
            if not error.retryable or attempt == self.max_retries:
                raise error
            await self._backoff(attempt, error)
        raise AIError("unreachable")  # pragma: no cover

    async def stream(self, system: str, turns: list[ChatTurn]) -> AsyncIterator[str]:
        """Повтор возможен только пока клиенту ничего не отправлено."""
        turns = self._trim(turns)
        for attempt in range(self.max_retries + 1):
            sent = False
            iterator = self.provider.stream(system, turns).__aiter__()
            try:
                while True:
                    try:
                        async with asyncio.timeout(self.timeout):  # тайм-аут между фрагментами
                            chunk = await anext(iterator)
                    except StopAsyncIteration:
                        break
                    sent = True
                    yield chunk
                if not sent:
                    raise AIResponseError("Пустой ответ AI")
                return
            except TimeoutError:
                error: AIError = AITimeoutError("Истекло время ожидания AI")
            except AIError as exc:
                error = exc
            if sent or not error.retryable or attempt == self.max_retries:
                raise error
            await self._backoff(attempt, error)

    async def generate_structured(self, system: str, turns: list[ChatTurn], schema: type[T]) -> T:
        """Ответ принимается только после проверки Pydantic (одна повторная попытка)."""
        for _ in range(2):
            raw = await self.generate(system, turns, json_schema=schema.model_json_schema())
            try:
                return schema.model_validate_json(raw)
            except ValidationError as exc:
                log.warning("AI вернул ответ не по схеме %s: %d ошибок",
                            schema.__name__, exc.error_count())
        raise AIResponseError("Ответ AI не прошёл проверку схемы")


def build_provider() -> AIProvider:
    """Точка подключения других провайдеров."""
    if settings.ai_provider == "gemini":
        from app.integrations.ai.gemini import GeminiProvider

        return GeminiProvider(settings.gemini_api_key, settings.gemini_model,
                              settings.ai_timeout_seconds, settings.ai_max_output_tokens,
                              fallback_model=settings.gemini_fallback_model)
    raise AIConfigurationError(f"Неизвестный AI_PROVIDER: {settings.ai_provider}")


_service: AIService | None = None


def get_ai_service() -> AIService:
    global _service
    if _service is None:
        _service = AIService(
            build_provider(), max_retries=settings.ai_max_retries,
            timeout=settings.ai_timeout_seconds, max_context_chars=settings.ai_max_context_chars,
            history_messages=settings.ai_history_messages)
    return _service


def set_ai_service(service: AIService | None) -> None:
    global _service
    _service = service


async def close_ai_service() -> None:
    global _service
    if _service is not None:
        await _service.provider.close()
        _service = None
