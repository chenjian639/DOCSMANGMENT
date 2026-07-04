from sqlalchemy import Column, Integer, String, Text, ForeignKey
from app.database import Base


class Author(Base):
    __tablename__ = "author"

    author_id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("document.document_id"), nullable=False)
    author_name = Column(String(100), nullable=False)
    position = Column(String(100), nullable=True)
    remark = Column(Text, nullable=True)

    def __repr__(self):
        return f"<Author(id={self.author_id}, name={self.author_name})>"
