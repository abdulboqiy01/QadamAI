import uuid

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import utcnow


def pk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


def created() -> Mapped:
    return mapped_column(DateTime(timezone=True), default=utcnow)


def updated() -> Mapped:
    return mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow,
                         server_default=func.now())
