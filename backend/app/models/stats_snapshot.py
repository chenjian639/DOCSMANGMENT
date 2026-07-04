from sqlalchemy import Column, BigInteger, Integer, String, Text, DateTime, Index, func
from app.database import Base


class StatsSnapshot(Base):
    """
    Pre-computed statistics snapshots.
    Stored hourly by Celery beat; API reads latest snapshot instead of live COUNT(*).
    """
    __tablename__ = "stats_snapshot"

    snapshot_id = Column(BigInteger, primary_key=True, autoincrement=False)
    snapshot_type = Column(String(50), nullable=False)      # "overview" | "trend"
    collection_id = Column(Integer, nullable=True)
    category_id = Column(Integer, nullable=True)
    snapshot_data = Column(Text, nullable=False)             # JSON string
    computed_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_snapshot_type_time", "snapshot_type", "computed_at"),
    )

    def __repr__(self):
        return f"<StatsSnapshot(type={self.snapshot_type}, at={self.computed_at})>"
