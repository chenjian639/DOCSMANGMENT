from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from app.database import Base


class OperationLog(Base):
    __tablename__ = "operation_log"

    log_id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("document.document_id"), nullable=True)
    user_id = Column(Integer, nullable=True)
    operation_type = Column(String(20), nullable=True)
    operation_time = Column(DateTime, server_default=func.now())
    operation_desc = Column(Text, nullable=True)
    title = Column(String(500), nullable=True)
    username = Column(String(50), nullable=True)

    def __repr__(self):
        return f"<OperationLog(id={self.log_id}, type={self.operation_type})>"
