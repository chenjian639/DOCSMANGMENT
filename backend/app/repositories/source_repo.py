from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.source import Source


class SourceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> List[Source]:
        return self.db.query(Source).order_by(Source.source_name).all()

    def get_by_id(self, source_id: int) -> Optional[Source]:
        return self.db.query(Source).filter(Source.source_id == source_id).first()

    def get_by_name(self, name: str) -> Optional[Source]:
        return self.db.query(Source).filter(Source.source_name == name).first()

    def create(self, name: str, desc: Optional[str] = None) -> int:
        src = Source(source_name=name, source_desc=desc)
        self.db.add(src)
        self.db.flush()
        return src.source_id

    def ensure(self, name: str) -> int:
        existing = self.get_by_name(name)
        if existing:
            return existing.source_id
        return self.create(name)
