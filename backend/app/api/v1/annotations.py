from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.transaction import get_transactional_db
from app.schemas.annotation import AnnotationCreate, AnnotationUpdate, AnnotationResponse
from app.api.deps import get_current_user
from app.models.user import User
from app.models.annotation import Annotation
from app.core.exceptions import NotFoundException

router = APIRouter()


@router.get("", summary="获取文书的注释列表")
def list_annotations(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    annotations = db.query(Annotation).filter(Annotation.document_id == document_id).order_by(Annotation.created_at.desc()).all()
    return {"data": [AnnotationResponse(note_id=a.note_id, document_id=a.document_id, note_content=a.note_content, user_id=a.user_id, created_at=a.created_at).model_dump() for a in annotations]}


@router.post("", summary="添加注释")
def create_annotation(document_id: int, data: AnnotationCreate, db: Session = Depends(get_transactional_db), current_user: User = Depends(get_current_user)):
    annotation = Annotation(document_id=document_id, note_content=data.note_content, user_id=data.user_id or current_user.user_id)
    db.add(annotation)
    db.flush()
    db.refresh(annotation)
    return {"data": AnnotationResponse(note_id=annotation.note_id, document_id=annotation.document_id, note_content=annotation.note_content, user_id=annotation.user_id, created_at=annotation.created_at).model_dump()}


@router.put("/{note_id}", summary="修改注释")
def update_annotation(document_id: int, note_id: int, data: AnnotationUpdate, db: Session = Depends(get_transactional_db), current_user: User = Depends(get_current_user)):
    annotation = db.query(Annotation).filter(Annotation.note_id == note_id, Annotation.document_id == document_id).first()
    if not annotation:
        raise NotFoundException("注释")
    if data.note_content is not None:
        annotation.note_content = data.note_content
    return {"data": {"note_id": note_id}}


@router.delete("/{note_id}", summary="删除注释")
def delete_annotation(document_id: int, note_id: int, db: Session = Depends(get_transactional_db), current_user: User = Depends(get_current_user)):
    annotation = db.query(Annotation).filter(Annotation.note_id == note_id, Annotation.document_id == document_id).first()
    if not annotation:
        raise NotFoundException("注释")
    db.delete(annotation)
    return {"data": {"note_id": note_id}}
