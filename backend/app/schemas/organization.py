from pydantic import BaseModel, Field
from typing import Optional


class OrganizationCreate(BaseModel):
    org_name: str = Field(..., min_length=1, max_length=200)
    contact: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)


class OrganizationUpdate(BaseModel):
    org_name: Optional[str] = Field(None, min_length=1, max_length=200)
    contact: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)


class OrganizationResponse(BaseModel):
    org_id: int
    org_name: str
    contact: Optional[str] = None
    phone: Optional[str] = None

    class Config:
        from_attributes = True
