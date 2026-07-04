from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class AnnotationCreate(BaseModel):
    note_content: str = Field(..., min_length=1)
    user_id: Optional[int] = None


class AnnotationUpdate(BaseModel):
    note_content: Optional[str] = Field(None, min_length=1)


class AnnotationResponse(BaseModel):
    note_id: int
    document_id: int
    note_content: Optional[str] = None
    user_id: Optional[int] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
