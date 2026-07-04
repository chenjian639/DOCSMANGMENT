import os
import time
from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.schemas.image import ImageCreate, ImageResponse
from app.api.deps import get_current_user
from app.models.user import User
from app.models.image import Image
from app.core.exceptions import NotFoundException
from app.config import get_settings

router = APIRouter()


@router.get("", summary="获取文书的图片列表")
def list_images(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    images = db.query(Image).filter(Image.document_id == document_id).order_by(Image.upload_time.desc()).all()
    return {"data": [ImageResponse(image_id=i.image_id, document_id=i.document_id, image_url=i.image_url, image_desc=i.image_desc, upload_time=i.upload_time).model_dump() for i in images]}


@router.post("/upload", summary="上传图片")
async def upload_image(
    document_id: int,
    file: UploadFile = File(...),
    image_desc: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    settings = get_settings()
    upload_dir = os.path.join(os.getcwd(), settings.upload_dir)
    os.makedirs(upload_dir, exist_ok=True)

    safe_name = f"{int(time.time())}_{file.filename}"
    dest = os.path.join(upload_dir, safe_name)
    content = await file.read()
    with open(dest, "wb") as f:
        f.write(content)

    image_url = f"/static/uploads/{safe_name}"
    image = Image(document_id=document_id, image_url=image_url, image_desc=image_desc or "")
    db.add(image)
    db.commit()
    db.refresh(image)

    return {"data": ImageResponse(image_id=image.image_id, document_id=image.document_id, image_url=image.image_url, image_desc=image.image_desc, upload_time=image.upload_time).model_dump()}


@router.delete("/{image_id}", summary="删除图片")
def delete_image(document_id: int, image_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    image = db.query(Image).filter(Image.image_id == image_id, Image.document_id == document_id).first()
    if not image:
        raise NotFoundException("图片")

    # Delete file if exists
    if image.image_url:
        file_path = os.path.join(os.getcwd(), image.image_url.lstrip("/"))
        if os.path.exists(file_path):
            os.remove(file_path)

    db.delete(image)
    db.commit()
    return {"data": {"image_id": image_id}}
