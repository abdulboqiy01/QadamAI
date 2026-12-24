from sqlalchemy import inspect, text

from app.db import session
from app.db.base import Base


async def test_connection_and_migrated_schema(database):
    await session.wait_for_db()
    async with session.get_engine().connect() as conn:
        assert await conn.scalar(text("SELECT 1")) == 1
        tables = await conn.run_sync(lambda c: set(inspect(c).get_table_names()))
    assert set(Base.metadata.tables) <= tables and "alembic_version" in tables


async def test_recovers_after_server_drops_connections(database):
    """Имитация засыпания Neon: сервер закрывает соединения пула."""
    engine = session.get_engine()
    async with engine.connect() as first:
        pid = await first.scalar(text("SELECT pg_backend_pid()"))
    other = session.make_engine(__import__("os").environ["DATABASE_URL"])
    async with other.connect() as killer:
        await killer.execute(text("SELECT pg_terminate_backend(:p)"), {"p": pid})
    await other.dispose()
    await session.ping()
