from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.transaction import get_transactional_db
from app.schemas.comment import CommentCreate, CommentBatchCreate, CommentResponse
from app.services.comment_service import CommentService
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()


@router.get("/documents/{document_id}/comments", summary="获取文书评论列表")
def list_comments(
    document_id: int,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = CommentService(db)
    result = service.list_comments(document_id, page, page_size)
    return {"data": result["items"], "meta": {
        "total": result["total"],
        "page": result["page"],
        "page_size": result["page_size"],
    }}


@router.post("/documents/{document_id}/comments", summary="新增单条评论（雪花ID，无自增瓶颈）")
def create_comment(
    document_id: int,
    data: CommentCreate,
    db: Session = Depends(get_transactional_db),
    current_user: User = Depends(get_current_user),
):
    service = CommentService(db)
    comment = service.create_comment(document_id, data.content, current_user.user_id)
    return {"data": {"comment_id": comment.comment_id}}


@router.post("/documents/{document_id}/comments/batch", summary="批量新增评论（单次SQL插入，支持万级/秒）")
def batch_create_comments(
    document_id: int,
    data: CommentBatchCreate,
    db: Session = Depends(get_transactional_db),
    current_user: User = Depends(get_current_user),
):
    service = CommentService(db)
    count = service.batch_create_comments(
        document_id,
        [{"content": c.content} for c in data.comments],
        current_user.user_id,
    )
    return {"data": {"count": count}}
