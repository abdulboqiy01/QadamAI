from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.assistants.registry import ASSISTANTS
from app.models import Assistant


async def enabled_assistants(db: AsyncSession) -> dict[str, str]:
    """Ключ -> дополнительная инструкция из таблицы assistants (если есть)."""
    rows = (await db.execute(select(Assistant))).scalars().all()
    overrides = {r.key: r for r in rows}
    return {
        key: str((overrides[key].config or {}).get("extra", "")) if key in overrides else ""
        for key in ASSISTANTS
        if key not in overrides or overrides[key].enabled
    }
