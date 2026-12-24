from uuid import UUID

from aiogram import F, Router
from aiogram.filters import Command, CommandObject

from app.services import memory
from app.services.errors import ServiceError
from bot.keyboards import button, markup
from bot.services.texts import t


async def view(db, user):
    lang = user.language
    rows = [[button(f"✖️ {m.memory_value}", f"md:{m.id}"),button("✏️",f"editmem:{m.id}")]
            for m in (await memory.list_memories(db, user))[:30]]
    if rows:
        rows.append([button(t("delete_all", lang), "mem:clear")])
    rows.append([button(t("disable" if user.memory_consent else "enable", lang),
                        "mem:off" if user.memory_consent else "mem:on")])
    return t("memory_on" if user.memory_consent else "memory_off", lang), markup(*rows)


async def show(message, db, user):
    text, keyboard = await view(db, user)
    await message.answer(text, reply_markup=keyboard)


async def remember(message, command: CommandObject, db, user):
    value = (command.args or "").strip()[:500]
    if not value:
        await message.answer(t("remember_usage", user.language))
        return
    await memory.save_memory(db, user, value[:100], value, "fact")
    await message.answer(t("saved", user.language))


async def change(callback, db, user):
    action = callback.data.split(":", 1)[1]
    if action in ("on", "off"):
        user.memory_consent = action == "on"
        await db.commit()
    elif action == "clear":
        await memory.delete_all_memories(db, user)
    text, keyboard = await view(db, user)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


async def delete(callback, db, user):
    try:
        memory_id = UUID(callback.data.split(":", 1)[1])
    except ValueError as exc:
        raise ServiceError("not_found", 404) from exc
    await memory.delete_memory(db, user, memory_id)
    text, keyboard = await view(db, user)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


def create_router() -> Router:
    router = Router()
    router.message.register(show, Command("memory"))
    router.message.register(remember, Command("remember"))
    router.callback_query.register(change, F.data.startswith("mem:"))
    router.callback_query.register(delete, F.data.startswith("md:"))
    return router
