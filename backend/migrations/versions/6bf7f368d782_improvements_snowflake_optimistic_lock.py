"""improvements_snowflake_optimistic_lock

Revision ID: 6bf7f368d782
Revises: 0002
Create Date: 2026-07-04 08:23:05.944251
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '6bf7f368d782'
down_revision: Union[str, None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add version column for optimistic locking
    op.add_column("document", sa.Column("version", sa.Integer(), nullable=False, server_default="0"))
    # Create comment_log table (append-only, snowflake PK)
    op.create_table(
        "comment_log",
        sa.Column("comment_id", sa.BigInteger(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("comment_id"),
    )
    op.create_index("idx_comment_doc_time", "comment_log", ["document_id", "created_at"])
    # Create stats_snapshot table
    op.create_table(
        "stats_snapshot",
        sa.Column("snapshot_id", sa.BigInteger(), nullable=False),
        sa.Column("snapshot_type", sa.String(50), nullable=False),
        sa.Column("collection_id", sa.Integer(), nullable=True),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("snapshot_data", sa.Text(), nullable=False),
        sa.Column("computed_at", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("snapshot_id"),
    )
    op.create_index("idx_snapshot_type_time", "stats_snapshot", ["snapshot_type", "computed_at"])
    # Composite index for keyset pagination
    op.create_index("idx_document_status_time_id", "document", ["status", "create_time", "document_id"])


def downgrade() -> None:
    op.drop_index("idx_document_status_time_id", table_name="document")
    op.drop_index("idx_snapshot_type_time", table_name="stats_snapshot")
    op.drop_table("stats_snapshot")
    op.drop_index("idx_comment_doc_time", table_name="comment_log")
    op.drop_table("comment_log")
    op.drop_column("document", "version")
