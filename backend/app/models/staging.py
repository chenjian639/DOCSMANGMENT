from sqlalchemy import Column, Integer, String, Text, Date, SmallInteger
from app.database import Base


class StagingDocument(Base):
    __tablename__ = "staging_documents"

    staging_id = Column(Integer, primary_key=True, autoincrement=True)
    collection_name = Column(String(100), nullable=True)
    title = Column(String(500), nullable=True)
    content = Column(Text, nullable=True)
    create_date = Column(Date, nullable=True)
    source_name = Column(String(100), nullable=True)
    category_name = Column(String(100), nullable=True)
    org_name = Column(String(200), nullable=True)
    authors = Column(String(500), nullable=True)
    imported = Column(SmallInteger, default=0)

    def __repr__(self):
        return f"<StagingDocument(id={self.staging_id}, title={self.title[:30] if self.title else ''})>"
