"""Напоминания: БД — единственный источник правды, повторы считаются в поясе пользователя."""

import calendar
from datetime import datetime, time, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time import to_local, to_utc, utcnow
from app.core.wakeup import notify
from app.models import Reminder, Task, User
from app.services.errors import ServiceError, not_found

MAX_ACTIVE = 200


def next_occurrence(
    anchor: datetime, recurrence: str, tz_name: str, after: datetime
) -> datetime | None:
    """Следующее срабатывание строго после after; местное время суток сохраняется."""
    if recurrence == "none":
        return None
    start = to_local(anchor, tz_name)

    def at(n: int) -> datetime:
        if recurrence == "monthly":
            month0 = start.month - 1 + n
            year, month = start.year + month0 // 12, month0 % 12 + 1
            day = min(start.day, calendar.monthrange(year, month)[1])
            moment = start.replace(year=year, month=month, day=day)
        else:
            moment = start + timedelta(days=n * (7 if recurrence == "weekly" else 1))
        return to_utc(moment, tz_name)

    period = {"daily": 1, "weekly": 7, "monthly": 31}[recurrence]
    n = max(0, (after - anchor).days // period - 1)
    while at(n) <= after:
        n += 1
    return at(n)


async def _owned_task(db, user: User, task_id: UUID) -> Task:
    task = await db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user.id))
    if task is None:
        raise not_found()
    return task


async def create_reminder(
    db: AsyncSession,
    user: User,
    *,
    remind_at: datetime,
    text: str = "",
    recurrence: str = "none",
    kind: str = "custom",
    task_id: UUID | None = None,
) -> Reminder:
    if task_id:
        task = await _owned_task(db, user, task_id)
        text = text or task.title
    if not text:
        raise ServiceError("reminder_text_required", 422)
    when = to_utc(remind_at, user.timezone)
    if when <= utcnow():
        raise ServiceError("reminder_in_past", 422)
    active = await db.scalar(
        select(func.count())
        .select_from(Reminder)
        .where(Reminder.user_id == user.id, Reminder.status == "scheduled")
    )
    if active >= MAX_ACTIVE:
        raise ServiceError("reminder_limit", 409)
    reminder = Reminder(
        user_id=user.id,
        task_id=task_id,
        kind=kind,
        text=text[:500],
        recurrence=recurrence,
        timezone=user.timezone,
        anchor_at=when,
        remind_at=when,
    )
    db.add(reminder)
    await db.commit()
    await notify()
    return reminder


def deadline_moment(due_at: datetime, tz_name: str) -> datetime | None:
    """09:00 накануне срока; если уже поздно — 09:00 в день срока; иначе сам срок."""
    local_due = to_local(due_at, tz_name)
    now = utcnow()
    for day in (local_due.date() - timedelta(days=1), local_due.date()):
        moment = to_utc(datetime.combine(day, time(9, 0)), tz_name)
        if now < moment <= due_at:
            return moment
    return due_at if due_at > now else None


async def sync_deadline_reminder(db: AsyncSession, user: User, task: Task) -> None:
    """Без commit: выполняется в транзакции изменения задачи."""
    await db.execute(
        delete(Reminder).where(Reminder.task_id == task.id, Reminder.kind == "deadline")
    )
    if task.status == "done" or task.due_at is None:
        return
    moment = deadline_moment(task.due_at, user.timezone)
    if moment:
        db.add(
            Reminder(
                user_id=user.id,
                task_id=task.id,
                text=task.title[:500],
                kind="deadline",
                timezone=user.timezone,
                anchor_at=moment,
                remind_at=moment,
            )
        )


async def list_reminders(db: AsyncSession, user: User) -> list[Reminder]:
    return list(
        (
            await db.execute(
                select(Reminder)
                .where(Reminder.user_id == user.id, Reminder.status.in_(("scheduled", "failed")))
                .order_by(Reminder.remind_at)
                .limit(MAX_ACTIVE)
            )
        ).scalars()
    )


async def _owned(db, user: User, reminder_id: UUID) -> Reminder:
    row = await db.scalar(
        select(Reminder).where(Reminder.id == reminder_id, Reminder.user_id == user.id)
    )
    if row is None:
        raise not_found()
    return row


async def update_reminder(
    db, user, reminder_id, *, text=None, remind_at=None, recurrence=None
) -> Reminder:
    row = await _owned(db, user, reminder_id)
    if text:
        row.text = text
    if recurrence:
        row.recurrence = recurrence
    if remind_at:
        when = to_utc(remind_at, user.timezone)
        if when <= utcnow():
            raise ServiceError("reminder_in_past", 422)
        row.remind_at = row.anchor_at = when
        row.timezone = user.timezone
        row.status, row.attempts, row.next_attempt_at = "scheduled", 0, None
    await db.commit()
    await notify()
    return row


async def delete_reminder(db, user, reminder_id) -> None:
    await db.delete(await _owned(db, user, reminder_id))
    await db.commit()


async def weekly_report(db, user, enabled):
    # Serialize toggles even across bot instances.
    await db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    rows = (
        await db.scalars(
            select(Reminder).where(
                Reminder.user_id == user.id,
                Reminder.kind == "weekly_report",
                Reminder.status == "scheduled",
            )
        )
    ).all()
    if not enabled:
        for row in rows:
            row.status = "cancelled"
    elif not rows:
        local = to_local(utcnow(), user.timezone)
        monday = local.replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(
            days=(-local.weekday()) % 7
        )
        if monday <= local:
            monday += timedelta(days=7)
        return await create_reminder(
            db, user, remind_at=monday, text="📊 /weekly", recurrence="weekly", kind="weekly_report"
        )
    await db.commit()
