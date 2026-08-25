"""
FR-07 Entity Identification + Section 13 frozen scoring formula:

candidate_score = 0.35*label_evidence + 0.25*path_proximity + 0.15*deposit_pattern
                 + 0.10*temporal_proximity + 0.10*cluster_strength + 0.05*behavioral_similarity

Hard rule: a model must never override direct evidence. If a known exchange
deposit address is directly reached, it is flagged direct_deposit_flag=True
and shown as the strongest evidence category regardless of composite score.
"""
import networkx as nx
from .adapters.fixture_adapter import known_labels

WEIGHTS = {
    "label_evidence": 0.35,
    "path_proximity": 0.25,
    "deposit_pattern": 0.15,
    "temporal_proximity": 0.10,
    "cluster_strength": 0.10,
    "behavioral_similarity": 0.05,
}


def confidence_band(score: float) -> str:
    if score < 0.30:
        return "VERY_LOW"
    if score < 0.50:
        return "LOW"
    if score < 0.70:
        return "MEDIUM"
    if score < 0.85:
        return "HIGH"
    return "VERY_HIGH"


def _label_lookup() -> dict[str, dict]:
    return {lbl["address"].lower(): lbl for lbl in known_labels()}


def score_candidates(graph: nx.MultiDiGraph, root: str) -> list[dict]:
    labels = _label_lookup()
    candidates = []

    for node in graph.nodes:
        label = labels.get(node)
        if not label:
            continue  # only labeled entities (exchange/VASP/mixer/bridge) are attribution candidates

        try:
            path_len = nx.shortest_path_length(graph, root, node)
        except nx.NetworkXNoPath:
            continue

        direct_deposit = False
        for _, dst, data in graph.in_edges(node, data=True):
            if data:
                direct_deposit = True

        label_evidence = label["confidence"]
        path_proximity = max(0.0, 1.0 - (path_len - 1) * 0.20)
        deposit_pattern = 0.9 if direct_deposit and label["entity_type"] in ("exchange", "VASP") else 0.4
        # temporal proximity: tighter time gaps across the path -> higher score (approximated)
        temporal_proximity = 0.75 if path_len <= 2 else 0.5
        cluster_strength = 0.6 if graph.in_degree(node) > 1 else 0.4
        behavioral_similarity = 0.5

        composite = (
            WEIGHTS["label_evidence"] * label_evidence
            + WEIGHTS["path_proximity"] * path_proximity
            + WEIGHTS["deposit_pattern"] * deposit_pattern
            + WEIGHTS["temporal_proximity"] * temporal_proximity
            + WEIGHTS["cluster_strength"] * cluster_strength
            + WEIGHTS["behavioral_similarity"] * behavioral_similarity
        )
        composite = min(1.0, round(composite, 4))

        candidates.append({
            "entity_address": node,
            "entity_name": label["name"],
            "entity_type": label["entity_type"],
            "confidence": composite,
            "confidence_band": confidence_band(composite),
            "evidence_score": label_evidence,
            "path_distance": path_len,
            "direct_deposit_flag": direct_deposit,
            "reasoning": {
                "label_evidence": label_evidence,
                "path_proximity": path_proximity,
                "deposit_pattern": deposit_pattern,
                "temporal_proximity": temporal_proximity,
                "cluster_strength": cluster_strength,
                "behavioral_similarity": behavioral_similarity,
                "weights": WEIGHTS,
            },
            "limitations": (
                "Attribution reflects analytical confidence based on on-chain path and "
                "label-registry evidence only. Beneficial ownership is not established. "
                "This is not a legal determination of guilt."
            ),
        })

    candidates.sort(key=lambda c: (c["direct_deposit_flag"], c["confidence"]), reverse=True)
    for i, c in enumerate(candidates, start=1):
        c["rank"] = i
    return candidates
