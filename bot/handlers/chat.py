import asyncio
import logging
from dataclasses import replace

from aiogram import F, Router
from aiogram.filters import CommandObject

from app.core.rate_limit import limiter
from app.services import chat, planner
from app.services.ai_service import get_ai_service
from app.services.errors import ServiceError
from app.services.routing import CURRENT, GOAL, JOBS
from app.services.sensitive import credential
from bot.handlers.planning import plan, remind, show_draft
from bot.keyboards import button, markup
from bot.services.dialog import active_conversation, processing, split_message
from bot.services.natural import REQUEST
from bot.services.texts import t
from bot.services.uploads import download

log = logging.getLogger("bot")

_background: set[asyncio.Task] = set()


async def _summarize(conversation_id) -> None:
    from app.db import session

    try:
        async with session.SessionLocal() as db:
            await chat.summarize_if_needed(db, get_ai_service(), conversation_id)
    except Exception as exc:
        log.warning("Сводка не обновлена: %s", type(exc).__name__)


async def text_message(message, db, user):
    if message.text and message.text.startswith("/"):
        await message.answer(t("unknown_command", user.language))
        return
    content = (message.text or message.caption or "").strip()
    source = None if message.text else message
    if message.text and getattr(message, "reply_to_message", None):
        original = message.reply_to_message
        if original.document or original.photo or original.voice:
            source = original
    if source is None and REQUEST.search(content):
        return await remind(message, CommandObject(command="remind", args=content), db, user)
    if source is None and not user.active_draft_id and (match := GOAL.match(content)):
        return await plan(message, CommandObject(command="plan", args=match[1]), db, user)
    if source is None and not user.active_draft_id and JOBS.search(content):
        return await message.answer(t("jobs", user.language))
    if not content and message.text:
        return
    await limiter.check_ai(user.id)
    ai = get_ai_service()

    if message.text and user.active_draft_id:  # пользователь отвечает на вопросы планировщика
        try:
            async with processing(message, user.language) as stage:
                await stage("thinking")
                draft = await planner.answer_draft(
                    db, ai, user, user.active_draft_id, content[:3000]
                )
                await stage("forming")
            await show_draft(message, db, user, draft)
            return
        except ServiceError as exc:
            if exc.code not in ("not_found", "draft_not_waiting"):
                raise
            user.active_draft_id = None
            await db.commit()

    lang = user.language
    async with processing(message, lang) as stage:
        attachment = None
        extracted = ""
        if source is not None:
            try:
                extracted, attachment = await download(source)
            except Exception:
                return await message.answer(t("file_error", lang) + "\n" + t("text_only", lang))
            content = content or ("🎙️" if message.voice else "📎")
        if credential(extracted):
            raise ServiceError("memory_sensitive", 422)
        conversation = await active_conversation(db, user)
        research = bool(source is None and CURRENT.search(content))
        prepared = await chat.prepare(
            db, user, conversation, content, ai.history_messages, research=research
        )
        if research:
            prepared.system += "\nUse Google Search. Prefer official sources."
            prepared.system += " Separate sourced facts from interpretation."
            prepared.system += " Omit URLs, they are appended automatically."
        if source is not None:
            prepared.system += "\nTranscribe voice and answer it, or explain the image/document"
            prepared.system += " and answer the caption. Without a question summarize key details."
            prepared.system += " Report illegible content."
        prompt = content + ("\nUploaded document:\n" + extracted if extracted else "")
        if len(prompt) > ai.max_context_chars:
            raise ServiceError("invalid_input", 422)
        prepared.turns[-1] = replace(
            prepared.turns[-1], content=prompt, attachment=attachment, research=research
        )
        await stage("thinking")
        reply = await ai.generate(prepared.system, prepared.turns)
        await stage("forming")
        _, answer = await chat.save_exchange(db, user, prepared, reply)
        parts = split_message(answer.content)
    keyboard = markup(
        [
            button(icon, f"{action}:{answer.id}")
            for icon, action in (("⭐", "save"), ("👍", "up"), ("👎", "down"))
        ]
    )
    for i, part in enumerate(parts):
        await message.answer(part, reply_markup=keyboard if i == len(parts) - 1 else None)
    log.info("Telegram accepted AI reply (%d parts)", len(parts))
    task = asyncio.create_task(_summarize(prepared.conversation_id))
    _background.add(task)
    task.add_done_callback(_background.discard)


async def other(message, user):
    await message.answer(t("text_only", user.language))


def create_router() -> Router:
    router = Router()
    router.message.register(text_message, F.text | F.document | F.voice | F.photo)
    router.message.register(other)
    return router
