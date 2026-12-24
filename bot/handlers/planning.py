"""Планы, задачи и напоминания."""

import re
from datetime import datetime
from uuid import UUID

from aiogram import F, Router
from aiogram.filters import Command, CommandObject

from app.core.rate_limit import limiter
from app.core.time import to_local
from app.services import planner, reminders, tasks
from app.services.ai_service import get_ai_service
from app.services.errors import ServiceError
from bot.keyboards import app_button, button, markup
from bot.services.dialog import processing, split_message
from bot.services.texts import t

_REMIND = re.compile(
    r"^(\d{4}-\d{2}-\d{2} \d{1,2}:\d{2})\s+(.+?)(?:\s+(daily|weekly|monthly))?$", re.S
)


def parse_remind(args: str) -> tuple[datetime, str, str] | None:
    match = _REMIND.match(args.strip())
    if not match:
        return None
    try:
        when = datetime.strptime(match[1], "%Y-%m-%d %H:%M")
    except ValueError:
        return None
    return when, match[2].strip()[:500], match[3] or "none"


def _uuid(data: str) -> UUID:
    try:
        return UUID(data.split(":", 1)[1])
    except (ValueError, IndexError) as exc:
        raise ServiceError("not_found", 404) from exc


def render_draft(draft, lang: str) -> str:
    payload = draft.payload
    lines = [f"📋 {payload['title']}", payload.get("summary", "")]
    for number, stage in enumerate(payload["stages"], 1):
        lines.append(f"\n{number}. {stage['title']}")
        for task in stage["tasks"]:
            due = f" ({task['due_date']})" if task.get("due_date") else ""
            lines.append(f"  • {task['title']}{due}")
    for key in ("assumptions", "verify"):
        if payload.get(key):
            lines.append("\n" + t(key, lang))
            lines += [f"  • {x}" for x in payload[key]]
    lines.append("\n" + t("draft_note", lang))
    return "\n".join(lines)


async def show_draft(message, db, user, draft) -> None:
    if draft.status == "needs_info":
        user.active_draft_id = draft.id
        await db.commit()
        questions = "\n".join(f"{i}. {q}" for i, q in enumerate(draft.payload["questions"], 1))
        await message.answer(f"{t('questions', draft.language)}\n{questions}")
        return
    user.active_draft_id = None
    await db.commit()
    parts = split_message(render_draft(draft, draft.language))
    keyboard = markup(
        [
            button(t("confirm", user.language), f"ok:{draft.id}"),
            button(t("discard", user.language), f"no:{draft.id}"),
        ]
    )
    for index, part in enumerate(parts):
        await message.answer(part, reply_markup=keyboard if index == len(parts) - 1 else None)


async def plan(message, command: CommandObject, db, user):
    goal = (command.args or "").strip()[:2000]
    if len(goal) < 3:
        await message.answer(t("plan_usage", user.language))
        return
    await limiter.check_ai(user.id)
    async with processing(message, user.language) as stage:
        await stage("thinking")
        draft = await planner.create_draft(
            db, get_ai_service(), user, goal, user.active_assistant_key
        )
        await stage("forming")
    await show_draft(message, db, user, draft)


async def cancel(message, db, user):
    user.active_draft_id = None
    await db.commit()
    await message.answer(t("cancelled", user.language))


async def confirm(callback, db, user):
    await planner.confirm_draft(db, user, _uuid(callback.data))
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(t("plan_saved", user.language))
    await callback.answer()


async def discard(callback, db, user):
    await planner.discard_draft(db, user, _uuid(callback.data))
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer(t("cancelled", user.language))


async def plans(message, db, user):
    items = await planner.list_plans(db, user)
    if not items:
        await message.answer(t("no_plans", user.language))
        return
    rows = [
        [
            button(
                f"{'✅ ' if p['status'] == 'done' else ''}{p['title']} ({p['done']}/{p['total']})",
                f"pl:{p['id']}",
            )
        ]
        for p in items[:30]
    ]
    await message.answer(t("your_plans", user.language), reply_markup=markup(*rows))


