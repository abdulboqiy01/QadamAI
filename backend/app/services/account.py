from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Attempt,
    Award,
    Conversation,
    Learner,
    Message,
    Plan,
    PlanDraft,
    PlanStep,
    Reminder,
    Task,
    User,
    UserMemory,
)


async def export_data(db: AsyncSession, user: User) -> dict:
    async def rows(model, *where):
        result = await db.execute(select(model).where(*where))
        return [
            {c.name: (str(getattr(r, c.key)) if getattr(r, c.key) is not None else None)
             for c in model.__table__.columns}
            for r in result.scalars()
        ]

    own = select(Conversation.id).where(Conversation.user_id == user.id)
    plans = select(Plan.id).where(Plan.user_id == user.id)
    return {
        "user": {"language": user.language, "timezone": user.timezone,
                 "display_name": user.display_name, "memory_consent": user.memory_consent},
        "learning": await rows(Learner, Learner.user_id==user.id),
        "attempts": await rows(Attempt, Attempt.user_id==user.id),
        "awards": await rows(Award, Award.user_id==user.id),
        "memories": await rows(UserMemory, UserMemory.user_id == user.id),
        "conversations": await rows(Conversation, Conversation.user_id == user.id),
        "messages": await rows(Message, Message.conversation_id.in_(own)),
        "plans": await rows(Plan, Plan.user_id == user.id),
        "plan_stages": await rows(PlanStep, PlanStep.plan_id.in_(plans)),
        "plan_drafts": await rows(PlanDraft, PlanDraft.user_id == user.id),
        "tasks": await rows(Task, Task.user_id == user.id),
        "reminders": await rows(Reminder, Reminder.user_id == user.id),
    }


async def delete_account(db: AsyncSession, user: User) -> None:
    """Все связанные записи удаляются каскадом."""
    await db.execute(delete(User).where(User.id == user.id))
    await db.commit()
