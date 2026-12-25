"""New tables only. Versioned content and atomic XP ledger."""

import json
from importlib.resources import files
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade():
    courses = op.create_table(
        "learning_courses",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("content", JSONB(), nullable=False),
    )
    for course in json.loads(
        files("app.learning").joinpath("catalog.json").read_text(encoding="utf8")
    ):
        op.execute(
            courses.insert().values(
                id=course["id"],
                content=sa.cast(op.inline_literal(json.dumps(course, ensure_ascii=False)), JSONB()),
            )
        )

    def owner(pk=False):
        return sa.Column(
            "user_id",
            UUID(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=pk,
        )

    def stamp(name="created_at"):
        return sa.Column(
            name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        )

    op.create_table(
        "learning_profiles",
        owner(True),
        sa.Column("data", JSONB(), nullable=False),
        stamp("updated_at"),
    )
    op.create_table(
        "learning_attempts",
        sa.Column("id", UUID(), primary_key=True),
        owner(),
        sa.Column("course", sa.String(32), sa.ForeignKey("learning_courses.id"), nullable=False),
        sa.Column("lesson", sa.String(64), nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        stamp(),
    )
    op.create_table(
        "learning_awards",
        sa.Column("id", UUID(), primary_key=True),
        owner(),
        sa.Column("reason", sa.String(100), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("xp", sa.Integer(), nullable=False),
        stamp(),
        sa.UniqueConstraint("user_id", "reason"),
    )
    for table in ("learning_attempts", "learning_awards"):
        op.create_index("ix_" + table + "_user_id", table, ["user_id"])


def downgrade():
    raise RuntimeError("Preserve learning history. Roll back the application only.")
