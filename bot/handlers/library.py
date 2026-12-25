from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from sqlalchemy import select

from app.core.rate_limit import limiter
from app.models import Conversation, Message
from app.services import chat, memory, planner, reminders
from app.services.ai_service import get_ai_service
from app.services.errors import ServiceError, not_found
from bot.handlers import planning, start
from bot.handlers.memory import show
from bot.keyboards import ACTIONS, MENU, app_button, button, markup
from bot.services.dialog import processing, split_message
from bot.services.navigation import learning_summary
from bot.services.texts import t


def answers(user):
    return (
        select(Message)
        .join(Conversation)
        .where(Conversation.user_id == user.id, Message.role == "assistant")
    )


async def browse(message, db, user, kind, page=0, query=""):
    history = kind == "history"
    if history:
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == user.id)
            .order_by(Conversation.updated_at.desc(), Conversation.id)
        )
    else:
        stmt = (
            answers(user)
            .where(Message.favorite.is_(True))
            .order_by(Message.created_at.desc(), Message.id)
        )
        if query:
            stmt = stmt.where(Message.content.icontains(query, autoescape=True))
    items = (await db.scalars(stmt.offset(page * 10).limit(11))).all()
    rows = []
    for item in items[:10]:
        if history:
            rows.append([button(item.title or str(item.created_at.date()), f"resume:{item.id}")])
        else:
            rows.append([button(item.content, f"read:{item.id}"), button("✖️", f"unsave:{item.id}")])
    if len(items) > 10 and not query:
        rows.append([button(t("next_page", user.language), f"{kind}:{page + 1}")])
    title = t(kind, user.language)
    if not rows:
        title += "\n" + t("empty", user.language)
    if not history:
        title += "\n" + t("search", user.language)
    await message.answer(title, reply_markup=markup(*rows) if rows else None)


async def menu(message, db, user, command: CommandObject | None = None):
    if command:
        key = command.command
    else:
        key = ACTIONS[message.text]
    if key == "learn":
        return await start.open_app(message, user)
    if key in MENU and key != "settings":
        return await learning_summary(message, db, user, key)
    if key in ("history", "favorites"):
        await browse(message, db, user, key, query=(command.args or "").strip() if command else "")
    elif key in ("settings", "weekly"):
        await message.answer(
            f"{user.display_name or 'QadamAI'} · {user.language} · {user.timezone}\n"
            + t("profile", user.language),
            reply_markup=markup(
                [
                    button(t("lang_label", user.language), "prefs:lang"),
                    button(t("memory_label", user.language), "prefs:memory"),
                ],
                [
                    button("✅ " + t("weekly", user.language), "weekly:on"),
                    button(t("weekly_off", user.language), "weekly:off"),
                ],
                *[
                    row
                    for row in (
                        app_button(user.language, "notifications", "notify_label"),
                        app_button(user.language, "settings", "account_label"),
                    )
                    if row
                ],
            ),
        )
    elif key == "new":
        await start.new_chat(message, db, user)
    elif key == "help_label":
        await start.help_command(message, user)
    elif key == "goals":
        await message.answer(t("plan_usage", user.language) + "\n/tasks")
        await planning.plans(message, db, user)
    elif key == "reminders":
        await message.answer(t("remind_usage", user.language))
        await planning.reminder_list(message, db, user)


async def action(callback, db, user):
    key, value = callback.data.split(":", 1)
    msg = callback.message
    lang = user.language
    if key == "weekly":
        await reminders.weekly_report(db, user, value == "on")
    elif key == "prefs":
        if value == "lang":
            await start.language(msg, user)
        else:
            await show(msg, db, user)
    elif key in ("history", "favorites"):
        if not value.isdigit() or len(value) > 6:
            raise not_found()
        await browse(msg, db, user, key, int(value))
    else:
        uid = planning._uuid(callback.data)
        if key == "resume":
            conv = await chat.get_user_conversation(db, user.id, uid)
            messages = await chat.list_messages(db, uid, limit=6)
            user.active_conversation_id, user.active_assistant_key, user.active_draft_id = (
                conv.id,
                conv.assistant_key,
                None,
            )
            await db.commit()
            excerpt = "\n\n".join(
                ("👤 " if x.role == "user" else "✨ ") + x.content[:550] for x in messages
            )
            await msg.answer(excerpt or t("new_chat", lang))
        elif key in ("save", "unsave", "read", "up", "down"):
            item = await db.scalar(answers(user).where(Message.id == uid))
            if not item:
                raise not_found()
            if key == "read":
                for part in split_message(item.content):
                    await msg.answer(part)
            else:
                if key in ("save", "unsave"):
                    item.favorite = key == "save"
                else:
                    item.feedback = key
                await db.commit()
                return await callback.answer(t("saved", lang))
        elif key == "finish":
            await planner.update_plan(db, user, uid, None, "done")
        elif key == "remove":
            await msg.answer(
                t("confirm_delete", lang), reply_markup=markup([button("🗑", f"erase:{uid}")])
            )
        elif key == "erase":
            await planner.delete_plan(db, user, uid)
        elif key == "complete":
            row = await reminders._owned(db, user, uid)
            row.status = "done"
            await db.commit()
        elif key == "editmem":
            row = await memory._owned(db, user, uid)
            await msg.answer(f"{row.memory_value}\n/editmemory {uid} " + t("edit", lang))
        elif key == "editrem":
            row = await reminders._owned(db, user, uid)
            await msg.answer(
                f"{row.text}\n/editreminder {uid} YYYY-MM-DD HH:MM "
                + t("edit", lang)
                + " [daily|weekly|monthly]"
            )
    await callback.answer("✅")


async def edit(message, db, user, command):
    uid, _, text = (command.args or "").partition(" ")
    uid = planning._uuid(":" + uid)
    text = text.strip()
    if not text:
        raise ServiceError("invalid_input", 422)
    if command.command == "editmemory":
        await memory.update_memory(db, user, uid, text[:500], None)
    elif command.command == "editreminder":
        parsed = planning.parse_remind(text)
        if not parsed:
            return await message.answer(t("remind_usage", user.language))
        moment, body, repeat = parsed
        await reminders.update_reminder(
            db, user, uid, text=body, remind_at=moment, recurrence=repeat
        )
    else:
        await limiter.check_ai(user.id)
        async with processing(message, user.language) as stage:
            await stage("thinking")
            draft = await planner.rebuild_plan(db, get_ai_service(), user, uid, text[:2000])
            await stage("forming")
        return await planning.show_draft(message, db, user, draft)
    await message.answer(t("saved", user.language))


def create_router():
    router = Router()
    router.message.register(menu, Command("weekly", "settings", "history", "favorites", "goals"))
    router.message.register(menu, F.text.in_(set(ACTIONS)))
    router.message.register(edit, Command("editmemory", "editreminder", "revise"))
    router.callback_query.register(
        action,
        F.data.regexp(
            r"^(weekly|prefs|history|favorites|resume|save|unsave|read|up|down|finish|remove|erase|complete|editmem|editrem):"
        ),
    )
    return router
