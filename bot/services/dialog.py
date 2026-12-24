"""Активный диалог хранится в БД и восстанавливается после перезапуска."""

from contextlib import asynccontextmanager, suppress

from aiogram.exceptions import TelegramAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation, User
from app.services import chat
from app.services.errors import ServiceError
from bot.services.texts import t


async def set_assistant(db: AsyncSession, user: User, key: str) -> None:
    conv = await chat.create_conversation(db, user, key)
    user.active_assistant_key, user.active_conversation_id = key, conv.id
    user.active_draft_id = None
    await db.commit()


async def active_conversation(db: AsyncSession, user: User) -> Conversation:
    if user.active_conversation_id:
        try:
            return await chat.get_user_conversation(db, user.id, user.active_conversation_id)
        except ServiceError:
            pass
    try:
        await set_assistant(db, user, user.active_assistant_key)
    except ServiceError:  # помощник выключен
        await set_assistant(db, user, "general")
    return await chat.get_user_conversation(db, user.id, user.active_conversation_id)


def split_message(text: str, limit: int = 4000) -> list[str]:
    """Делит по переносам строк; limit с запасом к 4096 символам Telegram."""
    parts = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = text.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit
        parts.append(text[:cut])
        text = text[cut:].lstrip()
    parts.append(text)
    return [p for p in parts if p.strip()]


@asynccontextmanager
async def processing(message, lang):
    with suppress(TelegramAPIError):
        await message.bot.send_chat_action(message.chat.id, "typing")
    status = None
    with suppress(TelegramAPIError):
        status = await message.answer(t("typing", lang))

    async def stage(key):
        if status is not None:
            with suppress(TelegramAPIError):
                await status.edit_text(t(key, lang))

    try:
        yield stage
    finally:
        if status is not None:
            with suppress(TelegramAPIError):
                await status.delete()
