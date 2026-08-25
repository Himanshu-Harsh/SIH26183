"""
Orchestrates one Analysis Run: trace -> persist tx -> attribution -> typology
-> risk -> evidence -> audit. In production this executes as a Celery task
(see docker-compose `worker` service); for solo-dev/offline demo resilience it
also runs synchronously inline from the API request so the full flow works
with zero background-worker dependency.
"""
from datetime import datetime
from sqlalchemy.orm import Session

from .. import models
from . import trace_engine, attribution, typology, risk_engine


def run_analysis(db: Session, run: models.AnalysisRun, wallet: models.Wallet) -> dict:
    run.status = models.RunStatus.RUNNING
    db.commit()

    graph, txs = trace_engine.build_trace_graph(db, wallet.chain, wallet.normalized_address)
    tx_rows = trace_engine.persist_transactions(db, txs)

    candidates = attribution.score_candidates(graph, wallet.normalized_address)
    typologies = typology.detect(graph, wallet.normalized_address)
    risk = risk_engine.score_wallet(candidates, typologies)

    # Persist evidence: one row per candidate's label match + one per typology finding
    evidence_rows = []
    for c in candidates:
        tx_id = None
        desc = (f"Entity '{c['entity_name']}' ({c['entity_type']}) reached at path distance "
                f"{c['path_distance']} from root wallet. Direct deposit: {c['direct_deposit_flag']}.")
        ev = models.Evidence(
            analysis_run_id=run.id, evidence_type="label_match", source_type="label_registry",
            source_reference="internal_registry", transaction_id=tx_id,
            description=desc, observed_value=c["entity_address"], confidence=c["evidence_score"],
        )
        db.add(ev)
        evidence_rows.append(ev)

    for t in typologies:
        tx_ref = t["involved_transactions"][0] if t["involved_transactions"] else None
        tx_row = tx_rows.get(tx_ref) if tx_ref else None
        ev = models.Evidence(
            analysis_run_id=run.id, evidence_type="typology", source_type="derived",
            source_reference=t["rule_id"], transaction_id=tx_row.id if tx_row else None,
            description=t["explanation"], observed_value=t["pattern_name"], confidence=t["confidence"],
        )
        db.add(ev)
        evidence_rows.append(ev)

    for c in candidates:
        db.add(models.AttributionCandidate(
            analysis_run_id=run.id, entity_id=c["entity_address"], rank=c["rank"],
            confidence=c["confidence"], confidence_band=c["confidence_band"],
            evidence_score=c["evidence_score"], path_distance=c["path_distance"],
            direct_deposit_flag=c["direct_deposit_flag"], reasoning_json=c["reasoning"],
            limitations=c["limitations"],
        ))

    for t in typologies:
        db.add(models.TypologyFinding(
            analysis_run_id=run.id, rule_id=t["rule_id"], pattern_name=t["pattern_name"],
            involved_nodes=t["involved_nodes"], involved_transactions=t["involved_transactions"],
            explanation=t["explanation"], confidence=t["confidence"],
        ))

    risk_row = models.RiskAssessment(
        analysis_run_id=run.id, subject_type="wallet", subject_id=wallet.id,
        score=risk["score"], severity=risk["severity"], factors_json=risk["factors"],
    )
    db.add(risk_row)

    wallet.risk_score = risk["score"]
    wallet.attribution_status = candidates[0]["confidence_band"] if candidates else "UNKNOWN"

    run.status = models.RunStatus.COMPLETED
    run.completed_at = datetime.utcnow()
    run.result_summary = {
        "node_count": graph.number_of_nodes(),
        "edge_count": graph.number_of_edges(),
        "candidate_count": len(candidates),
        "typology_count": len(typologies),
        "top_candidate": candidates[0]["entity_name"] if candidates else None,
        "risk_score": risk["score"],
        "risk_severity": risk["severity"],
    }
    db.commit()

    return {
        "graph": graph,
        "candidates": candidates,
        "typologies": typologies,
        "risk": risk,
        "evidence": evidence_rows,
    }
