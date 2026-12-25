from contextlib import suppress

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart

from app.assistants.languages import LANGUAGES
from app.assistants.registry import ASSISTANTS, DISCLAIMERS
from app.core.time import is_valid_timezone
from app.services.assistants import enabled_assistants
from app.services.errors import ServiceError
from bot.keyboards import app_button, assistants_menu, language_menu, main_menu, markup
from bot.services.dialog import set_assistant
from bot.services.texts import t


async def start(message, db, user):
    if not user.onboarded and user.language_mode not in LANGUAGES:
        return await message.answer(
            t("first_language", user.language), reply_markup=language_menu()
        )
    await message.answer(t("welcome", user.language), reply_markup=main_menu(user.language))


async def help_command(message, user):
    await message.answer(
        t("help", user.language)
        + "\n/history\n"
        + t("search", user.language)
        + "\n"
        + t("extra", user.language)
    )


async def assistants(message, db, user):
    keys = await enabled_assistants(db)
    await message.answer(
        t("choose_assistant", user.language), reply_markup=assistants_menu(user.language, keys)
    )


async def choose_assistant(callback, db, user):
    key = callback.data.split(":", 1)[1]
    if key not in ASSISTANTS:
        raise ServiceError("not_found", 404)
    await set_assistant(db, user, key)
    text = t("selected", user.language, name=ASSISTANTS[key]["title"][user.language])
    if ASSISTANTS[key]["high_risk"]:
        text += "\n\n⚠️ " + DISCLAIMERS[user.language]
    await callback.message.answer(text)
    await callback.answer()


async def new_chat(message, db, user):
    await set_assistant(db, user, "general")
    await message.answer(t("new_chat", user.language))


async def language(message, user):
    await message.answer(
        t("choose_language", user.language), reply_markup=language_menu(change=user.onboarded)
    )


async def set_language(callback, db, user):
    action, _, mode = callback.data.partition(":")
    if action not in ("lang", "change_lang") or mode not in LANGUAGES:
        raise ServiceError("invalid_input", 422)
    # Re-read under a row lock: another worker or Settings may have saved a choice.
    await db.refresh(user, with_for_update=True)
    saved = user.onboarded or user.language_mode in LANGUAGES
    apply = not saved if action == "lang" else saved and user.language_mode != mode
    if apply:
        user.onboarded = True
        user.language_mode = user.language = mode
    await db.commit()
    with suppress(TelegramBadRequest):
        await callback.answer()
    if apply:
        await start(callback.message, db, user)
    with suppress(TelegramBadRequest):
        await callback.message.edit_reply_markup(reply_markup=None)


async def timezone(message, command: CommandObject, db, user):
    name = (command.args or "").strip()
    if not name or len(name) > 64 or not is_valid_timezone(name):
        await message.answer(t("tz_usage", user.language, tz=user.timezone))
        return
    user.timezone = name
    await db.commit()
    await message.answer(t("saved", user.language))


async def open_app(message, user):
    if button_row := app_button(user.language):
        await message.answer("QadamAI", reply_markup=markup(button_row))
    else:
        await message.answer(t("no_app", user.language))


def create_router() -> Router:
    router = Router()
    router.message.register(start, CommandStart())
    router.message.register(help_command, Command("help"))
    router.message.register(assistants, Command("assistants"))
    router.message.register(new_chat, Command("new"))
    router.message.register(language, Command("language"))
    router.message.register(timezone, Command("timezone"))
    router.message.register(open_app, Command("app"))
    router.callback_query.register(choose_assistant, F.data.startswith("as:"))
    router.callback_query.register(set_language, F.data.startswith(("lang:", "change_lang:")))
    return router