async def show_plan(callback, db, user):
    detail = await planner.plan_detail(db, user, _uuid(callback.data))
    lines = [f"📋 {detail['title']}"]
    for stage in detail["stages"]:
        lines.append(f"\n{stage['title']}")
        lines += [
            f"  {'✅' if x['status'] == 'done' else '▫️'} {x['title']}" for x in stage["tasks"]
        ]
    lines += [
        f"  {'✅' if x['status'] == 'done' else '▫️'} {x['title']}" for x in detail["other_tasks"]
    ]
    uid = detail["id"]
    lines.append(f"\n/tasks\n/revise {uid} " + t("rebuild_hint", user.language))
    for part in split_message("\n".join(lines)):
        row = app_button(user.language)
        await callback.message.answer(part, reply_markup=markup(row) if row else None)
    await callback.message.answer(
        detail["title"],
        reply_markup=markup([button("✅", f"finish:{uid}"), button("🗑", f"remove:{uid}")]),
    )
    await callback.answer()


async def task_keyboard(db, user):
    items = await tasks.list_tasks(db, user, status="todo")
    return [[button(f"▫️ {x.title}", f"td:{x.id}")] for x in items[:20]]


async def task_list(message, db, user):
    rows = await task_keyboard(db, user)
    if not rows:
        await message.answer(t("no_tasks", user.language))
        return
    await message.answer(t("your_tasks", user.language), reply_markup=markup(*rows))


async def task_done(callback, db, user):
    await tasks.update_task(db, user, _uuid(callback.data), {"status": "done"})
    await callback.message.edit_reply_markup(reply_markup=markup(*await task_keyboard(db, user)))
    await callback.answer("✅")


async def remind(message, command: CommandObject, db, user):
    parsed = parse_remind(command.args or "")
    if not parsed:
        from bot.services.natural import parse_request

        parsed = parse_request(command.args or "", user.timezone)
    if not parsed:
        await message.answer(t("remind_usage", user.language))
        return
    when, text, recurrence = parsed
    row = await reminders.create_reminder(
        db, user, remind_at=when, text=text, recurrence=recurrence
    )
    local = to_local(row.remind_at, user.timezone).strftime("%Y-%m-%d %H:%M")
    await message.answer(t("reminder_saved", user.language, when=local))


async def reminder_keyboard(db, user):
    return [
        [
            button(
                f"✖️ {to_local(r.remind_at, user.timezone):%d.%m %H:%M} "
                f"{'🔁 ' if r.recurrence != 'none' else ''}{r.text}",
                f"rm:{r.id}",
            ),
            button("✏️", f"editrem:{r.id}"),
            button("✅", f"complete:{r.id}"),
        ]
        for r in (await reminders.list_reminders(db, user))[:20]
    ]


async def reminder_list(message, db, user):
    rows = await reminder_keyboard(db, user)
    if not rows:
        await message.answer(t("no_reminders", user.language))
        return
    await message.answer(t("your_reminders", user.language), reply_markup=markup(*rows))


async def reminder_delete(callback, db, user):
    await reminders.delete_reminder(db, user, _uuid(callback.data))
    await callback.message.edit_reply_markup(
        reply_markup=markup(*await reminder_keyboard(db, user))
    )
    await callback.answer("✖️")


def create_router() -> Router:
    router = Router()
    for handler, name in (
        (plan, "plan"),
        (cancel, "cancel"),
        (plans, "plans"),
        (task_list, "tasks"),
        (remind, "remind"),
        (reminder_list, "reminders"),
    ):
        router.message.register(handler, Command(name))
    for handler, prefix in (
        (confirm, "ok:"),
        (discard, "no:"),
        (show_plan, "pl:"),
        (task_done, "td:"),
        (reminder_delete, "rm:"),
    ):
        router.callback_query.register(handler, F.data.startswith(prefix))
    return router
