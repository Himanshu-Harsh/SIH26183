from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import require_roles
from ..services.adapters.fixture_adapter import get_adapter
from .audit import log_event

router = APIRouter(prefix="/api/v1/cases/{case_id}/wallets", tags=["wallets"])

SUPPORTED_CHAINS = {"BTC", "ETH", "BNB", "POLYGON", "TRON"}


@router.post("", response_model=schemas.WalletOut)
def submit_wallet(case_id: str, payload: schemas.WalletSubmit, request: Request,
                   db: Session = Depends(get_db),
                   user: models.User = Depends(require_roles("INVESTIGATOR", "SUPERVISOR", "ADMIN"))):
    case = db.get(models.Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")

    chain = payload.chain.upper()
    if chain not in SUPPORTED_CHAINS:
        raise HTTPException(400, f"Unsupported chain '{chain}'. Supported: {sorted(SUPPORTED_CHAINS)}")

    adapter = get_adapter(chain)
    if not adapter.validate_address(payload.address):
        raise HTTPException(400, "Invalid address format for this chain")

    normalized = adapter.normalize_address(payload.address)

    existing = db.query(models.Wallet).filter_by(case_id=case_id, normalized_address=normalized, chain=chain).first()
    if existing:
        return existing

    wallet = models.Wallet(
        case_id=case_id, chain=chain, address=payload.address,
        normalized_address=normalized, wallet_type="suspect", is_root=True,
    )
    db.add(wallet)
    db.commit()
    db.refresh(wallet)
    log_event(db, user.id, "WALLET_SUBMITTED", "wallet", wallet.id, request,
              {"chain": chain, "address": payload.address})
    return wallet
