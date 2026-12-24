"""Отдельный процесс доставки напоминаний.

Очередь — таблица reminders (FOR UPDATE SKIP LOCKED), поэтому перезапуск ничего не теряет,
а несколько копий не отправляют одно и то же. Гарантия доставки — «не менее одного раза».
"""

import asyncio
import logging
from datetime import timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from sqlalchemy import func, or_, select

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.time import utcnow
from app.core.wakeup import Waker
from app.db import session
from app.models import Reminder, Task, User
from app.services.reminders import next_occurrence

log = logging.getLogger("worker")
MAX_ATTEMPTS = 5
LEASE = timedelta(minutes=2)
HEADERS = {"uz": "⏰ Eslatma", "ru": "⏰ Напоминание", "en": "⏰ Reminder"}


async def claim(limit: int = 20) -> list[tuple]:
    now = utcnow()
    async with session.SessionLocal() as db:
        rows = (
            (
                await db.execute(
                    select(Reminder)
                    .where(
                        Reminder.status == "scheduled",
                        Reminder.remind_at <= now,
                        or_(Reminder.next_attempt_at.is_(None), Reminder.next_attempt_at <= now),
                        or_(Reminder.locked_until.is_(None), Reminder.locked_until < now),
                    )
                    .order_by(Reminder.remind_at)
                    .limit(limit)
                    .with_for_update(skip_locked=True)
                )
            )
            .scalars()
            .all()
        )
        jobs = []
        for reminder in rows:
            user = await db.get(User, reminder.user_id)
            task = await db.get(Task, reminder.task_id) if reminder.task_id else None
            if task and task.status == "done":
                reminder.status = "cancelled"
                continue
            reminder.locked_until = now + LEASE
            text = reminder.text or (task.title if task else "")
            if reminder.kind == "weekly_report":
                count = await db.scalar(
                    select(func.count(Task.id)).where(
                        Task.user_id == user.id,
                        Task.status == "done",
                        Task.completed_at >= now - timedelta(days=7),
                    )
                )
                label = {
                    "ru": "Выполнено задач за 7 дней",
                    "uz": "7 kunda bajarilgan vazifalar",
                    "en": "Tasks completed in 7 days",
                }[user.language]
                text = f"📊 {label}: {count} · /plans"
            jobs.append(
                (
                    reminder.id,
                    reminder.remind_at,
                    user.telegram_id,
                    f"{HEADERS[user.language]}: {text}",
                )
            )
        await db.commit()
    return jobs


async def finish(
    reminder_id,
    claimed_at,
    *,
    sent: bool,
    retry_after: float | None = None,
    permanent: bool = False,
) -> None:
    async with session.SessionLocal() as db:
        reminder = await db.get(Reminder, reminder_id, with_for_update=True)
        if reminder is None or reminder.status != "scheduled":
            return
        now = utcnow()
        reminder.locked_until = None
        if reminder.remind_at != claimed_at:  # пользователь перенёс во время отправки
            await db.commit()
            return
        upcoming = next_occurrence(
            reminder.anchor_at or reminder.remind_at, reminder.recurrence, reminder.timezone, now
        )
        if sent:
            reminder.last_sent_at, reminder.attempts, reminder.next_attempt_at = now, 0, None
            if upcoming:
                reminder.remind_at = upcoming
            else:
                reminder.status = "sent"
        elif retry_after:  # просьба Telegram подождать не считается неудачей
            reminder.next_attempt_at = now + timedelta(seconds=retry_after)
        else:
            reminder.attempts += 1
            if not permanent and reminder.attempts < MAX_ATTEMPTS:
                delay = min(30 * 2**reminder.attempts, 900)
                reminder.next_attempt_at = now + timedelta(seconds=delay)
            elif upcoming and not permanent:  # повторяющееся не умирает из-за сбоя сети
                reminder.remind_at = upcoming
                reminder.attempts, reminder.next_attempt_at = 0, None
            else:
                reminder.status = "failed"
        await db.commit()


async def run_once(bot) -> int:
    jobs = await claim()
    for reminder_id, claimed_at, chat_id, text in jobs:
        try:
            await bot.send_message(chat_id, text)
        except TelegramRetryAfter as exc:
            await finish(reminder_id, claimed_at, sent=False, retry_after=exc.retry_after)
        except (TelegramForbiddenError, TelegramBadRequest) as exc:
            log.warning("Напоминание %s не доставить: %s", reminder_id, type(exc).__name__)
            await finish(reminder_id, claimed_at, sent=False, permanent=True)
        except Exception as exc:
            log.warning("Ошибка отправки %s: %s", reminder_id, type(exc).__name__)
            await finish(reminder_id, claimed_at, sent=False)
        else:
            await finish(reminder_id, claimed_at, sent=True)
    return len(jobs)


async def seconds_until_next() -> float | None:
    """Через сколько секунд станет доступно ближайшее напоминание."""
    ready_at = func.greatest(Reminder.remind_at, Reminder.next_attempt_at, Reminder.locked_until)
    async with session.SessionLocal() as db:
        moment = await db.scalar(select(func.min(ready_at)).where(Reminder.status == "scheduled"))
    return None if moment is None else (moment - utcnow()).total_seconds()


async def idle_delay(subscribed: bool) -> float:
    cap = settings.reminder_max_idle_seconds if subscribed else settings.reminder_poll_seconds
    upcoming = await seconds_until_next()
    return cap if upcoming is None else min(max(upcoming, 1), cap)


async def main() -> None:
    setup_logging(settings.log_level)
    if not settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN не задан")
    await session.wait_for_db()
    bot = Bot(settings.telegram_bot_token)
    try:
        await run_loop(bot)
    finally:
        await bot.session.close()
        await session.dispose()


async def run_loop(bot: Bot) -> None:
    waker = Waker()
    failures = 0
    try:
        while True:
            try:
                subscribed = await waker.connect()
                sent = await run_once(bot)
                delay = 1 if sent else await idle_delay(subscribed)
                failures = 0
            except Exception as exc:  # потеря связи с БД: ждём и пробуем снова
                failures += 1
                delay = min(2**failures, 60)
                log.error("Цикл напоминаний: %s, пауза %d c", type(exc).__name__, delay)
            await waker.wait(delay)
    finally:
        await waker.close()


if __name__ == "__main__":
    asyncio.run(main())
