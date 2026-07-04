"""database optimization - BIGINT, partitioning, indexes

WARNING: This migration rebuilds the document table and should be run
during a maintenance window on production. For tables with millions of
rows, expect several minutes of downtime.

Steps:
1. Drop FKs referencing document.document_id
2. Add NOT NULL + DEFAULT to document.create_time
3. Change document_id to BIGINT in all tables
4. Change PK to composite (document_id, create_time)
5. Add RANGE partitioning on create_time
6. Re-add FKs

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-04
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---------- Step 0: Fill NULL create_time values ----------
    op.execute(
        "UPDATE document SET create_time = create_date WHERE create_time IS NULL"
    )
    op.execute(
        "UPDATE document SET create_time = NOW() WHERE create_time IS NULL"
    )

    # ---------- Step 1: Drop FKs referencing document ----------
    # Use batch mode to handle FK drops cleanly
    with op.batch_alter_table("author") as batch_op:
        batch_op.drop_constraint("author_ibfk_1", type_="foreignkey")

    with op.batch_alter_table("document_author") as batch_op:
        batch_op.drop_constraint("document_author_ibfk_1", type_="foreignkey")

    with op.batch_alter_table("annotation") as batch_op:
        batch_op.drop_constraint("annotation_ibfk_1", type_="foreignkey")

    with op.batch_alter_table("image") as batch_op:
        batch_op.drop_constraint("image_ibfk_1", type_="foreignkey")

    # ---------- Step 2: Ensure create_time is NOT NULL ----------
    op.alter_column(
        "document", "create_time",
        existing_type=sa.DateTime(),
        nullable=False,
        server_default=sa.func.now(),
    )

    # ---------- Step 3: Change document_id to BIGINT ----------
    # Referencing tables first, then document
    op.alter_column("author", "document_id", type_=sa.BigInteger())
    op.alter_column("document_author", "document_id", type_=sa.BigInteger())
    op.alter_column("annotation", "document_id", type_=sa.BigInteger())
    op.alter_column("image", "document_id", type_=sa.BigInteger())
    op.alter_column("operation_log", "document_id", type_=sa.BigInteger())
    op.alter_column("document", "document_id", type_=sa.BigInteger())

    # ---------- Step 4: Change PK to composite ----------
    op.execute("ALTER TABLE document DROP PRIMARY KEY")
    op.execute("ALTER TABLE document ADD PRIMARY KEY (document_id, create_time)")

    # ---------- Step 5: Add RANGE partitioning ----------
    op.execute("""
        ALTER TABLE document
        PARTITION BY RANGE (TO_DAYS(create_time)) (
            PARTITION p_historical VALUES LESS THAN (TO_DAYS('2024-01-01')),
            PARTITION p_2024 VALUES LESS THAN (TO_DAYS('2025-01-01')),
            PARTITION p_2025 VALUES LESS THAN (TO_DAYS('2026-01-01')),
            PARTITION p_2026 VALUES LESS THAN (TO_DAYS('2027-01-01')),
            PARTITION p_future VALUES LESS THAN MAXVALUE
        )
    """)

    # ---------- Step 6: Re-add foreign keys ----------
    op.create_foreign_key(
        "author_ibfk_1", "author", "document",
        ["document_id"], ["document_id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "document_author_ibfk_1", "document_author", "document",
        ["document_id"], ["document_id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "annotation_ibfk_1", "annotation", "document",
        ["document_id"], ["document_id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "image_ibfk_1", "image", "document",
        ["document_id"], ["document_id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    # Remove partitioning
    op.execute("ALTER TABLE document REMOVE PARTITIONING")

    # Restore original PK
    op.execute("ALTER TABLE document DROP PRIMARY KEY")
    op.execute("ALTER TABLE document ADD PRIMARY KEY (document_id)")

    # Drop FKs
    with op.batch_alter_table("image") as batch_op:
        batch_op.drop_constraint("image_ibfk_1", type_="foreignkey")
    with op.batch_alter_table("annotation") as batch_op:
        batch_op.drop_constraint("annotation_ibfk_1", type_="foreignkey")
    with op.batch_alter_table("document_author") as batch_op:
        batch_op.drop_constraint("document_author_ibfk_1", type_="foreignkey")
    with op.batch_alter_table("author") as batch_op:
        batch_op.drop_constraint("author_ibfk_1", type_="foreignkey")

    # Revert to INT
    op.alter_column("document", "document_id", type_=sa.Integer())
    op.alter_column("author", "document_id", type_=sa.Integer())
    op.alter_column("document_author", "document_id", type_=sa.Integer())
    op.alter_column("annotation", "document_id", type_=sa.Integer())
    op.alter_column("image", "document_id", type_=sa.Integer())
    op.alter_column("operation_log", "document_id", type_=sa.Integer())

    # Re-add FKs
    op.create_foreign_key("author_ibfk_1", "author", "document", ["document_id"], ["document_id"])
    op.create_foreign_key("document_author_ibfk_1", "document_author", "document", ["document_id"], ["document_id"])
    op.create_foreign_key("annotation_ibfk_1", "annotation", "document", ["document_id"], ["document_id"])
    op.create_foreign_key("image_ibfk_1", "image", "document", ["document_id"], ["document_id"])
