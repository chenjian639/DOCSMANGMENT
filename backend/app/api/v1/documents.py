from fastapi import APIRouter, Depends, UploadFile, File, Form, Request
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.core.transaction import get_transactional_db
from app.schemas.document import DocumentCreate, DocumentUpdate, DocumentListParams
from app.services.document_service import DocumentService
from app.api.deps import get_current_user, get_optional_user
from app.models.user import User
from app.core.exceptions import NotFoundException

router = APIRouter()


@router.get("", summary="文书列表（支持分页、搜索、排序）")
def list_documents(
    title: Optional[str] = None,
    author: Optional[str] = None,
    collection_id: Optional[int] = None,
    category_id: Optional[int] = None,
    sort_by: str = "create_time",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 20,
    cursor: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = DocumentService(db)
    result = service.list_documents(
        title=title, author=author,
        collection_id=collection_id, category_id=category_id,
        sort_by=sort_by, sort_order=sort_order,
        page=page, page_size=page_size, cursor=cursor,
    )
    return {"data": result["items"], "meta": {
        "total": result["total"],
        "page": result["page"],
        "page_size": result["page_size"],
        "next_cursor": result["next_cursor"],
    }}


@router.get("/{document_id}", summary="文书详情")
def get_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = DocumentService(db)
    doc = service.get_document(document_id)
    if not doc:
        raise NotFoundException("文书")

    authors = [{"author_id": a.author_id, "author_name": a.author_name, "position": a.position} for a in doc.authors]
    images = [{"image_id": i.image_id, "image_url": i.image_url, "image_desc": i.image_desc} for i in doc.images]
    annotations = [{"note_id": n.note_id, "note_content": n.note_content, "user_id": n.user_id, "created_at": n.created_at.isoformat() if n.created_at else None} for n in doc.annotations]

    return {
        "data": {
            "document_id": doc.document_id,
            "collection_id": doc.collection_id,
            "title": doc.title,
            "content": doc.content,
            "create_date": str(doc.create_date) if doc.create_date else None,
            "create_time": doc.create_time.isoformat() if doc.create_time else None,
            "status": doc.status,
            "version": doc.version,
            "collection_name": doc.collection.collection_name if doc.collection else None,
            "category_name": doc.category.category_name if doc.category else None,
            "source_name": doc.source.source_name if doc.source else None,
            "org_name": doc.organization.org_name if doc.organization else None,
            "authors": authors,
            "images": images,
            "annotations": annotations,
        }
    }


@router.post("", summary="新增文书")
def create_document(
    data: DocumentCreate,
    db: Session = Depends(get_transactional_db),
    current_user: User = Depends(get_current_user),
):
    service = DocumentService(db)
    doc_id = service.create_document(data.model_dump(), user_id=current_user.user_id)
    return {"data": {"document_id": doc_id}, "meta": None}


@router.put("/{document_id}", summary="修改文书（需传 version 做乐观锁校验）")
def update_document(
    document_id: int,
    data: DocumentUpdate,
    db: Session = Depends(get_transactional_db),
    current_user: User = Depends(get_current_user),
):
    service = DocumentService(db)
    service.update_document(document_id, data.model_dump(exclude_none=True), user_id=current_user.user_id, version=data.version)
    return {"data": {"document_id": document_id}}


@router.delete("/{document_id}", summary="删除文书（逻辑删除）")
def delete_document(
    document_id: int,
    db: Session = Depends(get_transactional_db),
    current_user: User = Depends(get_current_user),
):
    service = DocumentService(db)
    service.delete_document(document_id, user_id=current_user.user_id)
    return {"data": {"document_id": document_id}}


@router.post("/with-image", summary="新增文书（含图片上传）")
async def create_document_with_image(
    title: str = Form(...),
    content: Optional[str] = Form(None),
    create_date: Optional[str] = Form(None),
    collection_id: int = Form(...),
    source_id: Optional[int] = Form(None),
    category_id: Optional[int] = Form(None),
    org_id: Optional[int] = Form(None),
    image_file: Optional[UploadFile] = File(None),
    image_desc: Optional[str] = Form(None),
    db: Session = Depends(get_transactional_db),
    current_user: User = Depends(get_current_user),
):
    import os
    import time
    from app.config import get_settings

    settings = get_settings()

    service = DocumentService(db)
    data = {
        "title": title,
        "content": content,
        "collection_id": collection_id,
        "source_id": source_id,
        "category_id": category_id,
        "org_id": org_id,
    }
    if create_date:
        from datetime import date
        try:
            data["create_date"] = date.fromisoformat(create_date)
        except Exception:
            pass

    doc_id = service.create_document(data, user_id=current_user.user_id)

    if image_file and image_file.filename:
        upload_dir = os.path.join(os.getcwd(), settings.upload_dir)
        os.makedirs(upload_dir, exist_ok=True)
        safe_name = f"{int(time.time())}_{image_file.filename}"
        dest = os.path.join(upload_dir, safe_name)
        content_bytes = await image_file.read()
        with open(dest, "wb") as f:
            f.write(content_bytes)
        image_url = f"/static/uploads/{safe_name}"

        from app.models.image import Image
        img = Image(document_id=doc_id, image_url=image_url, image_desc=image_desc or "")
        db.add(img)

    return {"data": {"document_id": doc_id}}
