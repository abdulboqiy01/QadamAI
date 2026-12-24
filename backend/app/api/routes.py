from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.db.models import User, Conversation, Task
from app.api.deps import current_user
from app.assistants.registry import public_assistants, ASSISTANTS
from app.schemas import ConversationCreate, MessageCreate, TaskCreate, UserOut
from app.services.users import get_or_create_user
from app.services.telegram_auth import validate_init_data, TelegramAuthError
from app.services.chat import create_conversation, get_user_conversation, list_messages, send_message

router = APIRouter(prefix="/v1")

@router.post("/auth/telegram", response_model=UserOut)
async def auth_telegram(payload: dict, db: AsyncSession = Depends(get_db)):
    try:
        telegram_user = validate_init_data(payload.get("init_data", ""))
    except TelegramAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    user = await get_or_create_user(db, telegram_user)
    await db.commit()
    await db.refresh(user)
    return user

@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(current_user)):
    return user

@router.get("/assistants")
async def assistants():
    return {"items": public_assistants()}

@router.post("/conversations")
async def new_conversation(payload: ConversationCreate, db: AsyncSession = Depends(get_db),
                           user: User = Depends(current_user)):
    if payload.assistant_key not in ASSISTANTS:
        raise HTTPException(404, "Assistant not found")
    conv = await create_conversation(db, user.id, payload.assistant_key, payload.title)
    return {"id": str(conv.id), "assistant_key": conv.assistant_key, "title": conv.title}

@router.get("/conversations")
async def conversations(db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    result = await db.execute(select(Conversation).where(
        Conversation.user_id == user.id).order_by(Conversation.updated_at.desc()))
    return {"items": [
        {"id": str(c.id), "assistant_key": c.assistant_key, "title": c.title,
         "updated_at": c.updated_at.isoformat()} for c in result.scalars().all()
    ]}

@router.get("/conversations/{conversation_id}/messages")
async def conversation_messages(conversation_id: UUID, db: AsyncSession = Depends(get_db),
                               user: User = Depends(current_user)):
    conv = await get_user_conversation(db, user.id, conversation_id)
    if not conv:
        raise HTTPException(404, "Conversation not found")
    messages = await list_messages(db, conv.id)
    return {"items": [
        {"id": str(m.id), "role": m.role, "content": m.content,
         "language": m.language, "created_at": m.created_at.isoformat()} for m in messages
    ]}

@router.post("/conversations/{conversation_id}/messages")
async def post_message(conversation_id: UUID, payload: MessageCreate,
                       db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    conv = await get_user_conversation(db, user.id, conversation_id)
    if not conv:
        raise HTTPException(404, "Conversation not found")
    try:
        user_msg, assistant_msg = await send_message(db, conv, payload.content, payload.language)
    except Exception as exc:
        await db.rollback()
        # Avoid leaking provider secrets or internal error details.
        raise HTTPException(502, "AI service temporarily unavailable") from exc
    return {
        "user_message": {"id": str(user_msg.id), "content": user_msg.content},
        "assistant_message": {"id": str(assistant_msg.id), "content": assistant_msg.content},
    }

@router.post("/tasks")
async def create_task(payload: TaskCreate, db: AsyncSession = Depends(get_db),
                      user: User = Depends(current_user)):
    task = Task(user_id=user.id, title=payload.title, description=payload.description,
                plan_id=payload.plan_id)
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return {"id": str(task.id), "title": task.title, "status": task.status}

@router.get("/tasks")
async def list_tasks(db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    result = await db.execute(select(Task).where(Task.user_id == user.id).order_by(Task.created_at.desc()))
    return {"items": [{"id": str(t.id), "title": t.title, "status": t.status,
                       "description": t.description} for t in result.scalars().all()]}
