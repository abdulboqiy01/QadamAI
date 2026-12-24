import asyncio

from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from app import models  # noqa: F401
from app.core.config import settings
from app.db.base import Base
from app.db.url import direct_url, parse_database_url

raw = settings.database_url_direct or (
    direct_url(settings.database_url) if settings.database_url else "")


def run_migrations_offline() -> None:
    url = parse_database_url(raw or "postgresql://u:p@localhost/db")[0]
    context.configure(url=url.render_as_string(hide_password=False),
                      target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def _run(connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    url, args = parse_database_url(raw, settings.db_connect_timeout)
    engine = create_async_engine(url, connect_args=args, pool_pre_ping=True)
    try:
        for attempt in range(5):  # пробуждение Neon
            try:
                connection = await engine.connect()
                break
            except Exception:
                if attempt == 4:
                    raise
                await asyncio.sleep(2**attempt)
        try:
            await connection.run_sync(_run)
            await connection.commit()
        finally:
            await connection.close()
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
