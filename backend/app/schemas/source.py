from pydantic import BaseModel, Field
from typing import Optional


class SourceCreate(BaseModel):
    source_name: str = Field(..., min_length=1, max_length=100)
    source_desc: Optional[str] = None


class SourceUpdate(BaseModel):
    source_name: Optional[str] = Field(None, min_length=1, max_length=100)
    source_desc: Optional[str] = None


class SourceResponse(BaseModel):
    source_id: int
    source_name: str
    source_desc: Optional[str] = None

    class Config:
        from_attributes = True
