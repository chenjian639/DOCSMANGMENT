from sqlalchemy import Column, Integer, String, DateTime, func
from app.database import Base


class Collection(Base):
    __tablename__ = "collection"

    collection_id = Column(Integer, primary_key=True, autoincrement=True)
    collection_name = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    create_time = Column(DateTime, server_default=func.now())

    def __repr__(self):
        return f"<Collection(id={self.collection_id}, name={self.collection_name})>"
