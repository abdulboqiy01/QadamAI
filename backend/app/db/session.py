import asyncio
import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.db.url import parse_database_url

log = logging.getLogger(__name__)

_engine: AsyncEngine | None = None
_factory: async_sessionmaker[AsyncSession] | None = None


def make_engine(raw_url: str) -> AsyncEngine:
    url, connect_args = parse_database_url(raw_url, settings.db_connect_timeout)
    return create_async_engine(
        url,
        connect_args=connect_args,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_recycle=settings.db_pool_recycle,
        pool_pre_ping=True,  # Neon закрывает соединения при засыпании compute
        pool_timeout=30,
        hide_parameters=True,  # тексты пользователей не попадают в логи
    )


def configure(engine: AsyncEngine) -> None:
    global _engine, _factory
    _engine = engine
    _factory = async_sessionmaker(engine, expire_on_commit=False)


def get_engine() -> AsyncEngine:
    if _engine is None:
        configure(make_engine(settings.database_url))
    return _engine


def SessionLocal() -> AsyncSession:
    get_engine()
    return _factory()


async def get_db():
    async with SessionLocal() as session:
        yield session


async def ping() -> None:
    async with get_engine().connect() as conn:
        await conn.execute(text("SELECT 1"))


async def wait_for_db(attempts: int = 6) -> None:
    """Первое подключение: compute Neon может просыпаться."""
    delay = 1.0
    for attempt in range(1, attempts + 1):
        try:
            await ping()
            return
        except Exception as exc:
            if attempt == attempts:
                raise
            log.warning("БД недоступна (%s), повтор через %.0f c", type(exc).__name__, delay)
            await asyncio.sleep(delay)
            delay = min(delay * 2, 15)


async def dispose() -> None:
    global _engine, _factory
    if _engine is not None:
        await _engine.dispose()
    _engine = _factory = None
