from app.tasks import celery_app
from app.database import SessionLocal
from app.services.bulk_import_service import BulkImportService


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def async_bulk_import(self, file_path: str, imported_by: str = None, imported_userid: int = None):
    db = SessionLocal()
    try:
        service = BulkImportService(db)
        result = service.import_from_file(file_path, file_path, imported_by, imported_userid)
        return result
    except Exception as exc:
        raise self.retry(exc=exc)
    finally:
        db.close()
