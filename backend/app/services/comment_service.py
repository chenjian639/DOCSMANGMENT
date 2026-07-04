from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.comment_log import CommentLog
from app.core.snowflake import snowflake


class CommentService:
    def __init__(self, db: Session):
        self.db = db

    def create_comment(self, document_id: int, content: str, user_id: int) -> CommentLog:
        """Single comment insert with snowflake ID — no auto-increment bottleneck."""
        comment = CommentLog(
            comment_id=snowflake.next_id(),
            document_id=document_id,
            user_id=user_id,
            content=content,
        )
        self.db.add(comment)
        self.db.flush()
        return comment

    def batch_create_comments(self, document_id: int, comments: List[dict], user_id: int) -> int:
        """
        Bulk insert using SQLAlchemy Core for maximum throughput.
        Each comment gets a snowflake ID at application layer — no insert hot-spot.
        """
        rows = [
            {
                "comment_id": snowflake.next_id(),
                "document_id": document_id,
                "user_id": user_id,
                "content": c["content"],
            }
            for c in comments
        ]
        self.db.execute(CommentLog.__table__.insert(), rows)
        self.db.flush()
        return len(rows)

    def list_comments(self, document_id: int, page: int = 1, page_size: int = 50) -> dict:
        """Paginated comment list — append-only, no UPDATE needed."""
        query = self.db.query(CommentLog).filter(
            CommentLog.document_id == document_id
        ).order_by(CommentLog.created_at.desc())

        total = query.count()
        rows = query.offset((page - 1) * page_size).limit(page_size).all()

        return {
            "items": [
                {
                    "comment_id": c.comment_id,
                    "document_id": c.document_id,
                    "user_id": c.user_id,
                    "content": c.content,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                }
                for c in rows
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
