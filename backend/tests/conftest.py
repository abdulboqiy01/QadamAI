"""Тесты не читают .env и не используют реальные ключи.

Тесты с БД требуют TEST_DATABASE_URL (ОТДЕЛЬНАЯ пустая база или ветка Neon: таблицы очищаются).
"""
import hashlib
import hmac
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

TOKEN = "123456:TEST-token-not-real"
TEST_DB = os.environ.get("TEST_DATABASE_URL", "")
os.environ.update({
    "TELEGRAM_BOT_TOKEN": TOKEN, "GEMINI_API_KEY": "", "REDIS_URL": "", "APP_ENV": "test",
    "DATABASE_URL": TEST_DB or "postgresql://nobody@localhost:1/none", "DATABASE_URL_DIRECT": "",
    "WEBAPP_URL": "https://app.example.test", "AI_RATE_LIMIT_PER_MINUTE": "1000",
    "AI_RATE_LIMIT_PER_DAY": "10000", "RATE_LIMIT_PER_MINUTE": "10000",
    "DEFAULT_TIMEZONE": "Asia/Tashkent", "AI_PROVIDER": "gemini",
})

import httpx  # noqa: E402
import pytest  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.rate_limit import limiter  # noqa: E402
from app.db import session  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.main import app  # noqa: E402
from app.services import ai_service  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]


class FakeProvider:
    """Mock AI: отвечает из очереди replies (строка или исключение)."""

    def __init__(self):
        self.replies: list = []
        self.calls: list[dict] = []

    def _next(self):
        reply = self.replies.pop(0) if self.replies else "test reply"
        if isinstance(reply, Exception):
            raise reply
        return reply

    async def generate(self, system, turns, *, json_schema=None):
        self.calls.append({"system": system, "turns": turns, "schema": json_schema})
        return self._next()

    async def stream(self, system, turns):
        self.calls.append({"system": system, "turns": turns, "schema": None})
        reply = self._next()
        for i in range(0, len(reply), 5):
            yield reply[i:i + 5]

    async def close(self):
        pass


def make_init_data(user_id: int = 1001, *, token: str = TOKEN, auth_date: int | None = None,
                   language: str = "ru") -> str:
    fields = {
        "auth_date": str(auth_date or int(time.time())),
        "query_id": "AAA",
        "user": json.dumps({"id": user_id, "first_name": "Test", "language_code": language}),
    }
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


@pytest.fixture
def fake_ai():
    provider = FakeProvider()
    ai_service.set_ai_service(ai_service.AIService(provider, base_delay=0, max_retries=2))
    yield provider
    ai_service.set_ai_service(None)


@pytest.fixture(scope="session")
def migrated():
    if not TEST_DB:
        pytest.skip("TEST_DATABASE_URL не задан")
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, check=True,
                   env={**os.environ, "PYTHONPATH": str(BACKEND)})


@pytest.fixture
async def database(migrated):
    tables = ", ".join(t.name for t in Base.metadata.tables.values())
    async with session.get_engine().begin() as conn:
        await conn.execute(text(f"TRUNCATE {tables} CASCADE"))
    limiter._memory.clear()
    yield


@pytest.fixture
async def client(database, fake_ai):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def auth(user_id: int = 1001, **kwargs) -> dict:
    return {"X-Telegram-Init-Data": make_init_data(user_id, **kwargs)}
