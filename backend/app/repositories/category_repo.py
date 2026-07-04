from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.category import Category
from app.models.document import Document


class CategoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> List[dict]:
        rows = (
            self.db.query(
                Category.category_id,
                Category.category_name,
                Category.category_code,
                Category.create_time,
                func.count(Document.document_id).label("doc_count"),
            )
            .outerjoin(Document, Category.category_id == Document.category_id)
            .group_by(Category.category_id)
            .order_by(func.count(Document.document_id).desc())
            .all()
        )
        return [
            {
                "category_id": r.category_id,
                "category_name": r.category_name,
                "category_code": r.category_code,
                "create_time": r.create_time,
                "doc_count": r.doc_count,
            }
            for r in rows
        ]

    def get_by_id(self, category_id: int) -> Optional[Category]:
        return self.db.query(Category).filter(Category.category_id == category_id).first()

    def get_by_name(self, name: str) -> Optional[Category]:
        return self.db.query(Category).filter(Category.category_name == name).first()

    def create(self, name: str, code: Optional[str] = None) -> int:
        cat = Category(category_name=name, category_code=code)
        self.db.add(cat)
        self.db.flush()
        return cat.category_id

    def ensure(self, name: str) -> int:
        existing = self.get_by_name(name)
        if existing:
            return existing.category_id
        return self.create(name)
