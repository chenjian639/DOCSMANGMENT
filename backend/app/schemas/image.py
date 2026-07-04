from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ImageCreate(BaseModel):
    image_url: str = Field(..., max_length=500)
    image_desc: Optional[str] = None


class ImageResponse(BaseModel):
    image_id: int
    document_id: int
    image_url: Optional[str] = None
    image_desc: Optional[str] = None
    upload_time: Optional[datetime] = None

    class Config:
        from_attributes = True
