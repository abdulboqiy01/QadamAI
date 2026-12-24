import asyncio
import logging
from collections import defaultdict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, ErrorEvent

from app.core.rate_limit import RateLimited, limiter
from app.db import session
from app.integrations.ai.base import AIError
from app.services.errors import ServiceError
from app.services.sensitive import credential
from app.services.users import get_or_create_user
from bot.services.texts import error_text, t

log = logging.getLogger("bot")


class UserMiddleware(BaseMiddleware):
    """Сессия БД и пользователь для каждого апдейта; сообщения одного человека — по очереди."""

    def __init__(self):
        self.locks: defaultdict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def __call__(self, handler, event, data):
        sender = event.from_user
        if sender is None or sender.is_bot:
            return None
        async with self.locks[sender.id], session.SessionLocal() as db:
            user = await get_or_create_user(
                db,
                {
                    "id": sender.id,
                    "first_name": sender.first_name,
                    "last_name": sender.last_name,
                    "language_code": sender.language_code,
                },
            )
            data["db"], data["user"] = db, user
            language = user.language  # после rollback атрибуты user недоступны
            try:
                await limiter.hit(f"bot:{sender.id}", 40, 60)
                if not isinstance(event, CallbackQuery) and credential(
                    event.text or event.caption or ""
                ):
                    raise ServiceError("memory_sensitive", 422)
                return await handler(event, data)
            except (ServiceError, AIError, RateLimited) as exc:
                language = user.__dict__.get("language", language)
                await db.rollback()
                if isinstance(exc, AIError):
                    log.warning("AI error: %s", exc.code)
                code = getattr(exc, "code", "rate_limited")
                text = error_text(code, language)
                if isinstance(event, CallbackQuery):
                    await event.answer(text[:200], show_alert=True)
                else:
                    await event.answer(text)
                return None


async def on_error(event: ErrorEvent) -> None:
    log.error("Необработанная ошибка: %s", type(event.exception).__name__)
    update = event.update
    message = update.message or (update.callback_query and update.callback_query.message)
    if message:
        code = update.message.from_user.language_code if update.message else None
        await message.answer(t("internal_error", (code or "ru")[:2]))
