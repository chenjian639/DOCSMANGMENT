from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.collection import CollectionCreate, CollectionUpdate, CollectionResponse
from app.repositories.collection_repo import CollectionRepository
from app.api.deps import get_current_user
from app.models.user import User
from app.core.exceptions import NotFoundException

router = APIRouter()


@router.get("", summary="收藏列表（含文书数量）")
def list_collections(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = CollectionRepository(db)
    cols = repo.get_all()
    return {"data": cols}


@router.post("", summary="新建收藏")
def create_collection(data: CollectionCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = CollectionRepository(db)
    col_id = repo.create(data.collection_name)
    db.commit()
    return {"data": {"collection_id": col_id}}


@router.get("/{collection_id}", summary="收藏详情")
def get_collection(collection_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = CollectionRepository(db)
    col = repo.get_by_id(collection_id)
    if not col:
        raise NotFoundException("收藏")
    return {"data": CollectionResponse(collection_id=col.collection_id, collection_name=col.collection_name, create_time=col.create_time, doc_count=0).model_dump()}
