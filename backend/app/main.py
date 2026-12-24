import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import DBAPIError
from sqlalchemy.exc import TimeoutError as PoolTimeout

from app.api.routes import router
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.rate_limit import RateLimited, limiter
from app.db import session
from app.integrations.ai.base import AIError
from app.services.ai_service import close_ai_service
from app.services.errors import ServiceError

log = logging.getLogger(__name__)
MAX_BODY = 64 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.log_level)
    await session.wait_for_db()  # схему создаёт только Alembic
    yield
    await close_ai_service()
    await limiter.close()
    await session.dispose()


def error(status: int, code: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse({"detail": code}, status_code=status, headers=headers)


app = FastAPI(
    title=settings.app_name, version="1.0.0", lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None,
    openapi_url=None if settings.is_production else "/openapi.json",
)


@app.middleware("http")
async def guard(request: Request, call_next):
    length = request.headers.get("content-length", "0")
    if not length.isdigit() or int(length) > MAX_BODY:
        return error(413, "payload_too_large")
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/v1"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Telegram-Init-Data"],
)


@app.exception_handler(ServiceError)
async def on_service(_, exc: ServiceError):
    return error(exc.status, exc.code)


@app.exception_handler(RateLimited)
async def on_limit(_, exc: RateLimited):
    return error(429, "rate_limited", {"Retry-After": str(exc.retry_after)})


@app.exception_handler(AIError)
async def on_ai(_, exc: AIError):
    log.warning("AI error: %s: %s", exc.code, exc)
    status = {"ai_rate_limited": 429, "ai_timeout": 504, "ai_blocked": 422}.get(exc.code, 502)
    return error(status, exc.code)


@app.exception_handler(RequestValidationError)
async def on_validation(_, exc: RequestValidationError):
    # без эха введённых данных
    fields = [".".join(map(str, e["loc"][1:])) for e in exc.errors()]
    return JSONResponse({"detail": "invalid_input", "fields": fields}, status_code=422)


async def on_db(_, exc: Exception):
    log.error("Ошибка БД: %s", type(getattr(exc, "orig", exc)).__name__)
    return error(503, "database_unavailable", {"Retry-After": "3"})


for db_error in (DBAPIError, PoolTimeout, ConnectionError, TimeoutError):
    app.add_exception_handler(db_error, on_db)

app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "qadamai"}


@app.get("/health/ready")
async def ready():
    try:
        await session.ping()
    except Exception as exc:
        log.error("readiness: %s", type(exc).__name__)
        return error(503, "database_unavailable")
    return {"status": "ready"}


@app.get("/")
async def root(request: Request):
    # Older Telegram launch links target /. Keep launch parameters on the original URL.
    index = getattr(request.app.state, "miniapp_index", None)
    if index is not None:
        return FileResponse(index, media_type="text/html", headers={"Cache-Control": "no-store"})
    return {"name": "QadamAI"}
