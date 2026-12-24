from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time import to_utc, utcnow
from app.core.wakeup import notify
from app.models import Plan, Reminder, Task, User
from app.services.errors import ServiceError, not_found
from app.services.reminders import sync_deadline_reminder

MAX_TASKS = 1000


async def owned_task(db: AsyncSession, user: User, task_id: UUID) -> Task:
    task = await db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user.id))
    if task is None:
        raise not_found()
    return task


async def list_tasks(db, user, plan_id: UUID | None = None, status: str | None = None):
    query = select(Task).where(Task.user_id == user.id)
    if plan_id:
        query = query.where(Task.plan_id == plan_id).order_by(Task.position)
    else:
        query = query.order_by(Task.status.desc(), Task.due_at.asc().nulls_last(),
                               Task.created_at.desc())
    if status:
        query = query.where(Task.status == status)
    return list((await db.execute(query.limit(500))).scalars())


async def create_task(db: AsyncSession, user: User, *, title: str, description: str | None = None,
                      plan_id: UUID | None = None, due_at: datetime | None = None,
                      remind: bool = True) -> Task:
    if plan_id and not await db.scalar(
            select(Plan.id).where(Plan.id == plan_id, Plan.user_id == user.id)):
        raise not_found()  # нельзя привязать задачу к чужому плану
    count = await db.scalar(
        select(func.count()).select_from(Task).where(Task.user_id == user.id))
    if count >= MAX_TASKS:
        raise ServiceError("task_limit", 409)
    position = await db.scalar(
        select(func.coalesce(func.max(Task.position), -1) + 1).where(Task.plan_id == plan_id))
    task = Task(user_id=user.id, plan_id=plan_id, title=title, description=description,
                status="todo", position=position,
                due_at=to_utc(due_at, user.timezone) if due_at else None)
    db.add(task)
    await db.flush()
    if remind:
        await sync_deadline_reminder(db, user, task)
    await db.commit()
    await notify()
    return task


async def update_task(db: AsyncSession, user: User, task_id: UUID, changes: dict) -> Task:
    task = await owned_task(db, user, task_id)
    for field in ("title", "description"):
        if field in changes and (changes[field] is not None or field == "description"):
            setattr(task, field, changes[field])
    if "due_at" in changes:
        due = changes["due_at"]
        task.due_at = to_utc(due, user.timezone) if due else None
    if changes.get("status"):
        task.status = changes["status"]
        task.completed_at = utcnow() if task.status == "done" else None
        if task.status == "done":  # выполненная задача больше не напоминает
            await db.execute(delete(Reminder).where(Reminder.task_id == task.id))
    if "due_at" in changes or changes.get("status") == "todo":
        await sync_deadline_reminder(db, user, task)
    await db.commit()
    await notify()
    return task


async def delete_task(db, user, task_id) -> None:
    await db.delete(await owned_task(db, user, task_id))
    await db.commit()
