from sqlalchemy import Column, Integer, String, Text
from app.database import Base


class Organization(Base):
    __tablename__ = "organization"

    org_id = Column(Integer, primary_key=True, autoincrement=True)
    org_name = Column(String(100), nullable=False)
    contact = Column(String(50), nullable=True)
    phone = Column(String(20), nullable=True)

    def __repr__(self):
        return f"<Organization(id={self.org_id}, name={self.org_name})>"
