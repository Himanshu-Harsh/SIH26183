"""
FR-10 Risk Scoring: weighted, explainable factor list -> 0-100 score -> severity band.
"""

WEIGHTS = {
    "known_fraud_linked_label": 25,
    "high_risk_service_interaction": 15,
    "rapid_layering": 15,
    "mixer_interaction": 15,
    "exchange_convergence": 10,
    "fan_out_fan_in_anomaly": 5,
    "cross_chain_complexity": 5,
    "transaction_velocity_anomaly": 5,
    "historical_risk_evidence": 5,
}


def severity(score: float) -> str:
    if score < 25:
        return "Low"
    if score < 50:
        return "Moderate"
    if score < 75:
        return "High"
    return "Critical"


def score_wallet(candidates: list[dict], typologies: list[dict]) -> dict:
    typ_names = {t["rule_id"] for t in typologies}
    factors = {}

    factors["known_fraud_linked_label"] = WEIGHTS["known_fraud_linked_label"] if any(
        c["direct_deposit_flag"] for c in candidates
    ) else 0
    factors["high_risk_service_interaction"] = WEIGHTS["high_risk_service_interaction"] if "TYP-MIXER" in typ_names else 0
    factors["rapid_layering"] = WEIGHTS["rapid_layering"] if "TYP-RAPIDLAYER" in typ_names else 0
    factors["mixer_interaction"] = WEIGHTS["mixer_interaction"] if "TYP-MIXER" in typ_names else 0
    factors["exchange_convergence"] = WEIGHTS["exchange_convergence"] if "TYP-CONVERGE" in typ_names else 0
    factors["fan_out_fan_in_anomaly"] = WEIGHTS["fan_out_fan_in_anomaly"] if ("TYP-FANOUT" in typ_names or "TYP-FANIN" in typ_names) else 0
    factors["cross_chain_complexity"] = WEIGHTS["cross_chain_complexity"] if "TYP-BRIDGE" in typ_names else 0
    factors["transaction_velocity_anomaly"] = WEIGHTS["transaction_velocity_anomaly"] if "TYP-RAPIDLAYER" in typ_names else 0
    factors["historical_risk_evidence"] = 0

    score = min(100, sum(factors.values()))
    return {
        "score": score,
        "severity": severity(score),
        "factors": factors,
    }
