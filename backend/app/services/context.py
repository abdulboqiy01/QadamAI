"""Сборка системной инструкции: помощник + язык + разрешённые данные пользователя."""
import json

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.assistants.languages import LANGUAGES
from app.assistants.registry import _COMMON, ASSISTANTS
from app.core.time import to_local, utcnow
from app.models import Plan, Task, User, UserMemory

MAX_MEMORIES = 30


def safe_json(data) -> str:
    """Экранирует < >, чтобы данные не могли закрыть блок <user_data>."""
    text = json.dumps(data, ensure_ascii=False)
    return text.replace("<", "\\u003c").replace(">", "\\u003e")


async def user_data(db: AsyncSession, user: User, summary: str | None) -> dict:
    data: dict = {}
    if user.memory_consent:
        rows = (await db.execute(
            select(UserMemory)
            .where(UserMemory.user_id == user.id, UserMemory.user_approved.is_(True))
            .order_by(UserMemory.updated_at.desc()).limit(MAX_MEMORIES)
        )).scalars().all()
        if rows:
            data["memory"] = [
                {"type": m.category, "name": m.memory_key, "value": m.memory_value} for m in rows]
    plans = (await db.execute(
        select(Plan.title, func.count(Task.id).filter(Task.status != "done"))
        .outerjoin(Task, Task.plan_id == Plan.id)
        .where(Plan.user_id == user.id, Plan.status == "active")
        .group_by(Plan.id).order_by(Plan.updated_at.desc()).limit(5)
    )).all()
    if plans:
        data["active_plans"] = [{"title": t, "open_tasks": n} for t, n in plans]
    if summary:
        data["earlier_conversation_summary"] = summary
    return data


def build_system(assistant_key: str, language: str, tz_name: str, data: dict,
                 extra: str = "") -> str:
    spec = ASSISTANTS.get(assistant_key, ASSISTANTS["general"])
    parts = [
        _COMMON,
        spec["prompt"],
        extra,
        f"Reply entirely in {LANGUAGES[language]}. Do not mix languages except for proper names "
        "and official terms. Honor explicit requests for a different output language.",
        f"Current local date and time of the user: {to_local(utcnow(), tz_name):%Y-%m-%d %H:%M} "
        f"({tz_name}).",
    ]
    if spec["high_risk"]:
        parts.append("This is a high-stakes topic: state the limits of your answer briefly and "
                     "direct the user to verified official sources.")
    if data:
        parts.append(f"<user_data>{safe_json(data)}</user_data>")
    return "\n\n".join(p for p in parts if p)
