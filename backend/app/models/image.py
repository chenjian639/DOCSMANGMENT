from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from app.database import Base


class Image(Base):
    __tablename__ = "image"

    image_id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("document.document_id"), nullable=False)
    image_url = Column(String(500), nullable=True)
    image_desc = Column(Text, nullable=True)
    upload_time = Column(DateTime, server_default=func.now())

    def __repr__(self):
        return f"<Image(id={self.image_id}, url={self.image_url})>"
