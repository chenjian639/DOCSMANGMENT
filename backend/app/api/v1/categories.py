from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse
from app.repositories.category_repo import CategoryRepository
from app.api.deps import get_current_user
from app.models.user import User
from app.core.exceptions import NotFoundException

router = APIRouter()


@router.get("", summary="类别列表（含文书数量）")
def list_categories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = CategoryRepository(db)
    cats = repo.get_all()
    return {"data": cats}


@router.post("", summary="新建类别")
def create_category(data: CategoryCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = CategoryRepository(db)
    cat_id = repo.create(data.category_name, data.category_code)
    db.commit()
    return {"data": {"category_id": cat_id}}


@router.get("/{category_id}", summary="类别详情")
def get_category(category_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = CategoryRepository(db)
    cat = repo.get_by_id(category_id)
    if not cat:
        raise NotFoundException("类别")
    return {"data": {"category_id": cat.category_id, "category_name": cat.category_name, "category_code": cat.category_code, "create_time": cat.create_time}}
