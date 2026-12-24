import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.common import created, pk, updated


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = pk()
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    language: Mapped[str] = mapped_column(String(10), default="ru")
    onboarded: Mapped[bool] = mapped_column(Boolean, default=False, server_default="true")
    language_mode: Mapped[str] = mapped_column(String(10), default="auto", server_default="auto")
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Tashkent")
    display_name: Mapped[str | None] = mapped_column(String(160))
    memory_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    # Состояние бота хранится в БД, чтобы переживать перезапуски
    active_assistant_key: Mapped[str] = mapped_column(
        String(50), default="general", server_default="general")
    active_conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("conversations.id", ondelete="SET NULL", use_alter=True))
    active_draft_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("plan_drafts.id", ondelete="SET NULL", use_alter=True))
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class UserMemory(Base):
    __tablename__ = "user_memories"
    __table_args__ = (UniqueConstraint("user_id", "memory_key"),)
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True)
    memory_key: Mapped[str] = mapped_column(String(100))
    memory_value: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(20), default="fact", server_default="fact")
    user_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()
