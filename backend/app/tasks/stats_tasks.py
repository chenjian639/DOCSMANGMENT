"""
Celery periodic task: compute stats snapshot every hour and store in stats_snapshot table.
"""
from app.tasks import celery_app
import json


@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    sender.add_periodic_task(3600.0, compute_stats_snapshot.s(), name="compute-stats-every-hour")


@celery_app.task(bind=True, max_retries=2, default_retry_delay=300)
def compute_stats_snapshot(self):
    """Compute overview stats and persist as snapshot for fast reads."""
    from app.database import SessionLocal
    from app.services.stats_service import StatsService
    from app.models.stats_snapshot import StatsSnapshot
    from app.core.snowflake import snowflake
    from app.core.cache import cache_set, cache_delete

    db = SessionLocal()
    try:
        service = StatsService(db)
        overview = service._compute_overview()

        snap = StatsSnapshot(
            snapshot_id=snowflake.next_id(),
            snapshot_type="overview",
            snapshot_data=json.dumps(overview, default=str, ensure_ascii=False),
        )
        db.add(snap)
        db.commit()

        # Refresh Redis cache
        cache_key = "stats:overview"
        cache_delete(cache_key)
        cache_set(cache_key, json.dumps(overview, default=str, ensure_ascii=False), ttl=3600)

    except Exception as exc:
        db.rollback()
        raise self.retry(exc=exc)
    finally:
        db.close()
