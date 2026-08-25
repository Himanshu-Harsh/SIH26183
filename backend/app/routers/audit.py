import hashlib
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..security import require_roles

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


def _hash_ip(request: Request | None) -> str:
    if request is None or request.client is None:
        return ""
    return hashlib.sha256(request.client.host.encode()).hexdigest()[:16]


def log_event(db: Session, actor_id: str, action: str, object_type: str, object_id: str,
              request: Request | None = None, metadata: dict | None = None) -> models.AuditEvent:
    last = db.query(models.AuditEvent).order_by(models.AuditEvent.timestamp.desc()).first()
    prev_hash = last.entry_hash if last else "GENESIS"
    payload = f"{actor_id}|{action}|{object_type}|{object_id}|{prev_hash}"
    entry_hash = hashlib.sha256(payload.encode()).hexdigest()
    event = models.AuditEvent(
        actor_id=actor_id, action=action, object_type=object_type, object_id=object_id,
        ip_hash=_hash_ip(request), metadata_json=metadata or {},
        prev_hash=prev_hash, entry_hash=entry_hash,
    )
    db.add(event)
    db.commit()
    return event


@router.get("")
def list_audit(db: Session = Depends(get_db), user: models.User = Depends(require_roles("ADMIN", "SUPERVISOR"))):
    events = db.query(models.AuditEvent).order_by(models.AuditEvent.timestamp.desc()).limit(200).all()
    return [
        {"id": e.id, "actor_id": e.actor_id, "action": e.action, "object_type": e.object_type,
         "object_id": e.object_id, "timestamp": e.timestamp, "entry_hash": e.entry_hash}
        for e in events
    ]
