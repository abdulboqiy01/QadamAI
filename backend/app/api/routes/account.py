from uuid import UUID

from aiogram.exceptions import TelegramAPIError
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import authenticate, current_user
from app.assistants.registry import public_assistants
from app.db.session import get_db
from app.models import User
from app.schemas.api import (
    MemoryCreate,
    MemoryOut,
    MemoryPatch,
    TelegramAuthIn,
    UserOut,
    UserPatch,
)
from app.services import account, memory
from app.services.assistants import enabled_assistants

router = APIRouter()


@router.post("/auth/telegram", response_model=UserOut)
async def auth_telegram(payload: TelegramAuthIn, request: Request,
                        db: AsyncSession = Depends(get_db)):
    return await authenticate(request, db, payload.init_data)


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(current_user)):
    return user


@router.patch("/me", response_model=UserOut)
async def patch_me(payload: UserPatch, request: Request, user: User = Depends(current_user),
                   db: AsyncSession = Depends(get_db)):
    previous_language = user.language
    changes = payload.model_dump(exclude_none=True)
    for key, value in changes.items():
        setattr(user, key, value)
    if payload.language_mode and payload.language_mode != "auto":
        user.language = payload.language_mode
        user.onboarded = True
    await db.commit()
    channel = getattr(request.app.state, "telegram", None)
    if channel and user.language != previous_language:
        # Telegram replaces a reply keyboard only when a new message is sent.
        from bot.keyboards import main_menu
        from bot.services.texts import t

        try:
            await channel[0].send_message(
                user.telegram_id, t("saved", user.language),
                reply_markup=main_menu(user.language), disable_notification=True,
            )
        except TelegramAPIError:
            # The saved preference still applies if the bot is blocked.
            pass
    return user


@router.get("/me/export")
async def export_me(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return await account.export_data(db, user)


@router.delete("/me", status_code=204)
async def delete_me(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    await account.delete_account(db, user)


@router.get("/assistants")
async def assistants(db: AsyncSession = Depends(get_db)):
    return {"items": public_assistants(await enabled_assistants(db))}


@router.get("/memories")
async def memories(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return {"items": [MemoryOut.model_validate(m) for m in await memory.list_memories(db, user)]}


@router.post("/memories", response_model=MemoryOut, status_code=201)
async def add_memory(payload: MemoryCreate, user: User = Depends(current_user),
                     db: AsyncSession = Depends(get_db)):
    return await memory.save_memory(db, user, payload.key, payload.value, payload.category)


@router.patch("/memories/{memory_id}", response_model=MemoryOut)
async def edit_memory(memory_id: UUID, payload: MemoryPatch, user: User = Depends(current_user),
                      db: AsyncSession = Depends(get_db)):
    return await memory.update_memory(db, user, memory_id, payload.value, payload.category)


@router.delete("/memories/{memory_id}", status_code=204)
async def remove_memory(memory_id: UUID, user: User = Depends(current_user),
                        db: AsyncSession = Depends(get_db)):
    await memory.delete_memory(db, user, memory_id)


@router.delete("/memories", status_code=204)
async def remove_all_memories(user: User = Depends(current_user),
                              db: AsyncSession = Depends(get_db)):
    await memory.delete_all_memories(db, user)
