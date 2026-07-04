from typing import Optional, List, Tuple
from sqlalchemy import func, text
from sqlalchemy.orm import Session
from app.models.document import Document
from app.models.collection import Collection
from app.models.category import Category
from app.models.source import Source
from app.models.organization import Organization
from app.models.author import Author
from app.core.snowflake import snowflake
from app.core.exceptions import ConflictException


class DocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, document_id: int) -> Optional[Document]:
        return self.db.query(Document).filter(Document.document_id == document_id).first()

    def list_documents(
        self,
        title: Optional[str] = None,
        author: Optional[str] = None,
        collection_id: Optional[int] = None,
        category_id: Optional[int] = None,
        sort_by: str = "create_time",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
        cursor: Optional[str] = None,
    ) -> Tuple[List, int]:
        query = (
            self.db.query(
                Document.document_id,
                Document.collection_id,
                Document.title,
                Document.content,
                Document.create_date,
                Document.source_id,
                Document.category_id,
                Document.org_id,
                Document.create_time,
                Document.status,
                Document.version,
                Collection.collection_name,
                Category.category_name,
                Source.source_name,
                Organization.org_name,
                func.group_concat(func.distinct(Author.author_name)).label("authors"),
            )
            .outerjoin(Collection, Document.collection_id == Collection.collection_id)
            .outerjoin(Category, Document.category_id == Category.category_id)
            .outerjoin(Source, Document.source_id == Source.source_id)
            .outerjoin(Organization, Document.org_id == Organization.org_id)
            .outerjoin(Author, Document.document_id == Author.document_id)
            .filter(Document.status == 1)
        )

        if title:
            like_pattern = f"%{title}%"
            query = query.filter(
                Document.title.like(like_pattern) | Document.content.like(like_pattern)
            )
        if author:
            query = query.filter(Author.author_name.like(f"%{author}%"))
        if collection_id:
            query = query.filter(Document.collection_id == collection_id)
        if category_id:
            query = query.filter(Document.category_id == category_id)

        # Count total separately (no GROUP BY to avoid only_full_group_by)
        count_query = self.db.query(func.count(func.distinct(Document.document_id))).filter(Document.status == 1)
        if title:
            count_query = count_query.filter(
                Document.title.like(like_pattern) | Document.content.like(like_pattern)
            )
        if author:
            count_query = count_query.outerjoin(Author, Document.document_id == Author.document_id).filter(
                Author.author_name.like(f"%{author}%")
            )
        if collection_id:
            count_query = count_query.filter(Document.collection_id == collection_id)
        if category_id:
            count_query = count_query.filter(Document.category_id == category_id)
        total = count_query.scalar() or 0

        sort_column = Document.create_time if sort_by == "create_time" else Document.title
        order_func = sort_column.asc() if sort_order.lower() == "asc" else sort_column.desc()

        query = query.group_by(Document.document_id).order_by(order_func)

        # Keyset pagination with composite cursor (create_time|document_id)
        if cursor:
            rows = self._apply_cursor(query, cursor, sort_order, page_size)
        else:
            rows = query.limit(page_size).all()

        return rows, total

    def _apply_cursor(self, query, cursor: str, sort_order: str, page_size: int):
        """Apply composite keyset cursor (create_time|document_id) for stable pagination."""
        try:
            import datetime
            parts = cursor.split("|")
            cursor_dt = datetime.datetime.fromisoformat(parts[0])
            cursor_id = int(parts[1])

            if sort_order.lower() == "desc":
                query = query.having(
                    (Document.create_time < cursor_dt)
                    | ((Document.create_time == cursor_dt) & (Document.document_id < cursor_id))
                )
            else:
                query = query.having(
                    (Document.create_time > cursor_dt)
                    | ((Document.create_time == cursor_dt) & (Document.document_id > cursor_id))
                )
            return query.limit(page_size).all()
        except (ValueError, IndexError, TypeError):
            # Invalid cursor: return empty, do NOT fall back to OFFSET
            return []

    def create(self, data: dict) -> int:
        """Create document with snowflake ID."""
        if "document_id" not in data or data["document_id"] is None:
            data["document_id"] = snowflake.next_id()
        doc = Document(**data)
        self.db.add(doc)
        self.db.flush()
        return doc.document_id

    def update(self, document_id: int, data: dict, expected_version: int) -> Optional[Document]:
        """Update with optimistic locking — version must match."""
        doc = self.get_by_id(document_id)
        if not doc:
            return None
        if doc.version != expected_version:
            raise ConflictException(f"文书 {document_id} 已被他人修改，请刷新后重试")
        for key, value in data.items():
            if hasattr(doc, key) and key not in ("version", "document_id"):
                setattr(doc, key, value)
        doc.version += 1
        self.db.flush()
        return doc

    def soft_delete(self, document_id: int) -> bool:
        doc = self.get_by_id(document_id)
        if not doc:
            return False
        doc.status = 0
        self.db.flush()
        return True

    def get_stats(self) -> dict:
        total = self.db.query(func.count(Document.document_id)).filter(Document.status == 1).scalar() or 0

        collections = (
            self.db.query(
                Collection.collection_id,
                Collection.collection_name,
                func.count(Document.document_id).label("cnt"),
            )
            .outerjoin(Document, Collection.collection_id == Document.collection_id)
            .group_by(Collection.collection_id)
            .order_by(func.count(Document.document_id).desc())
            .all()
        )

        categories = (
            self.db.query(
                Category.category_id,
                Category.category_name,
                func.count(Document.document_id).label("cnt"),
            )
            .outerjoin(Document, Category.category_id == Document.category_id)
            .group_by(Category.category_id)
            .order_by(func.count(Document.document_id).desc())
            .all()
        )

        return {
            "total": total,
            "collections": [{"id": c.collection_id, "name": c.collection_name, "count": c.cnt} for c in collections],
            "categories": [{"id": c.category_id, "name": c.category_name, "count": c.cnt} for c in categories],
        }
