from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.source import SourceCreate, SourceUpdate, SourceResponse
from app.repositories.source_repo import SourceRepository
from app.api.deps import get_current_user
from app.models.user import User
from app.core.exceptions import NotFoundException

router = APIRouter()


@router.get("", summary="来源列表")
def list_sources(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = SourceRepository(db)
    sources = repo.get_all()
    return {"data": [SourceResponse(source_id=s.source_id, source_name=s.source_name, source_desc=s.source_desc).model_dump() for s in sources]}


@router.post("", summary="新建来源")
def create_source(data: SourceCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = SourceRepository(db)
    src_id = repo.create(data.source_name, data.source_desc)
    db.commit()
    return {"data": {"source_id": src_id}}
