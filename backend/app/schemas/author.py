from pydantic import BaseModel, Field
from typing import Optional


class AuthorCreate(BaseModel):
    author_name: str = Field(..., min_length=1, max_length=100)
    position: Optional[str] = Field(None, max_length=100)
    remark: Optional[str] = None


class AuthorResponse(BaseModel):
    author_id: int
    document_id: int
    author_name: str
    position: Optional[str] = None
    remark: Optional[str] = None

    class Config:
        from_attributes = True
