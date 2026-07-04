from sqlalchemy import Column, Integer, String, SmallInteger
from app.database import Base


class User(Base):
    __tablename__ = "user"

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    real_name = Column(String(50), nullable=False, default="")
    email = Column(String(100), nullable=True)
    role = Column(String(50), nullable=False, default="user")
    status = Column(SmallInteger, default=1)

    def __repr__(self):
        return f"<User(id={self.user_id}, name={self.username})>"
