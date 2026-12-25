import uuid
from datetime import date, datetime

from sqlalchemy import Date, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.common import created, pk, updated


class Track(Base):
    __tablename__ = "learning_courses"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    content: Mapped[dict] = mapped_column(JSONB)


class Learner(Base):
    __tablename__ = "learning_profiles"
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    data: Mapped[dict] = mapped_column(JSONB)
    updated_at: Mapped[datetime] = updated()


class Attempt(Base):
    __tablename__ = "learning_attempts"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    course: Mapped[str] = mapped_column(ForeignKey("learning_courses.id"))
    lesson: Mapped[str] = mapped_column(String(64))
    step: Mapped[int]
    correct: Mapped[bool]
    kind: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = created()


class Award(Base):
    __tablename__ = "learning_awards"
    __table_args__ = (UniqueConstraint("user_id", "reason"),)
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    reason: Mapped[str] = mapped_column(String(100))
    day: Mapped[date] = mapped_column(Date)
    xp: Mapped[int]
    created_at: Mapped[datetime] = created()
