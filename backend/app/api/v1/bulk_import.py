import os
import tempfile
from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.bulk_import_service import BulkImportService
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()


@router.post("", summary="批量导入文书（支持 xlsx/csv/json）")
async def bulk_import(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suffix = os.path.splitext(file.filename)[1] if file.filename else ".tmp"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    content = await file.read()
    tmp.write(content)
    tmp.close()

    service = BulkImportService(db)
    result = service.import_from_file(
        tmp.name,
        file.filename or "unknown",
        imported_by=current_user.username,
        imported_userid=current_user.user_id,
    )

    try:
        os.unlink(tmp.name)
    except Exception:
        pass

    return {"data": result}
