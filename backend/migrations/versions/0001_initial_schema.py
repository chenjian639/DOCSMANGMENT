"""initial schema - add covering indexes

Revision ID: 0001
Revises:
Create Date: 2026-07-04
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add covering indexes for common query patterns
    op.create_index("idx_document_status_time", "document", ["status", "create_time"], unique=False)
    op.create_index("idx_document_collection_status", "document", ["collection_id", "status"], unique=False)
    op.create_index("idx_document_category_status", "document", ["category_id", "status"], unique=False)
    op.create_index("idx_document_org_status", "document", ["org_id", "status"], unique=False)

    # Add index for operation_log query performance
    op.create_index("idx_oplog_document", "operation_log", ["document_id"], unique=False)
    op.create_index("idx_oplog_user", "operation_log", ["user_id"], unique=False)
    op.create_index("idx_oplog_time", "operation_log", ["operation_time"], unique=False)

    # Add index for annotation queries
    op.create_index("idx_annotation_document", "annotation", ["document_id"], unique=False)

    # Add index for image queries
    op.create_index("idx_image_document", "image", ["document_id"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_image_document", table_name="image")
    op.drop_index("idx_annotation_document", table_name="annotation")
    op.drop_index("idx_oplog_time", table_name="operation_log")
    op.drop_index("idx_oplog_user", table_name="operation_log")
    op.drop_index("idx_oplog_document", table_name="operation_log")
    op.drop_index("idx_document_org_status", table_name="document")
    op.drop_index("idx_document_category_status", table_name="document")
    op.drop_index("idx_document_collection_status", table_name="document")
    op.drop_index("idx_document_status_time", table_name="document")
