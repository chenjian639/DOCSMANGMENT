from typing import Optional, List, Tuple
from datetime import date
from sqlalchemy.orm import Session
from app.repositories.document_repo import DocumentRepository
from app.repositories.collection_repo import CollectionRepository
from app.repositories.category_repo import CategoryRepository
from app.repositories.source_repo import SourceRepository
from app.repositories.organization_repo import OrganizationRepository
from app.repositories.author_repo import AuthorRepository
from app.models.document import Document
from app.core.exceptions import NotFoundException
from app.core.cache import cache_delete


class DocumentService:
    def __init__(self, db: Session):
        self.db = db
        self.doc_repo = DocumentRepository(db)
        self.col_repo = CollectionRepository(db)
        self.cat_repo = CategoryRepository(db)
        self.src_repo = SourceRepository(db)
        self.org_repo = OrganizationRepository(db)
        self.author_repo = AuthorRepository(db)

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
    ) -> dict:
        rows, total = self.doc_repo.list_documents(
            title=title, author=author,
            collection_id=collection_id, category_id=category_id,
            sort_by=sort_by, sort_order=sort_order,
            page=page, page_size=page_size, cursor=cursor,
        )

        items = []
        for r in rows:
            items.append({
                "document_id": r.document_id,
                "collection_id": r.collection_id,
                "title": r.title,
                "content": r.content[:200] + "..." if r.content and len(r.content) > 200 else r.content,
                "create_date": str(r.create_date) if r.create_date else None,
                "create_time": r.create_time.isoformat() if r.create_time else None,
                "collection_name": r.collection_name or "未分类",
                "category_name": r.category_name or "其他",
                "source_name": r.source_name or "未知",
                "org_name": r.org_name or "",
                "authors": r.authors or "",
                "status": r.status,
                "version": getattr(r, 'version', 0),
            })

        # Composite cursor: create_time|document_id for stable keyset pagination
        next_cursor = None
        if items and len(items) == page_size:
            last = rows[-1]
            if last.create_time:
                next_cursor = f"{last.create_time.isoformat()}|{last.document_id}"

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "next_cursor": next_cursor,
        }

    def get_document(self, document_id: int) -> Optional[Document]:
        doc = self.doc_repo.get_by_id(document_id)
        if not doc or doc.status != 1:
            raise NotFoundException("文书")
        return doc

    def create_document(self, data: dict, user_id: Optional[int] = None) -> int:
        if "create_date" not in data or data["create_date"] is None:
            data["create_date"] = date.today()
        doc_id = self.doc_repo.create(data)

        if user_id:
            from app.models.operation_log import OperationLog
            log = OperationLog(
                document_id=doc_id,
                user_id=user_id,
                operation_type="ADD",
                operation_desc="新增文书",
                title=data.get("title", ""),
            )
            self.db.add(log)
            self.db.flush()

        _invalidate_doc_cache(doc_id)
        return doc_id

    def update_document(self, document_id: int, data: dict, user_id: Optional[int] = None, version: int = 0) -> Document:
        doc = self.doc_repo.update(document_id, data, expected_version=version)
        if not doc:
            raise NotFoundException("文书")

        if user_id:
            from app.models.operation_log import OperationLog
            log = OperationLog(
                document_id=document_id,
                user_id=user_id,
                operation_type="UPDATE",
                operation_desc="修改文书",
                title=data.get("title", ""),
            )
            self.db.add(log)
            self.db.flush()

        _invalidate_doc_cache(document_id)
        return doc

    def delete_document(self, document_id: int, user_id: Optional[int] = None) -> None:
        doc = self.doc_repo.get_by_id(document_id)
        if not doc:
            raise NotFoundException("文书")

        title = doc.title

        if user_id:
            from app.models.operation_log import OperationLog
            log = OperationLog(
                document_id=document_id,
                user_id=user_id,
                operation_type="DELETE",
                operation_desc=f"删除文书: {title}",
                title=title,
            )
            self.db.add(log)

        self.doc_repo.soft_delete(document_id)
        _invalidate_doc_cache(document_id)

    def get_stats(self) -> dict:
        return self.doc_repo.get_stats()

    def ensure_collection(self, name: str) -> int:
        return self.col_repo.ensure(name)

    def ensure_category(self, name: str) -> int:
        return self.cat_repo.ensure(name)

    def ensure_source(self, name: str) -> int:
        return self.src_repo.ensure(name)

    def ensure_org(self, name: str, address: Optional[str] = None, phone: Optional[str] = None) -> int:
        return self.org_repo.ensure(name, address, phone)


def _invalidate_doc_cache(doc_id: int) -> None:
    """Clear document and stats caches after mutation."""
    cache_delete(f"doc:detail:{doc_id}")
    cache_delete(f"doc:list:*")
    cache_delete("stats:overview")
