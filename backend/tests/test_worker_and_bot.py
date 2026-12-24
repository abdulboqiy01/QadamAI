"""Воркер напоминаний и бот: настоящие обработчики aiogram, Telegram API подменён."""
import asyncio
import json
import os
from datetime import datetime, timedelta, timezone

import pytest
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramForbiddenError
from aiogram.methods import EditMessageText, SendMessage, TelegramMethod
from aiogram.types import CallbackQuery, Chat, Message, Update
from aiogram.types import User as TgUser
from bot.main import build_dispatcher
from sqlalchemy import select

from app.core import wakeup
from app.core.config import settings
from app.db import session
from app.models import Plan, Reminder, Task, User
from app.services import reminders
from app.services.users import get_or_create_user
from app.workers import reminders as worker
from tests.conftest import TOKEN


class Telegram(BaseSession):
    def __init__(self):
        super().__init__()
        self.sent: list = []
        self.fail = False

    async def make_request(self, bot, method: TelegramMethod, timeout=None):  # noqa: ASYNC109
        if self.fail:
            raise TelegramForbiddenError(method=method, message="blocked")
        self.sent.append(method)
        if isinstance(method, SendMessage | EditMessageText):
            message = Message(message_id=len(self.sent), date=datetime.now(timezone.utc),
                              chat=Chat(id=1, type="private"), text=method.text)
            return message.as_(bot)
        return True

    async def close(self):
        pass

    async def stream_content(self, *args, **kwargs):
        yield b""

    def texts(self):
        return [m.text for m in self.sent if isinstance(m, SendMessage | EditMessageText)]


@pytest.fixture
def telegram():
    return Telegram()


@pytest.fixture
def bot(telegram):
    return Bot(TOKEN, session=telegram)


ME = TgUser(id=77, is_bot=False, first_name="Ali", language_code="ru")


async def say(dp, bot, text, chat_type="private"):
    message = Message(message_id=1, date=datetime.now(timezone.utc),
                      chat=Chat(id=77, type=chat_type), from_user=ME, text=text)
    await dp.feed_update(bot, Update(update_id=1, message=message))


async def press(dp, bot, data):
    message = Message(message_id=2, date=datetime.now(timezone.utc),
                      chat=Chat(id=77, type="private"), text="menu")
    query = CallbackQuery(id="1", from_user=ME, chat_instance="x", data=data, message=message)
    await dp.feed_update(bot, Update(update_id=2, callback_query=query))


async def rows(model):
    async with session.SessionLocal() as db:
        return (await db.execute(select(model))).scalars().all()


async def test_bot_dialog_survives_restart(database, fake_ai, telegram, bot):
    dp = build_dispatcher()
    await say(dp, bot, "/start")
    await press(dp, bot, "as:career")
    fake_ai.replies = ["Ответ один"]
    await say(dp, bot, "Помоги с резюме")
    assert "Ответ один" in telegram.texts()

    # «перезапуск»: новый диспетчер без состояния в памяти
    for module_router in dp.sub_routers:
        module_router._parent_router = None
    dp = build_dispatcher()
    fake_ai.replies = ["Ответ два"]
    await say(dp, bot, "А дальше?")
    assert [t.content for t in fake_ai.calls[-1]["turns"]][:2] == ["Помоги с резюме", "Ответ один"]
    assert "Career Assistant" in fake_ai.calls[-1]["system"]


async def test_bot_planner_tasks_reminders_memory(database, fake_ai, telegram, bot):
    dp = build_dispatcher()
    fake_ai.replies = [
        json.dumps({"status": "need_info", "questions": ["Какая страна?"]}),
        json.dumps({"status": "plan", "title": "Учёба", "stages": [
            {"title": "Этап", "tasks": [{"title": "IELTS"}]}]})]
    await say(dp, bot, "/plan Хочу учиться за границей")
    assert "Какая страна?" in telegram.texts()[-1]
    await say(dp, bot, "Германия")
    draft = (await rows(User))[0].active_draft_id
    assert draft is None and "IELTS" in telegram.texts()[-1]
    keyboard = telegram.sent[-1].reply_markup.inline_keyboard[0]
    await press(dp, bot, keyboard[0].callback_data)
    assert [p.title for p in await rows(Plan)] == ["Учёба"]

    await say(dp, bot, "/tasks")
    await press(dp, bot, telegram.sent[-1].reply_markup.inline_keyboard[0][0].callback_data)
    assert (await rows(Task))[0].status == "done"

    await say(dp, bot, "/remind 2099-01-01 09:00 Позвонить daily")
    reminder = (await rows(Reminder))[0]
    assert reminder.recurrence == "daily" and reminder.remind_at.hour == 4  # UTC+5
    await say(dp, bot, "/reminders")
    await press(dp, bot, f"rm:{reminder.id}")
    assert await rows(Reminder) == []

    await say(dp, bot, "/remember учу Python")
    assert "/memory" in telegram.texts()[-1]  # без согласия не сохраняется
    await press(dp, bot, "mem:on")
    await say(dp, bot, "/remember учу Python")
    await say(dp, bot, "/memory")
    assert "учу Python" in telegram.sent[-1].reply_markup.inline_keyboard[0][0].text
    for command in ("/help", "/plans", "/language", "/assistants", "/timezone Europe/Berlin"):
        await say(dp, bot, command)
    assert (await rows(User))[0].timezone == "Europe/Berlin"


