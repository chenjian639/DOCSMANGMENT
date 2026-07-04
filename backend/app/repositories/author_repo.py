from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.author import Author


class AuthorRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_document(self, document_id: int) -> List[Author]:
        return self.db.query(Author).filter(Author.document_id == document_id).order_by(Author.author_name).all()

    def create(self, document_id: int, author_name: str, position: Optional[str] = None, remark: Optional[str] = None) -> Author:
        author = Author(document_id=document_id, author_name=author_name, position=position, remark=remark)
        self.db.add(author)
        self.db.flush()
        return author

    def update(self, author_id: int, data: dict) -> Optional[Author]:
        author = self.db.query(Author).filter(Author.author_id == author_id).first()
        if not author:
            return None
        for key, value in data.items():
            if hasattr(author, key):
                setattr(author, key, value)
        self.db.flush()
        return author

    def delete(self, author_id: int) -> bool:
        author = self.db.query(Author).filter(Author.author_id == author_id).first()
        if not author:
            return False
        self.db.delete(author)
        self.db.flush()
        return True

    def delete_by_document(self, document_id: int) -> None:
        self.db.query(Author).filter(Author.document_id == document_id).delete()
        self.db.flush()
