from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.document import Document
from app.models.collection import Collection
from app.models.category import Category
from app.models.stats_snapshot import StatsSnapshot
from app.core.cache import cache_get, cache_set, NULL_MARKER
from datetime import datetime, timedelta
import json


class StatsService:
    def __init__(self, db: Session):
        self.db = db

    def get_overview(self) -> dict:
        """Try snapshot first (≤1h old), fall back to live query."""
        cache_key = "stats:overview"
        cached = cache_get(cache_key)
        if cached is not None and cached != NULL_MARKER:
            return json.loads(cached)

        # Try DB snapshot table
        recent = (
            self.db.query(StatsSnapshot)
            .filter(
                StatsSnapshot.snapshot_type == "overview",
                StatsSnapshot.computed_at >= datetime.now() - timedelta(hours=1),
            )
            .order_by(StatsSnapshot.computed_at.desc())
            .first()
        )
        if recent:
            data = json.loads(recent.snapshot_data)
            cache_set(cache_key, json.dumps(data, default=str), ttl=300)
            return data

        # Live query
        data = self._compute_overview()
        cache_set(cache_key, json.dumps(data, default=str), ttl=300)
        return data

    def _compute_overview(self) -> dict:
        total = self.db.query(func.count(Document.document_id)).filter(Document.status == 1).scalar() or 0

        collection_stats = (
            self.db.query(
                Collection.collection_id,
                Collection.collection_name,
                func.count(Document.document_id).label("cnt"),
            )
            .outerjoin(Document, Collection.collection_id == Document.collection_id)
            .group_by(Collection.collection_id)
            .order_by(func.count(Document.document_id).desc())
            .all()
        )

        category_stats = (
            self.db.query(
                Category.category_id,
                Category.category_name,
                func.count(Document.document_id).label("cnt"),
            )
            .outerjoin(Document, Category.category_id == Document.category_id)
            .group_by(Category.category_id)
            .order_by(func.count(Document.document_id).desc())
            .all()
        )

        return {
            "total_documents": total,
            "collections": [
                {"id": c.collection_id, "name": c.collection_name, "count": c.cnt}
                for c in collection_stats
            ],
            "categories": [
                {"id": c.category_id, "name": c.category_name, "count": c.cnt}
                for c in category_stats
            ],
        }

    def get_trend(self, collection_id: Optional[int] = None, category_id: Optional[int] = None, months: int = 12) -> dict:
        from dateutil.relativedelta import relativedelta
        start_date = datetime.now() - relativedelta(months=months)

        query = self.db.query(
            func.date_format(Document.create_time, "%Y-%m").label("ym"),
            func.count(Document.document_id).label("cnt"),
        ).filter(Document.status == 1, Document.create_time >= start_date)

        if collection_id:
            query = query.filter(Document.collection_id == collection_id)
        if category_id:
            query = query.filter(Document.category_id == category_id)

        rows = query.group_by("ym").order_by("ym").all()

        return {
            "labels": [r.ym for r in rows],
            "data": [r.cnt for r in rows],
        }
