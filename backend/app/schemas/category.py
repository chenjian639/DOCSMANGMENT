from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CategoryCreate(BaseModel):
    category_name: str = Field(..., min_length=1, max_length=100)
    category_code: Optional[str] = Field(None, max_length=50)


class CategoryUpdate(BaseModel):
    category_name: Optional[str] = Field(None, min_length=1, max_length=100)
    category_code: Optional[str] = Field(None, max_length=50)


class CategoryResponse(BaseModel):
    category_id: int
    category_name: str
    category_code: Optional[str] = None
    create_time: Optional[datetime] = None
    doc_count: int = 0

    class Config:
        from_attributes = True
