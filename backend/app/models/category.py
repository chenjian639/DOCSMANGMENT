from sqlalchemy import Column, Integer, String, DateTime, func
from app.database import Base


class Category(Base):
    __tablename__ = "category"

    category_id = Column(Integer, primary_key=True, autoincrement=True)
    category_name = Column(String(100), nullable=False)
    category_code = Column(String(50), nullable=True)
    create_time = Column(DateTime, server_default=func.now())

    def __repr__(self):
        return f"<Category(id={self.category_id}, name={self.category_name})>"
