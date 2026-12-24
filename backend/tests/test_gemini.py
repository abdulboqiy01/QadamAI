"""Настоящий SDK google-genai против локального поддельного сервера (без ключа и интернета)."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from google import genai
from google.genai import types

from app.integrations.ai.base import (
    AIBlockedError,
    AIConfigurationError,
    AIRateLimitError,
    AITransientError,
    ChatTurn,
)
from app.integrations.ai.gemini import GeminiProvider


def answer(text, finish="STOP"):
    return {
        "candidates": [
            {"content": {"role": "model", "parts": [{"text": text}]}, "finishReason": finish}
        ]
    }


class Fake(BaseHTTPRequestHandler):
    status = 200
    body: dict = {}
    requests: list = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["content-length"])))
        Fake.requests.append((self.path, payload))
        stream = "streamGenerateContent" in self.path
        self.send_response(Fake.status)
        self.send_header(
            "Content-Type",
            "text/event-stream" if stream and Fake.status == 200 else "application/json",
        )
        self.end_headers()
        if Fake.status != 200:
            self.wfile.write(json.dumps({"error": {"code": Fake.status, "message": "x"}}).encode())
        elif stream:
            for part in ("Sa", "lom"):
                self.wfile.write(f"data: {json.dumps(answer(part))}\r\n\r\n".encode())
        else:
            self.wfile.write(json.dumps(Fake.body).encode())


@pytest.fixture
async def provider():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    p = GeminiProvider("fake-key", "gemini-test", 10, 100)
    p._client = genai.Client(
        api_key="fake-key",
        http_options=types.HttpOptions(
            base_url=f"http://127.0.0.1:{server.server_port}",
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    Fake.status, Fake.body, Fake.requests = 200, answer("Привет"), []
    yield p
    await p.close()
    server.shutdown()


TURNS = [ChatTurn("user", "a"), ChatTurn("assistant", "b"), ChatTurn("user", "c")]


async def test_request_shape(provider):
    assert await provider.generate("SYSTEM", TURNS, json_schema={"type": "object"}) == "Привет"
    path, payload = Fake.requests[0]
    assert "gemini-test:generateContent" in path
    assert [c["role"] for c in payload["contents"]] == ["user", "model", "user"]
    assert "SYSTEM" in json.dumps(payload["systemInstruction"])
    config = payload["generationConfig"]
    assert config["responseMimeType"] == "application/json" and "temperature" not in config


async def test_streaming(provider):
    assert [c async for c in provider.stream("s", TURNS)] == ["Sa", "lom"]


@pytest.mark.parametrize(
    "status,error", [(429, AIRateLimitError), (503, AITransientError), (403, AIConfigurationError)]
)
async def test_error_mapping(provider, status, error):
    Fake.status = status
    with pytest.raises(error):
        await provider.generate("s", TURNS)
    with pytest.raises(error):
        async for _ in provider.stream("s", TURNS):
            pass


async def test_safety_block(provider):
    Fake.body = answer("", finish="SAFETY")
    with pytest.raises(AIBlockedError):
        await provider.generate("s", TURNS)


def test_missing_key():
    with pytest.raises(AIConfigurationError):
        GeminiProvider("", "m", 1, 1)


async def test_grounding_and_upload(provider):
    from app.integrations.ai.base import AIError, AIResponseError

    Fake.body = answer("???")
    with pytest.raises(AIResponseError):
        await provider.generate("s", TURNS)
    Fake.body = answer("ok")
    await provider.generate("s", [ChatTurn("user", "file", ("audio/ogg", b"abc"))])
    assert Fake.requests[-1][1]["contents"][0]["parts"][1]["inlineData"]["mime_type"] == "audio/ogg"
    turn = ChatTurn("user", "today", research=True)
    with pytest.raises(AIError):
        await provider.generate("s", [turn])
    Fake.body["candidates"][0]["groundingMetadata"] = {
        "webSearchQueries": ["today"],
        "groundingChunks": [{"web": {"uri": "https://example.org"}}],
        "groundingSupports": [{"groundingChunkIndices": [0]}],
    }
    assert "https://example.org" in await provider.generate("s", [turn])


async def test_transient_fallback(monkeypatch):
    from unittest.mock import AsyncMock

    p = GeminiProvider("fake", "primary", 20, 100, fallback_model="backup")
    try:
        original = AsyncMock(side_effect=AITransientError("503"))
        backup = AsyncMock(return_value="43")
        monkeypatch.setattr(p, "_generate", original)
        monkeypatch.setattr(p._fallback, "_generate", backup)
        assert await p.generate("s", TURNS) == "43"
        assert await p.generate("s", TURNS) == "43"
        original.assert_awaited_once()
        p._retry_at = 0
        original.side_effect = AIRateLimitError("429")
        with pytest.raises(AIRateLimitError):
            await p.generate("s", TURNS)
        assert backup.await_count == 2
    finally:
        await p.close()


async def test_stream_never_replays_partial_answer(monkeypatch):
    p = GeminiProvider("fake", "primary", 20, 100, fallback_model="backup")

    async def broken(system, turns):
        yield "start"
        raise AITransientError("503")

    try:
        monkeypatch.setattr(p, "_stream", broken)
        it = p.stream("s", TURNS)
        assert await anext(it) == "start"
        with pytest.raises(AITransientError):
            await anext(it)
        assert p._retry_at == 0
    finally:
        await p.close()
