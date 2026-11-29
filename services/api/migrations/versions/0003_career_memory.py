"""Add versioned career items and a rebuildable owner-scoped memory index."""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "career_items",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_career_items_user_id", "career_items", ["user_id"])
    op.create_table(
        "career_item_versions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "item_id", sa.String(36), sa.ForeignKey("career_items.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("valid_from", sa.DateTime(), nullable=False),
        sa.Column("valid_to", sa.DateTime()),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("superseded_at", sa.DateTime()),
        sa.UniqueConstraint("item_id", "version"),
    )
    op.create_index("ix_career_item_versions_item_id", "career_item_versions", ["item_id"])
    op.create_index("ix_career_item_versions_user_id", "career_item_versions", ["user_id"])
    op.create_index("ix_career_temporal", "career_item_versions", ["user_id", "recorded_at", "superseded_at"])
    op.create_table(
        "memory_documents",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_kind", sa.String(20), nullable=False),
        sa.Column("source_id", sa.String(36), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("search_text", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("embedding", Vector(128).with_variant(sa.JSON(), "sqlite"), nullable=False),
        sa.Column("model_id", sa.String(100), nullable=False),
        sa.Column("valid_from", sa.DateTime()),
        sa.Column("valid_to", sa.DateTime()),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("superseded_at", sa.DateTime()),
        sa.Column("retracted", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_memory_documents_user_id", "memory_documents", ["user_id"])
    op.create_index("ix_memory_source", "memory_documents", ["user_id", "source_kind", "source_id"])
    op.create_index(
        "ix_messages_owner_cursor",
        "conversation_messages",
        ["user_id", "conversation_id", "created_at", "id"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX ix_memory_fts ON memory_documents USING gin (to_tsvector('english', search_text))"
        )


def downgrade():
    op.drop_index("ix_messages_owner_cursor", table_name="conversation_messages")
    for table in ["memory_documents", "career_item_versions", "career_items"]:
        op.drop_table(table)
