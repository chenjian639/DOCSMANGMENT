"""
Transactional database session dependency.

Replaces manual db.commit() in route handlers with automatic
commit-on-success / rollback-on-exception behavior.
"""
from app.database import SessionLocal


def get_transactional_db():
    """FastAPI dependency that commits on success, rolls back on exception."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
