from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.organization import Organization


class OrganizationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> List[Organization]:
        return self.db.query(Organization).order_by(Organization.org_name).all()

    def get_by_id(self, org_id: int) -> Optional[Organization]:
        return self.db.query(Organization).filter(Organization.org_id == org_id).first()

    def get_by_name(self, name: str) -> Optional[Organization]:
        return self.db.query(Organization).filter(Organization.org_name == name).first()

    def create(self, name: str, phone: Optional[str] = None, contact: Optional[str] = None) -> int:
        org = Organization(org_name=name, phone=phone, contact=contact)
        self.db.add(org)
        self.db.flush()
        return org.org_id

    def ensure(self, name: str, address: Optional[str] = None, phone: Optional[str] = None) -> int:
        existing = self.get_by_name(name)
        if existing:
            if phone:
                existing.phone = phone
            if address:
                existing.contact = address
            self.db.flush()
            return existing.org_id
        return self.create(name, phone=phone, contact=address)
