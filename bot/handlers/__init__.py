from aiogram import Router

from bot.handlers import chat, library, memory, planning, start


def build_router() -> Router:
    router = Router()
    # chat последним: он принимает любой текст
    for module in (start, planning, memory, library, chat):
        router.include_router(module.create_router())
    return router
