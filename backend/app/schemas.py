from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime

class TelegramAuthIn(BaseModel):
    init_data: str

class UserOut(BaseModel):
    id: UUID
    telegram_id: int
    language: str
    timezone: str
    display_name: str | None

    model_config = {"from_attributes": True}

class ConversationCreate(BaseModel):
    assistant_key: str = "general"
    title: str | None = None

class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=12000)
    language: str | None = None

class MessageOut(BaseModel):
    id: UUID
    role: str
    content: str
    language: str | None
    created_at: datetime

    model_config = {"from_attributes": True}

class ConversationOut(BaseModel):
    id: UUID
    assistant_key: str
    title: str | None
    created_at: datetime

    model_config = {"from_attributes": True}

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = None
    plan_id: UUID | None = None
