from celery import Celery
from app.config import settings
from app.database import SessionLocal
from app.utils.workflow import run_asset_scan_workflow

celery_app = Celery(
    "deface_guard_tasks",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

# Standard celery configuration overrides
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

@celery_app.task(name="app.worker.scan_asset_task")
def scan_asset_task(asset_id: int) -> dict:
    """Celery background task wrapper that executes the security and defacement scanner."""
    db = SessionLocal()
    try:
        print(f"[Worker] Starting background security scan for Asset ID: {asset_id}")
        result = run_asset_scan_workflow(db, asset_id)
        print(f"[Worker] Scan result for Asset ID {asset_id}: {result}")
        return result
    except Exception as e:
        print(f"[Worker] Scan task failed for Asset ID {asset_id}: {e}")
        return {"success": False, "error": str(e)}
    finally:
        db.close()