async def test_bot_reports_expected_errors_after_rollback(database, fake_ai, telegram, bot):
    dp = build_dispatcher()
    await say(dp, bot, "/start")
    await press(dp, bot, "rm:00000000-0000-0000-0000-000000000000")
    answers = [m for m in telegram.sent if type(m).__name__ == "AnswerCallbackQuery"]
    assert answers[-1].text == "Не найдено."


async def test_bot_ignores_groups(database, fake_ai, telegram, bot):
    await say(build_dispatcher(), bot, "/tasks", chat_type="group")
    assert telegram.sent == []


async def _due_reminder(recurrence="none"):
    async with session.SessionLocal() as db:
        user = await get_or_create_user(db, {"id": 555, "first_name": "A"})
        row = await reminders.create_reminder(
            db, user, text="wake", recurrence=recurrence,
            remind_at=datetime.now(timezone.utc) + timedelta(hours=1))
        row.remind_at = row.anchor_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        await db.commit()


async def test_worker_sends_once(database, telegram, bot):
    await _due_reminder()
    first, second = await asyncio.gather(worker.run_once(bot), worker.run_once(bot))
    assert first + second == 1 and len(telegram.sent) == 1
    assert (await rows(Reminder))[0].status == "sent"
    assert await worker.run_once(bot) == 0


async def test_worker_recurring_and_blocked_user(database, telegram, bot):
    await _due_reminder("daily")
    await worker.run_once(bot)
    row = (await rows(Reminder))[0]
    assert row.status == "scheduled" and row.remind_at > datetime.now(timezone.utc)
    async with session.SessionLocal() as db:
        item = await db.get(Reminder, row.id)
        item.remind_at = datetime.now(timezone.utc)
        await db.commit()
    telegram.fail = True
    await worker.run_once(bot)
    assert (await rows(Reminder))[0].status == "failed"


async def test_recurring_survives_outage_and_reschedule_is_kept(database, telegram, bot):
    await _due_reminder("daily")
    row = (await rows(Reminder))[0]
    for _ in range(worker.MAX_ATTEMPTS):
        await worker.finish(row.id, row.remind_at, sent=False)
    after = (await rows(Reminder))[0]
    assert after.status == "scheduled" and after.remind_at > datetime.now(timezone.utc)

    later = datetime.now(timezone.utc) + timedelta(days=30)
    async with session.SessionLocal() as db:
        item = await db.get(Reminder, row.id)
        item.remind_at, item.recurrence = later, "none"
        await db.commit()
    await worker.finish(row.id, row.remind_at, sent=True)  # старая отправка завершилась
    final = (await rows(Reminder))[0]
    assert final.status == "scheduled" and final.remind_at == later


async def test_worker_sleeps_until_due_and_wakes_on_signal(database, monkeypatch):
    """Требует Redis (TEST_REDIS_URL), иначе проверяется только расчёт паузы."""
    assert await worker.idle_delay(True) == settings.reminder_max_idle_seconds
    async with session.SessionLocal() as db:
        user = await get_or_create_user(db, {"id": 556, "first_name": "B"})
        await reminders.create_reminder(
            db, user, text="soon", remind_at=datetime.now(timezone.utc) + timedelta(seconds=90))
    assert 60 < await worker.idle_delay(True) <= 90
    assert await worker.idle_delay(False) <= settings.reminder_poll_seconds

    url = os.environ.get("TEST_REDIS_URL")
    if not url:
        return
    monkeypatch.setattr(settings, "redis_url", url)
    monkeypatch.setattr(wakeup, "_publisher", None)
    waker = wakeup.Waker()
    assert await waker.connect()
    waiting = asyncio.create_task(waker.wait(30))
    await asyncio.sleep(0.2)
    await wakeup.notify()
    await asyncio.wait_for(waiting, 3)
    await waker.close()
    await wakeup._publisher.aclose()
