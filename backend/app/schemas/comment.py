from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)


class CommentBatchCreate(BaseModel):
    comments: List[CommentCreate] = Field(..., min_length=1, max_length=500)


class CommentResponse(BaseModel):
    comment_id: int
    document_id: int
    user_id: Optional[int] = None
    content: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
