from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.organization import OrganizationCreate, OrganizationUpdate, OrganizationResponse
from app.repositories.organization_repo import OrganizationRepository
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()


@router.get("", summary="机构列表")
def list_organizations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = OrganizationRepository(db)
    orgs = repo.get_all()
    return {"data": [OrganizationResponse(org_id=o.org_id, org_name=o.org_name, contact=o.contact, phone=o.phone).model_dump() for o in orgs]}


@router.post("", summary="新建机构")
def create_organization(data: OrganizationCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = OrganizationRepository(db)
    org_id = repo.create(data.org_name, data.phone, data.contact)
    db.commit()
    return {"data": {"org_id": org_id}}
