from urllib.parse import parse_qsl, urlencode, urlsplit

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from app.assistants.registry import ASSISTANTS
from app.core.config import settings
from bot.services.texts import t


def button(text: str, data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text[:60], callback_data=data)


def markup(*rows) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[list(r) for r in rows])


def launch(section=""):
    if not settings.webapp_ready:
        return None
    url = settings.webapp_url
    if section:
        parts = urlsplit(url)
        params = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "qadam"]
        url = parts._replace(query=urlencode([*params, ("qadam", section)])).geturl()
    return WebAppInfo(url=url)


def app_button(lang: str, section="", label="learn") -> list[InlineKeyboardButton]:
    app = launch(section)
    return [InlineKeyboardButton(text=t(label, lang), web_app=app)] if app else []


def assistants_menu(lang: str, keys) -> InlineKeyboardMarkup:
    rows = [
        [button(f"{v['icon']} {v['title'][lang]}", f"as:{k}")]
        for k, v in ASSISTANTS.items()
        if k in keys
    ]
    if app := app_button(lang):
        rows.append(app)
    return markup(*rows)


def language_menu(*, change=False) -> InlineKeyboardMarkup:
    prefix = "change_lang" if change else "lang"
    return markup(
        [button("🇬🇧 English", f"{prefix}:en")],
        [button("🇷🇺 Русский", f"{prefix}:ru")],
        [button("🇺🇿 O‘zbekcha", f"{prefix}:uz")],
    )


LEGACY = ("new", "history", "goals", "reminders", "favorites", "settings", "help_label")
MENU = ("courses", "progress", "my_profile", "goal", "badges", "mentor", "streak", "settings")
ACTIONS = {t(key, lang): key for key in (*LEGACY, *MENU, "learn") for lang in ("ru", "en", "uz")}


def main_menu(lang):
    from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

    buttons = [
        KeyboardButton(text=t(k, lang), web_app=launch(k) if k in ("courses", "mentor") else None)
        for k in MENU
    ]
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    if app := launch():
        rows.insert(0, [KeyboardButton(text=t("learn", lang), web_app=app)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, is_persistent=True)
