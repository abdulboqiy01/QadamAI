"""Независимый от провайдера интерфейс AI."""
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol


class AIError(RuntimeError):
    code = "ai_unavailable"
    retryable = False


class SearchError(AIError):
    code = "search_failed"


class AIConfigurationError(AIError):
    code = "ai_not_configured"


class AITransientError(AIError):
    retryable = True


class AIRateLimitError(AITransientError):
    code = "ai_rate_limited"


class AITimeoutError(AITransientError):
    code = "ai_timeout"


class AIBlockedError(AIError):
    code = "ai_blocked"


class AIResponseError(AIError):
    code = "ai_bad_response"


@dataclass(frozen=True)
class ChatTurn:
    role: str  # "user" | "assistant"
    content: str
    attachment: tuple[str, bytes] | None = None
    research: bool = False


class AIProvider(Protocol):
    async def generate(self, system: str, turns: list[ChatTurn], *,
                       json_schema: dict | None = None) -> str: ...

    def stream(self, system: str, turns: list[ChatTurn]) -> AsyncIterator[str]: ...

    async def close(self) -> None: ...
