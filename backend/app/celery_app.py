"""
Production path: analysis runs execute as Celery tasks against Redis, so the
API request returns immediately and the frontend polls run status. The demo
/ solo-dev path (see routers/analysis.py) calls services.orchestrator
synchronously so the whole flow works with zero background-worker
dependency — this module wires the same orchestrator into Celery for the
scaled-out deployment described in the frozen architecture (section 4).
"""
from celery import Celery

from .config import settings
from .database import SessionLocal
from . import models
from .services import orchestrator

celery_app = Celery("sih26183", broker=settings.database_url.replace("sqlite:///", "redis://"))
celery_app.conf.update(task_serializer="json", result_serializer="json", accept_content=["json"])


@celery_app.task(name="run_analysis_task", bind=True, max_retries=3)
def run_analysis_task(self, run_id: str, wallet_id: str):
    db = SessionLocal()
    try:
        run = db.get(models.AnalysisRun, run_id)
        wallet = db.get(models.Wallet, wallet_id)
        if not run or not wallet:
            return {"error": "run or wallet not found"}
        orchestrator.run_analysis(db, run, wallet)
        return {"status": "COMPLETED", "run_id": run_id}
    except Exception as exc:  # noqa: BLE001
        run = db.get(models.AnalysisRun, run_id)
        if run:
            run.status = models.RunStatus.FAILED
            run.result_summary = {"error": str(exc)}
            db.commit()
        raise self.retry(exc=exc, countdown=5)
    finally:
        db.close()
