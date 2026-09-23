"""add route metadata to AI messages

Revision ID: 0002_add_ai_message_route
Revises: 0001_initial_schema
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_add_ai_message_route"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("ai_messages")}
    if "route" not in columns:
        op.add_column("ai_messages", sa.Column("route", sa.String(length=20), nullable=True))
    indexes = {index["name"] for index in inspector.get_indexes("ai_messages")}
    if "ix_ai_messages_route" not in indexes:
        op.create_index("ix_ai_messages_route", "ai_messages", ["route"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    indexes = {index["name"] for index in inspector.get_indexes("ai_messages")}
    if "ix_ai_messages_route" in indexes:
        op.drop_index("ix_ai_messages_route", table_name="ai_messages")
    columns = {column["name"] for column in inspector.get_columns("ai_messages")}
    if "route" in columns:
        op.drop_column("ai_messages", "route")
