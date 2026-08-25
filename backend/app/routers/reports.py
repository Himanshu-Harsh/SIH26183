from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..security import get_current_user
from ..services import report_generator
from .audit import log_event

router = APIRouter(prefix="/api/v1/cases/{case_id}/analysis/{run_id}/report", tags=["reports"])


@router.get("")
def get_report(case_id: str, run_id: str, request: Request, db: Session = Depends(get_db),
               user: models.User = Depends(get_current_user)):
    run = db.get(models.AnalysisRun, run_id)
    if not run or run.case_id != case_id:
        raise HTTPException(404, "Analysis run not found")
    case = db.get(models.Case, case_id)

    candidates = [
        {"rank": c.rank, "entity_name": c.entity_id, "entity_type": "entity",
         "confidence": c.confidence, "confidence_band": c.confidence_band,
         "direct_deposit_flag": c.direct_deposit_flag}
        for c in db.query(models.AttributionCandidate).filter_by(analysis_run_id=run_id).order_by(
            models.AttributionCandidate.rank).all()
    ]
    # resolve entity display names
    from ..services.adapters.fixture_adapter import known_labels
    label_lookup = {l["address"].lower(): l for l in known_labels()}
    for c in candidates:
        lbl = label_lookup.get(c["entity_name"])
        if lbl:
            c["entity_name"] = lbl["name"]
            c["entity_type"] = lbl["entity_type"]

    evidence = [
        {"evidence_type": e.evidence_type, "source_type": e.source_type,
         "description": e.description, "confidence": e.confidence}
        for e in db.query(models.Evidence).filter_by(analysis_run_id=run_id).all()
    ]
    risk_row = db.query(models.RiskAssessment).filter_by(analysis_run_id=run_id).first()
    risk = {"score": risk_row.score, "severity": risk_row.severity, "factors": risk_row.factors_json} \
        if risk_row else {"score": 0, "severity": "Low", "factors": {}}

    typologies = [
        {"rule_id": t.rule_id, "pattern_name": t.pattern_name, "explanation": t.explanation, "confidence": t.confidence}
        for t in db.query(models.TypologyFinding).filter_by(analysis_run_id=run_id).all()
    ]

    path = report_generator.generate_report(case, run, candidates, evidence, risk, typologies)
    log_event(db, user.id, "REPORT_GENERATED", "analysis_run", run.id, request)
    return FileResponse(path, media_type="application/pdf",
                         filename=f"{case.case_number}_investigation_report.pdf")
