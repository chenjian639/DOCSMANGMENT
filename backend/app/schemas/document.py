from pydantic import BaseModel, Field
from typing import Optional
from datetime import date, datetime


class DocumentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    content: Optional[str] = None
    create_date: Optional[date] = None
    collection_id: int
    source_id: Optional[int] = None
    category_id: Optional[int] = None
    org_id: Optional[int] = None


class DocumentUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    content: Optional[str] = None
    create_date: Optional[date] = None
    collection_id: Optional[int] = None
    source_id: Optional[int] = None
    category_id: Optional[int] = None
    org_id: Optional[int] = None
    version: int = Field(..., ge=0, description="乐观锁版本号，必须与当前版本一致")


class DocumentResponse(BaseModel):
    document_id: int
    collection_id: int
    title: str
    content: Optional[str] = None
    create_date: Optional[date] = None
    source_id: Optional[int] = None
    category_id: Optional[int] = None
    org_id: Optional[int] = None
    create_time: Optional[datetime] = None
    status: int = 1
    version: int = 0

    collection_name: Optional[str] = None
    category_name: Optional[str] = None
    source_name: Optional[str] = None
    org_name: Optional[str] = None
    authors: Optional[str] = None

    class Config:
        from_attributes = True


class DocumentListParams(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    author: Optional[str] = Field(None, max_length=100)
    collection_id: Optional[int] = None
    category_id: Optional[int] = None
    sort_by: str = Field(default="create_time", pattern=r"^(create_time|title)$")
    sort_order: str = Field(default="desc", pattern=r"^(asc|desc)$")
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    cursor: Optional[str] = None
