from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ai_service, ai_user, current_user
from app.db.session import get_db
from app.models import User
from app.schemas.api import (
    DraftAnswer,
    DraftConfirm,
    DraftCreate,
    DraftOut,
    PlanPatch,
    Rebuild,
    ReminderCreate,
    ReminderOut,
    ReminderPatch,
    TaskCreate,
    TaskOut,
    TaskPatch,
)
from app.services import planner, reminders, tasks
from app.services.ai_service import AIService

router = APIRouter()


@router.post("/plans/drafts", response_model=DraftOut, status_code=201)
async def new_draft(payload: DraftCreate, db: AsyncSession = Depends(get_db),
                    user: User = Depends(ai_user), ai: AIService = Depends(ai_service)):
    return await planner.create_draft(db, ai, user, payload.goal, payload.assistant_key)


@router.get("/plans/drafts/{draft_id}", response_model=DraftOut)
async def get_draft(draft_id: UUID, db: AsyncSession = Depends(get_db),
                    user: User = Depends(current_user)):
    return await planner.owned_draft(db, user, draft_id)


@router.post("/plans/drafts/{draft_id}/answers", response_model=DraftOut)
async def answer(draft_id: UUID, payload: DraftAnswer, db: AsyncSession = Depends(get_db),
                 user: User = Depends(ai_user), ai: AIService = Depends(ai_service)):
    return await planner.answer_draft(db, ai, user, draft_id, payload.answer)


@router.post("/plans/drafts/{draft_id}/confirm")
async def confirm(draft_id: UUID, payload: DraftConfirm, db: AsyncSession = Depends(get_db),
                  user: User = Depends(current_user)):
    plan = await planner.confirm_draft(db, user, draft_id, payload.create_reminders)
    return {"plan_id": str(plan.id)}


@router.delete("/plans/drafts/{draft_id}", status_code=204)
async def discard(draft_id: UUID, db: AsyncSession = Depends(get_db),
                  user: User = Depends(current_user)):
    await planner.discard_draft(db, user, draft_id)


@router.get("/plans")
async def plans(db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    return {"items": await planner.list_plans(db, user)}


@router.get("/plans/{plan_id}")
async def plan(plan_id: UUID, db: AsyncSession = Depends(get_db),
               user: User = Depends(current_user)):
    return await planner.plan_detail(db, user, plan_id)


@router.patch("/plans/{plan_id}", status_code=204)
async def patch_plan(plan_id: UUID, payload: PlanPatch, db: AsyncSession = Depends(get_db),
                     user: User = Depends(current_user)):
    await planner.update_plan(db, user, plan_id, payload.title, payload.status)


@router.delete("/plans/{plan_id}", status_code=204)
async def remove_plan(plan_id: UUID, db: AsyncSession = Depends(get_db),
                      user: User = Depends(current_user)):
    await planner.delete_plan(db, user, plan_id)


@router.post("/plans/{plan_id}/rebuild", response_model=DraftOut, status_code=201)
async def rebuild(plan_id: UUID, payload: Rebuild, db: AsyncSession = Depends(get_db),
                  user: User = Depends(ai_user), ai: AIService = Depends(ai_service)):
    return await planner.rebuild_plan(db, ai, user, plan_id, payload.instruction)


@router.get("/tasks")
async def list_tasks(plan_id: UUID | None = None, status: Literal["todo", "done"] | None = None,
                     db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    rows = await tasks.list_tasks(db, user, plan_id, status)
    return {"items": [TaskOut.model_validate(t) for t in rows]}


@router.post("/tasks", response_model=TaskOut, status_code=201)
async def create_task(payload: TaskCreate, db: AsyncSession = Depends(get_db),
                      user: User = Depends(current_user)):
    return await tasks.create_task(db, user, **payload.model_dump())


@router.patch("/tasks/{task_id}", response_model=TaskOut)
async def patch_task(task_id: UUID, payload: TaskPatch, db: AsyncSession = Depends(get_db),
                     user: User = Depends(current_user)):
    return await tasks.update_task(db, user, task_id, payload.model_dump(exclude_unset=True))


@router.delete("/tasks/{task_id}", status_code=204)
async def remove_task(task_id: UUID, db: AsyncSession = Depends(get_db),
                      user: User = Depends(current_user)):
    await tasks.delete_task(db, user, task_id)


@router.get("/reminders")
async def list_reminders(db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    rows = await reminders.list_reminders(db, user)
    return {"items": [ReminderOut.model_validate(r) for r in rows]}


@router.post("/reminders", response_model=ReminderOut, status_code=201)
async def create_reminder(payload: ReminderCreate, db: AsyncSession = Depends(get_db),
                          user: User = Depends(current_user)):
    return await reminders.create_reminder(db, user, **payload.model_dump())


@router.patch("/reminders/{reminder_id}", response_model=ReminderOut)
async def patch_reminder(reminder_id: UUID, payload: ReminderPatch,
                         db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    return await reminders.update_reminder(db, user, reminder_id, **payload.model_dump())


@router.delete("/reminders/{reminder_id}", status_code=204)
async def remove_reminder(reminder_id: UUID, db: AsyncSession = Depends(get_db),
                          user: User = Depends(current_user)):
    await reminders.delete_reminder(db, user, reminder_id)
