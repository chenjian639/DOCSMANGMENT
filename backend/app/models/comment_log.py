from sqlalchemy import Column, BigInteger, Integer, DateTime, ForeignKey, Index, func
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from app.database import Base


class CommentLog(Base):
    """
    Append-only comment log — no UPDATE, no DELETE, no auto-increment PK.
    Uses application-generated snowflake IDs to eliminate insert hot-spots.
    """
    __tablename__ = "comment_log"

    comment_id = Column(BigInteger, primary_key=True, autoincrement=False)
    document_id = Column(Integer, ForeignKey("document.document_id"), nullable=False, index=True)
    user_id = Column(Integer, nullable=True)
    content = Column(MEDIUMTEXT, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_comment_doc_time", "document_id", "created_at"),
    )

    def __repr__(self):
        return f"<CommentLog(id={self.comment_id}, doc={self.document_id})>"
