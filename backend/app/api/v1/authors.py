from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas.author import AuthorCreate, AuthorResponse
from app.repositories.author_repo import AuthorRepository
from app.api.deps import get_current_user
from app.models.user import User
from app.core.exceptions import NotFoundException

router = APIRouter()


@router.get("", summary="获取文书的所有作者")
def list_authors(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = AuthorRepository(db)
    authors = repo.get_by_document(document_id)
    return {"data": [AuthorResponse(author_id=a.author_id, document_id=a.document_id, author_name=a.author_name, position=a.position, remark=a.remark).model_dump() for a in authors]}


@router.post("", summary="添加作者")
def create_author(document_id: int, data: AuthorCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = AuthorRepository(db)
    author = repo.create(document_id, data.author_name, data.position, data.remark)
    db.commit()
    return {"data": AuthorResponse(author_id=author.author_id, document_id=author.document_id, author_name=author.author_name, position=author.position, remark=author.remark).model_dump()}


@router.delete("/{author_id}", summary="删除作者")
def delete_author(document_id: int, author_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = AuthorRepository(db)
    success = repo.delete(author_id)
    if not success:
        raise NotFoundException("作者")
    db.commit()
    return {"data": {"author_id": author_id}}
