from sqlalchemy import Column, Integer, String, DateTime, func
from app.database import Base


class Household(Base):
    __tablename__ = "household"

    household_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    surname = Column(String(20), nullable=True)
    region = Column(String(100), nullable=True)
    create_time = Column(DateTime, server_default=func.now())

    def __repr__(self):
        return f"<Household(id={self.household_id}, name={self.name})>"
