"""Preserve all existing account preferences and messages."""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"


def upgrade():
    op.add_column("users", sa.Column("onboarded", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("messages", sa.Column("favorite", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("messages", sa.Column("feedback", sa.String(4)))
    op.create_index("ix_saved_answers", "messages", ["conversation_id", "created_at"],
                    postgresql_where=sa.text("favorite"))
    op.create_index("ix_user_history", "conversations", ["user_id", "updated_at"])


def downgrade():
    raise RuntimeError("Downgrade would discard preferences and saved answers")
