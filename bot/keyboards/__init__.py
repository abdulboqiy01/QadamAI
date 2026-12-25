from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from app.assistants.registry import ASSISTANTS
from app.core.config import settings
from bot.services.texts import t


def button(text: str, data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text[:60], callback_data=data)


def markup(*rows) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[list(r) for r in rows])


def app_button(lang: str) -> list[InlineKeyboardButton]:
    if not settings.webapp_ready:
        return []
    return [
        InlineKeyboardButton(text=t("open_app", lang), web_app=WebAppInfo(url=settings.webapp_url))
    ]


def assistants_menu(lang: str, keys) -> InlineKeyboardMarkup:
    rows = [
        [button(f"{v['icon']} {v['title'][lang]}", f"as:{k}")]
        for k, v in ASSISTANTS.items()
        if k in keys
    ]
    if app := app_button(lang):
        rows.append(app)
    return markup(*rows)


def language_menu(lang: str) -> InlineKeyboardMarkup:
    return markup(
        [button("🇺🇿 O‘zbekcha", "lang:uz"), button("🇷🇺 Русский", "lang:ru")],
        [button("🇬🇧 English", "lang:en")],
    )


MENU = ("new", "history", "goals", "reminders", "favorites", "settings", "help_label")


def main_menu(lang):
    from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

    keys = [KeyboardButton(text=t(k, lang)) for k in MENU]
    rows = [keys[:2], keys[2:4], keys[4:6], keys[6:]]
    if settings.webapp_ready:
        rows.insert(0,[KeyboardButton(text=t("open_app",lang), web_app=WebAppInfo(url=settings.webapp_url))])
    return ReplyKeyboardMarkup(keyboard=rows,resize_keyboard=True)
