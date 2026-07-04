from sqlalchemy import Column, Integer, String, Text
from app.database import Base


class Source(Base):
    __tablename__ = "source"

    source_id = Column(Integer, primary_key=True, autoincrement=True)
    source_name = Column(String(100), nullable=False)
    source_desc = Column(Text, nullable=True)

    def __repr__(self):
        return f"<Source(id={self.source_id}, name={self.source_name})>"
