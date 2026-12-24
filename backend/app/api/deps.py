from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.models import User
from app.services.ai_service import AIService, get_ai_service
from app.services.errors import ServiceError
from app.services.telegram_auth import TelegramAuthError, validate_init_data
from app.services.users import get_or_create_user


async def authenticate(request: Request, db: AsyncSession, init_data: str) -> User:
    try:
        telegram_user = validate_init_data(init_data)
    except TelegramAuthError as exc:
        ip = request.client.host if request.client else "unknown"
        await limiter.hit(f"authfail:{ip}", 30, 60)
        raise ServiceError("unauthorized", 401) from exc
    await limiter.hit(f"api:{telegram_user['id']}", settings.rate_limit_per_minute, 60)
    return await get_or_create_user(db, telegram_user)


async def current_user(request: Request,
                       x_telegram_init_data: str = Header(default=""),
                       db: AsyncSession = Depends(get_db)) -> User:
    return await authenticate(request, db, x_telegram_init_data)


async def ai_user(user: User = Depends(current_user)) -> User:
    await limiter.check_ai(user.id)
    return user


def ai_service() -> AIService:
    return get_ai_service()
