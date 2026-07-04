from fastapi import APIRouter, Depends
from typing import Optional
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.stats_service import StatsService
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()


@router.get("/overview", summary="统计概览（总数、收藏分布、类别分布）")
def get_overview(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = StatsService(db)
    data = service.get_overview()
    return {"data": data}


@router.get("/trend", summary="时间趋势（按月统计新增文书数）")
def get_trend(
    collection_id: Optional[int] = None,
    category_id: Optional[int] = None,
    months: int = 12,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = StatsService(db)
    data = service.get_trend(collection_id=collection_id, category_id=category_id, months=months)
    return {"data": data}
