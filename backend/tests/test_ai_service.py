import asyncio

import pytest

from app.integrations.ai.base import (
    AIError,
    AIRateLimitError,
    AIResponseError,
    AITimeoutError,
    AITransientError,
    ChatTurn,
)
from app.schemas.planner import PlannerResult
from app.services.ai_service import AIService, trim_context
from tests.conftest import FakeProvider

TURNS = [ChatTurn("user", "hi")]


def service(provider, **kw):
    return AIService(provider, base_delay=0, **kw)


async def test_retries_transient_then_succeeds():
    p = FakeProvider()
    p.replies = [AIRateLimitError("429"), AITransientError("503"), "ok"]
    assert await service(p).generate("s", TURNS) == "ok"
    assert len(p.calls) == 3


async def test_no_retry_for_permanent_error():
    p = FakeProvider()
    p.replies = [AIError("bad"), "unused"]
    with pytest.raises(AIError):
        await service(p).generate("s", TURNS)
    assert len(p.calls) == 1


async def test_gives_up_after_max_retries():
    p = FakeProvider()
    p.replies = [AIRateLimitError("429")] * 5
    with pytest.raises(AIRateLimitError):
        await service(p, max_retries=2).generate("s", TURNS)
    assert len(p.calls) == 3


async def test_timeout():
    class Slow(FakeProvider):
        async def generate(self, *a, **k):
            await asyncio.sleep(5)

    with pytest.raises(AITimeoutError):
        await service(Slow(), timeout=0.01, max_retries=1).generate("s", TURNS)


async def test_stream_retries_only_before_first_chunk():
    class Flaky(FakeProvider):
        attempts = 0

        async def stream(self, system, turns):
            self.attempts += 1
            if self.attempts == 1:
                raise AITransientError("503")
            yield "a"
            raise AITransientError("broken mid-stream")

    provider, got = Flaky(), []
    with pytest.raises(AITransientError):
        async for chunk in service(provider).stream("s", TURNS):
            got.append(chunk)
    assert got == ["a"] and provider.attempts == 2


async def test_structured_validation():
    p = FakeProvider()
    p.replies = ["not json", '{"status":"need_info","questions":["Where?"]}']
    result = await service(p).generate_structured("s", TURNS, PlannerResult)
    assert result.questions == ["Where?"]
    p.replies = ['{"status":"plan"}', '{"status":"plan"}']
    with pytest.raises(AIResponseError):
        await service(p).generate_structured("s", TURNS, PlannerResult)


def test_context_budget():
    turns = [ChatTurn("user" if i % 2 == 0 else "assistant", "x" * 100) for i in range(11)]
    kept = trim_context(turns, 350, 20)
    assert sum(len(t.content) for t in kept) <= 350
    assert kept[0].role == "user" and kept[-1] is turns[-1]
    assert len(trim_context([ChatTurn("user", "y" * 999)], 100, 5)[0].content) == 100
