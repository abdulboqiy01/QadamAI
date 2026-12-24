import json
import logging
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ai_service, ai_user, current_user
from app.db.session import SessionLocal, get_db
from app.integrations.ai.base import AIError, ChatTurn
from app.models import Conversation, User
from app.schemas.api import ConversationCreate, ConversationOut, MessageCreate, MessageOut
from app.services import chat, memory
from app.services.ai_service import AIService
from app.services.errors import ServiceError

router = APIRouter()
log = logging.getLogger(__name__)


async def _summarize(ai: AIService, conversation_id: UUID) -> None:
    try:
        async with SessionLocal() as db:
            await chat.summarize_if_needed(db, ai, conversation_id)
    except Exception as exc:  # фоновая задача не должна ронять запрос
        log.warning("Сводка не обновлена: %s", type(exc).__name__)


@router.post("/conversations", response_model=ConversationOut)
async def new_conversation(payload: ConversationCreate, db: AsyncSession = Depends(get_db),
                           user: User = Depends(current_user)):
    return await chat.create_conversation(db, user, payload.assistant_key, payload.title)


@router.get("/conversations")
async def conversations(db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    rows = (await db.execute(
        select(Conversation).where(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc()).limit(100))).scalars()
    return {"items": [ConversationOut.model_validate(c) for c in rows]}


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: UUID, db: AsyncSession = Depends(get_db),
                              user: User = Depends(current_user)):
    await db.delete(await chat.get_user_conversation(db, user.id, conversation_id))
    await db.commit()


@router.get("/conversations/{conversation_id}/messages")
async def messages(conversation_id: UUID, limit: int = Query(100, ge=1, le=200),
                   db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    conv = await chat.get_user_conversation(db, user.id, conversation_id)
    rows = await chat.list_messages(db, conv.id, limit)
    return {"items": [MessageOut.model_validate(m) for m in rows]}


@router.post("/conversations/{conversation_id}/messages")
async def post_message(conversation_id: UUID, payload: MessageCreate, background: BackgroundTasks,
                       db: AsyncSession = Depends(get_db), user: User = Depends(ai_user),
                       ai: AIService = Depends(ai_service)):
    conv = await chat.get_user_conversation(db, user.id, conversation_id)
    question, answer = await chat.send_message(db, ai, user, conv, payload.content)
    background.add_task(_summarize, ai, conversation_id)
    return {"user_message": MessageOut.model_validate(question),
            "assistant_message": MessageOut.model_validate(answer)}


def _sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


@router.post("/conversations/{conversation_id}/messages/stream")
async def stream(conversation_id: UUID, payload: MessageCreate, background: BackgroundTasks,
                 db: AsyncSession = Depends(get_db), user: User = Depends(ai_user),
                 ai: AIService = Depends(ai_service)):
    conv = await chat.get_user_conversation(db, user.id, conversation_id)
    prepared = await chat.prepare(db, user, conv, payload.content, ai.history_messages)

    async def events():
        try:
            async with SessionLocal() as session:
                async for kind, value in chat.stream_message(session, ai, user, prepared):
                    if kind == "delta":
                        yield _sse("delta", {"text": value})
                    else:
                        yield _sse("done", {
                            "assistant_message":
                                MessageOut.model_validate(value[1]).model_dump(mode="json")})
        except (AIError, ServiceError) as exc:
            yield _sse("error", {"code": exc.code})
        except Exception as exc:
            log.error("Ошибка стриминга: %s", type(exc).__name__)
            yield _sse("error", {"code": "internal_error"})

    background.add_task(_summarize, ai, conversation_id)
    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@router.post("/conversations/{conversation_id}/memory-suggestions")
async def memory_suggestions(conversation_id: UUID, db: AsyncSession = Depends(get_db),
                             user: User = Depends(ai_user), ai: AIService = Depends(ai_service)):
    conv = await chat.get_user_conversation(db, user.id, conversation_id)
    rows = await chat.list_messages(db, conv.id, 30)
    await db.commit()
    turns = [ChatTurn(m.role, m.content) for m in rows]
    return {"items": await memory.suggest_memories(ai, user, turns)}
