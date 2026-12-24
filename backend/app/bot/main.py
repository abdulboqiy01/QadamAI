import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from sqlalchemy import select
from app.core.config import settings
from app.db.session import SessionLocal
from app.db.models import User, Conversation
from app.services.users import get_or_create_user
from app.services.chat import create_conversation, send_message
from app.assistants.registry import ASSISTANTS

def menu_keyboard():
    rows = []
    for key, spec in ASSISTANTS.items():
        rows.append([InlineKeyboardButton(text=spec["title"]["ru"], callback_data=f"assistant:{key}")])
    if settings.webapp_url.startswith("https://"):
        rows.append([InlineKeyboardButton(text="Открыть QadamAI Mini App",
                                           web_app=WebAppInfo(url=settings.webapp_url))])
    return InlineKeyboardMarkup(inline_keyboard=rows)

async def main():
    if not settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    bot = Bot(settings.telegram_bot_token)
    dp = Dispatcher()
    active_conversations: dict[int, str] = {}

    @dp.message(CommandStart())
    async def start(message: Message):
        async with SessionLocal() as db:
            user = await get_or_create_user(db, {
                "id": message.from_user.id,
                "first_name": message.from_user.first_name,
                "last_name": message.from_user.last_name,
                "language_code": message.from_user.language_code,
            })
            await db.commit()
        await message.answer(
            "Assalomu alaykum! / Здравствуйте! / Hello!\n"
            "Я QadamAI. Выбери AI-помощника или напиши вопрос.",
            reply_markup=menu_keyboard(),
        )

    @dp.message(Command("assistants"))
    async def assistants_command(message: Message):
        await message.answer("Выберите помощника:", reply_markup=menu_keyboard())

    @dp.callback_query(F.data.startswith("assistant:"))
    async def choose_assistant(callback: CallbackQuery):
        key = callback.data.split(":", 1)[1]
        if key not in ASSISTANTS:
            await callback.answer("Неизвестный помощник", show_alert=True)
            return
        async with SessionLocal() as db:
            user = await get_or_create_user(db, {
                "id": callback.from_user.id,
                "first_name": callback.from_user.first_name,
                "last_name": callback.from_user.last_name,
                "language_code": callback.from_user.language_code,
            })
            conv = await create_conversation(db, user.id, key, None)
            active_conversations[callback.from_user.id] = str(conv.id)
        await callback.message.answer(
            f"Выбран помощник: {ASSISTANTS[key]['title']['ru']}. Напишите, чем помочь."
        )
        await callback.answer()

    @dp.message(F.text)
    async def chat(message: Message):
        async with SessionLocal() as db:
            user = await get_or_create_user(db, {
                "id": message.from_user.id,
                "first_name": message.from_user.first_name,
                "last_name": message.from_user.last_name,
                "language_code": message.from_user.language_code,
            })
            await db.commit()
            conv_id = active_conversations.get(message.from_user.id)
            conv = None
            if conv_id:
                result = await db.execute(select(Conversation).where(
                    Conversation.id == conv_id, Conversation.user_id == user.id))
                conv = result.scalar_one_or_none()
            if conv is None:
                conv = await create_conversation(db, user.id, "general", None)
                active_conversations[message.from_user.id] = str(conv.id)
            await bot.send_chat_action(message.chat.id, "typing")
            try:
                _, answer = await send_message(db, conv, message.text, user.language)
            except Exception:
                await db.rollback()
                await message.answer("Не удалось получить ответ AI. Проверь настройки API и попробуй ещё раз.")
                return
        # Telegram message length limit is 4096 characters.
        text = answer.content
        for start_idx in range(0, len(text), 4000):
            await message.answer(text[start_idx:start_idx + 4000])

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
