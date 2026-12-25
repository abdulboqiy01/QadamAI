from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.assistants.languages import normalize_language
from app.core.config import settings
from app.models import User


async def get_or_create_user(db: AsyncSession, telegram_user: dict) -> User:
    """Атомарно: параллельные первые запросы не создают конфликт."""
    name = " ".join(
        x for x in [telegram_user.get("first_name"), telegram_user.get("last_name")] if x)[:160]
    query = select(User).where(User.telegram_id == telegram_user["id"])
    user = await db.scalar(query)
    if user is None:
        await db.execute(insert(User).values(
            telegram_id=telegram_user["id"],
            display_name=name or None,
            language=normalize_language(telegram_user.get("language_code")),
            onboarded=False,
            language_mode="auto",
            timezone=settings.default_timezone,
            memory_consent=False,
        ).on_conflict_do_nothing(index_elements=["telegram_id"]))
        user = await db.scalar(query)
    elif name and user.display_name != name:
        user.display_name = name
    await db.commit()
    return user
