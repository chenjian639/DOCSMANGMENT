from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime,
    ForeignKey, SmallInteger, func, Index,
)
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import relationship
from app.database import Base


class Document(Base):
    __tablename__ = "document"

    document_id = Column(Integer, primary_key=True, autoincrement=True)
    collection_id = Column(Integer, ForeignKey("collection.collection_id"), nullable=False)
    title = Column(String(255), nullable=True)
    content = Column(MEDIUMTEXT, nullable=True)
    create_date = Column(Date, nullable=True)
    source_id = Column(Integer, ForeignKey("source.source_id"), nullable=True)
    category_id = Column(Integer, ForeignKey("category.category_id"), nullable=True)
    org_id = Column(Integer, ForeignKey("organization.org_id"), nullable=True)
    household_id = Column(Integer, ForeignKey("household.household_id"), nullable=True)
    create_time = Column(DateTime, nullable=True, server_default=func.now())
    status = Column(SmallInteger, default=1)
    version = Column(Integer, default=0, nullable=False)

    collection = relationship("Collection", backref="documents", lazy="joined")
    source = relationship("Source", backref="documents", lazy="joined")
    category = relationship("Category", backref="documents", lazy="joined")
    organization = relationship("Organization", backref="documents", lazy="joined")
    authors = relationship("Author", backref="document", lazy="selectin")
    images = relationship("Image", backref="document", lazy="selectin")
    annotations = relationship("Annotation", backref="document", lazy="selectin")

    __table_args__ = (
        Index("idx_document_status_time", "status", "create_time"),
        Index("idx_document_collection", "collection_id", "status"),
        Index("idx_document_category", "category_id", "status"),
        Index("idx_document_org", "org_id", "status"),
    )

    def __repr__(self):
        return f"<Document(id={self.document_id}, title={self.title[:30] if self.title else ''})>"
