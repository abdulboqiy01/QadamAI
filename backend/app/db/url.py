"""Преобразование строки подключения Neon/libpq в параметры asyncpg."""
import ssl
from uuid import uuid4

from sqlalchemy.engine import URL, make_url


NEON_SUFFIX = ".neon.tech"


def parse_database_url(raw: str, connect_timeout: int = 15) -> tuple[URL, dict]:
    if not raw:
        raise RuntimeError("DATABASE_URL не задан")
    url = make_url(raw.strip().strip('"').strip("'"))
    if url.get_backend_name() not in ("postgresql", "postgres"):
        raise RuntimeError("DATABASE_URL должен указывать на PostgreSQL")
    url = url.set(drivername="postgresql+asyncpg")
    query = dict(url.query)
    sslmode = query.pop("sslmode", query.pop("ssl", None))
    for unsupported in ("channel_binding", "options", "sslrootcert", "application_name"):
        query.pop(unsupported, None)
    url = url.set(query=query)

    host = url.host or ""
    is_neon = host.endswith(NEON_SUFFIX)
    args: dict = {"timeout": connect_timeout, "command_timeout": 60}
    if is_neon or sslmode in ("verify-ca", "verify-full"):
        args["ssl"] = ssl.create_default_context()  # проверка сертификата и имени хоста
    elif sslmode == "require":
        args["ssl"] = "require"  # как в libpq: шифрование без проверки сертификата
    elif sslmode == "disable":
        args["ssl"] = False
    if "-pooler" in host:  # PgBouncer в transaction mode
        args["statement_cache_size"] = 0
        args["prepared_statement_cache_size"] = 0
        args["prepared_statement_name_func"] = lambda: f"__asyncpg_{uuid4()}__"
    return url, args


def direct_url(raw: str) -> str:
    """Прямой (не pooled) адрес Neon для миграций."""
    url = make_url(raw.strip().strip('"').strip("'"))
    if url.host and url.host.endswith(NEON_SUFFIX):
        url = url.set(host=url.host.replace("-pooler.", ".", 1))
    return url.render_as_string(hide_password=False)
