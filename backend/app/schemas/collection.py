from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CollectionCreate(BaseModel):
    collection_name: str = Field(..., min_length=1, max_length=100)


class CollectionUpdate(BaseModel):
    collection_name: Optional[str] = Field(None, min_length=1, max_length=100)


class CollectionResponse(BaseModel):
    collection_id: int
    collection_name: str
    create_time: Optional[datetime] = None
    doc_count: int = 0

    class Config:
        from_attributes = True
