import random
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import get_current_user, require_roles
from .audit import log_event

router = APIRouter(prefix="/api/v1/cases", tags=["cases"])


@router.post("", response_model=schemas.CaseOut)
def create_case(payload: schemas.CaseCreate, request: Request, db: Session = Depends(get_db),
                 user: models.User = Depends(require_roles("INVESTIGATOR", "SUPERVISOR", "ADMIN"))):
    case_number = f"SIH-{random.randint(100000, 999999)}"
    case = models.Case(
        case_number=case_number, title=payload.title, description=payload.description,
        complaint_reference=payload.complaint_reference, priority=payload.priority,
        created_by=user.id, status=models.CaseStatus.ACTIVE,
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    log_event(db, user.id, "CASE_CREATED", "case", case.id, request)
    return case


@router.get("", response_model=list[schemas.CaseOut])
def list_cases(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    return db.query(models.Case).order_by(models.Case.created_at.desc()).all()


@router.get("/{case_id}", response_model=schemas.CaseOut)
def get_case(case_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    case = db.get(models.Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")
    return case


@router.get("/{case_id}/wallets", response_model=list[schemas.WalletOut])
def list_case_wallets(case_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    return db.query(models.Wallet).filter(models.Wallet.case_id == case_id).all()


@router.get("/{case_id}/runs", response_model=list[schemas.AnalysisRunOut])
def list_case_runs(case_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    return db.query(models.AnalysisRun).filter(models.AnalysisRun.case_id == case_id).order_by(
        models.AnalysisRun.started_at.desc()).all()
