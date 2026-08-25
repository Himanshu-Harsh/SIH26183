from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import require_roles, get_current_user
from ..services import orchestrator
from ..config import settings
from .audit import log_event

router = APIRouter(prefix="/api/v1/cases/{case_id}/analysis", tags=["analysis"])


@router.post("/start", response_model=schemas.AnalysisRunOut)
def start_analysis(case_id: str, payload: schemas.AnalysisStartRequest, request: Request,
                    db: Session = Depends(get_db),
                    user: models.User = Depends(require_roles("INVESTIGATOR", "SUPERVISOR", "ADMIN"))):
    case = db.get(models.Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")
    wallet = db.get(models.Wallet, payload.wallet_id)
    if not wallet or wallet.case_id != case_id:
        raise HTTPException(404, "Wallet not found in this case")

    run = models.AnalysisRun(
        case_id=case_id, root_wallet=wallet.normalized_address,
        parameters_json={"max_hops": payload.max_hops or settings.max_hops},
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    try:
        orchestrator.run_analysis(db, run, wallet)
    except Exception as exc:  # noqa: BLE001
        run.status = models.RunStatus.FAILED
        run.result_summary = {"error": str(exc)}
        db.commit()
        raise HTTPException(500, f"Analysis failed: {exc}")

    log_event(db, user.id, "ANALYSIS_COMPLETED", "analysis_run", run.id, request)
    db.refresh(run)
    return run


@router.get("/{run_id}", response_model=schemas.AnalysisResultOut)
def get_analysis_result(case_id: str, run_id: str, db: Session = Depends(get_db),
                         user: models.User = Depends(get_current_user)):
    run = db.get(models.AnalysisRun, run_id)
    if not run or run.case_id != case_id:
        raise HTTPException(404, "Analysis run not found")

    from ..services.adapters.fixture_adapter import get_adapter
    wallet = db.query(models.Wallet).filter_by(case_id=case_id, normalized_address=run.root_wallet).first()

    # Rebuild graph deterministically for read (versioned/reproducible per Product Principle #4)
    from ..services import trace_engine, attribution as attr_svc, typology as typ_svc
    chain = wallet.chain if wallet else "ETH"
    graph, _ = trace_engine.build_trace_graph(db, chain, run.root_wallet)

    candidates_db = db.query(models.AttributionCandidate).filter_by(analysis_run_id=run_id).order_by(
        models.AttributionCandidate.rank).all()
    entity_lookup = {c["entity_address"]: c for c in attr_svc.score_candidates(graph, run.root_wallet)}

    candidates_out = []
    for c in candidates_db:
        meta = entity_lookup.get(c.entity_id, {})
        candidates_out.append(schemas.CandidateOut(
            entity_id=c.entity_id, entity_name=meta.get("entity_name", c.entity_id),
            entity_type=meta.get("entity_type", "unknown"), rank=c.rank, confidence=c.confidence,
            confidence_band=c.confidence_band, evidence_score=c.evidence_score,
            path_distance=c.path_distance, direct_deposit_flag=c.direct_deposit_flag,
            reasoning=c.reasoning_json, limitations=c.limitations,
        ))

    evidence_db = db.query(models.Evidence).filter_by(analysis_run_id=run_id).all()
    typologies_db = db.query(models.TypologyFinding).filter_by(analysis_run_id=run_id).all()
    risk_db = db.query(models.RiskAssessment).filter_by(analysis_run_id=run_id).all()

    nodes = [schemas.GraphNode(
        id=n, label=graph.nodes[n].get("label", n), type=graph.nodes[n].get("node_type", "wallet"),
    ) for n in graph.nodes]
    for node in nodes:
        for c in candidates_db:
            if c.entity_id == node.id:
                node.type = entity_lookup.get(c.entity_id, {}).get("entity_type", node.type)

    edges = [schemas.GraphEdge(
        id=key, source=u, target=v, asset=data["asset"], amount=data["amount"],
        tx_hash=data["tx_hash"], hop=data["hop"],
    ) for u, v, key, data in graph.edges(keys=True, data=True)]

    return schemas.AnalysisResultOut(
        run=run,
        graph=schemas.GraphOut(nodes=nodes, edges=edges),
        candidates=candidates_out,
        evidence=[schemas.EvidenceOut.model_validate(e) for e in evidence_db],
        risk=[schemas.RiskOut(subject_type=r.subject_type, subject_id=r.subject_id, score=r.score,
                               severity=r.severity, factors=r.factors_json) for r in risk_db],
        typologies=[schemas.TypologyOut(rule_id=t.rule_id, pattern_name=t.pattern_name,
                                         involved_nodes=t.involved_nodes,
                                         involved_transactions=t.involved_transactions,
                                         explanation=t.explanation, confidence=t.confidence)
                    for t in typologies_db],
    )
