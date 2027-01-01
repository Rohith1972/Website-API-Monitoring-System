from app.core.database import SessionLocal
from app.models.incident import Incident
from app.models.monitor import Monitor
from app.services import ai_analysis_service
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.ai_tasks.run_incident_analysis")
def run_incident_analysis(incident_id: int) -> dict:
    with SessionLocal() as db:
        incident = db.get(Incident, incident_id)
        monitor = db.get(Monitor, incident.monitor_id) if incident else None
        if not incident or not monitor:
            return {"status": "SKIPPED"}
        analysis = ai_analysis_service.analyze_incident(db, incident, monitor)
        return {"analysis_id": analysis.id, "status": analysis.status}
