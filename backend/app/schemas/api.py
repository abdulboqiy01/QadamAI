from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.time import is_valid_timezone

LanguageMode = Literal["auto", "uz", "ru", "en"]
Recurrence = Literal["none", "daily", "weekly", "monthly"]
Category = Literal["preference", "goal", "fact", "context"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TelegramAuthIn(Input):
    init_data: str = Field(min_length=1, max_length=8192)


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserOut(Out):
    id: UUID
    telegram_id: int
    language: str
    language_mode: str
    timezone: str
    display_name: str | None
    memory_consent: bool


class UserPatch(Input):
    language_mode: LanguageMode | None = None
    timezone: str | None = Field(default=None, max_length=64)
    memory_consent: bool | None = None

    @field_validator("timezone")
    @classmethod
    def known_zone(cls, value):
        if value is not None and not is_valid_timezone(value):
            raise ValueError("unknown timezone")
        return value


class ConversationCreate(Input):
    assistant_key: str = Field(default="general", max_length=50)
    title: str | None = Field(default=None, max_length=200)


class ConversationOut(Out):
    id: UUID
    assistant_key: str
    title: str | None
    updated_at: datetime


class MessageCreate(Input):
    content: str = Field(min_length=1, max_length=8000)


class MessageOut(Out):
    id: UUID
    role: str
    content: str
    language: str | None
    created_at: datetime


class MemoryCreate(Input):
    key: str = Field(min_length=1, max_length=100)
    value: str = Field(min_length=1, max_length=500)
    category: Category = "fact"


class MemoryPatch(Input):
    value: str = Field(min_length=1, max_length=500)
    category: Category | None = None


class MemoryOut(Out):
    id: UUID
    memory_key: str
    memory_value: str
    category: str
    updated_at: datetime


class DraftCreate(Input):
    goal: str = Field(min_length=3, max_length=2000)
    assistant_key: str = Field(default="general", max_length=50)


class DraftAnswer(Input):
    answer: str = Field(min_length=1, max_length=3000)


class DraftConfirm(Input):
    create_reminders: bool = True


class DraftOut(Out):
    id: UUID
    plan_id: UUID | None
    assistant_key: str
    goal: str
    language: str
    status: str
    payload: dict


class Rebuild(Input):
    instruction: str = Field(min_length=3, max_length=2000)


class PlanPatch(Input):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    status: Literal["active", "done", "archived"] | None = None


class TaskCreate(Input):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=2000)
    plan_id: UUID | None = None
    due_at: datetime | None = None
    remind: bool = True


class TaskPatch(Input):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=2000)
    status: Literal["todo", "done"] | None = None
    due_at: datetime | None = None


class TaskOut(Out):
    id: UUID
    plan_id: UUID | None
    step_id: UUID | None
    title: str
    description: str | None
    status: str
    due_at: datetime | None


class ReminderCreate(Input):
    text: str = Field(default="", max_length=500)
    remind_at: datetime
    recurrence: Recurrence = "none"
    task_id: UUID | None = None


class ReminderPatch(Input):
    text: str | None = Field(default=None, max_length=500)
    remind_at: datetime | None = None
    recurrence: Recurrence | None = None


class ReminderOut(Out):
    id: UUID
    task_id: UUID | None
    text: str
    kind: str
    recurrence: str
    timezone: str
    remind_at: datetime
    status: str
