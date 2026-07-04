from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.collection import Collection
from app.models.document import Document


class CollectionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> List[dict]:
        rows = (
            self.db.query(
                Collection.collection_id,
                Collection.collection_name,
                Collection.create_time,
                func.count(Document.document_id).label("doc_count"),
            )
            .outerjoin(Document, Collection.collection_id == Document.collection_id)
            .group_by(Collection.collection_id)
            .order_by(func.count(Document.document_id).desc())
            .all()
        )
        return [
            {
                "collection_id": r.collection_id,
                "collection_name": r.collection_name,
                "create_time": r.create_time,
                "doc_count": r.doc_count,
            }
            for r in rows
        ]

    def get_by_id(self, collection_id: int) -> Optional[Collection]:
        return self.db.query(Collection).filter(Collection.collection_id == collection_id).first()

    def get_by_name(self, name: str) -> Optional[Collection]:
        return self.db.query(Collection).filter(Collection.collection_name == name).first()

    def create(self, name: str) -> int:
        col = Collection(collection_name=name)
        self.db.add(col)
        self.db.flush()
        return col.collection_id

    def ensure(self, name: str) -> int:
        existing = self.get_by_name(name)
        if existing:
            return existing.collection_id
        return self.create(name)
