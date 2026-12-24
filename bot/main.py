import asyncio

from aiogram import Bot, Dispatcher, F
from aiogram.types import BotCommand, MenuButtonCommands, MenuButtonWebApp, WebAppInfo

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.rate_limit import limiter
from app.db import session
from app.services.ai_service import close_ai_service
from bot.handlers import build_router
from bot.services.middleware import UserMiddleware, on_error

COMMANDS = {
    "start": ("Boshlash", "Начать", "Start"),
    "new": ("Yangi suhbat", "Новый чат", "New chat"),
    "history": ("Tarix", "История", "History"),
    "favorites": ("Tanlanganlar", "Избранное", "Favorites"),
    "plan": ("Reja tuzish", "Составить план", "Create a plan"),
    "plans": ("Maqsadlar", "Цели", "Goals"),
    "tasks": ("Vazifalar", "Задачи", "Tasks"),
    "remind": ("Eslatma yaratish", "Напомнить", "Set a reminder"),
    "reminders": ("Eslatmalar", "Напоминания", "Reminders"),
    "memory": ("Xotira", "Память", "Memory"),
    "language": ("Til", "Язык", "Language"),
    "timezone": ("Vaqt mintaqasi", "Часовой пояс", "Time zone"),
    "settings": ("Sozlamalar", "Настройки", "Settings"),
    "help": ("Yordam", "Помощь", "Help"),
}


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.message.filter(F.chat.type == "private")  # личные данные не показываются в группах
    dp.callback_query.filter(F.message.chat.type == "private")
    middleware = UserMiddleware()
    dp.message.middleware(middleware)
    dp.callback_query.middleware(middleware)
    dp.errors.register(on_error)
    dp.include_router(build_router())
    return dp


async def configure_bot(bot: Bot) -> None:
    for language, index in ((None, 2), ("uz", 0), ("ru", 1), ("en", 2)):
        await bot.set_my_commands(
            [BotCommand(command=c, description=d[index]) for c, d in COMMANDS.items()],
            language_code=language,
        )

    if settings.webapp_ready:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="QadamAI", web_app=WebAppInfo(url=settings.webapp_url)
            )
        )
    else:
        await bot.set_chat_menu_button(menu_button=MenuButtonCommands())


async def main() -> None:
    setup_logging(settings.log_level)
    if not settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN не задан")
    await session.wait_for_db()
    bot = Bot(settings.telegram_bot_token)
    try:
        await configure_bot(bot)
        await build_dispatcher().start_polling(bot)
    finally:
        await bot.session.close()
        await close_ai_service()
        await limiter.close()
        await session.dispose()


if __name__ == "__main__":
    asyncio.run(main())
