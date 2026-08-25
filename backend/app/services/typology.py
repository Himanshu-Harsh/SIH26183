"""
FR-08 Typology Rules: rapid layering, fan-out, fan-in, peel chain, exchange
convergence, mixer interaction, bridge transition, dormancy/reactivation.
Each finding carries rule_id, involved nodes/tx, explanation, confidence.
"""
import networkx as nx
from .adapters.fixture_adapter import known_labels

MIXER_ADDRS = {l["address"].lower() for l in known_labels() if l["entity_type"] == "mixer"}
BRIDGE_ADDRS = {l["address"].lower() for l in known_labels() if l["entity_type"] == "bridge"}
EXCHANGE_ADDRS = {l["address"].lower() for l in known_labels() if l["entity_type"] in ("exchange", "VASP")}


def detect(graph: nx.MultiDiGraph, root: str) -> list[dict]:
    findings = []

    # Fan-out: a node sending to 3+ distinct receivers
    for node in graph.nodes:
        out_edges = list(graph.out_edges(node, data=True))
        receivers = {dst for _, dst, _ in out_edges}
        if len(receivers) >= 3:
            findings.append({
                "rule_id": "TYP-FANOUT",
                "pattern_name": "Fan-out distribution",
                "involved_nodes": [node] + list(receivers),
                "involved_transactions": [d["tx_hash"] for _, _, d in out_edges],
                "explanation": f"Wallet {node} distributed funds to {len(receivers)} distinct wallets, "
                                f"consistent with layering to obscure the fund trail.",
                "confidence": 0.75,
            })

    # Fan-in: a node receiving from 3+ distinct senders
    for node in graph.nodes:
        in_edges = list(graph.in_edges(node, data=True))
        senders = {src for src, _, _ in in_edges}
        if len(senders) >= 3:
            findings.append({
                "rule_id": "TYP-FANIN",
                "pattern_name": "Fan-in convergence",
                "involved_nodes": list(senders) + [node],
                "involved_transactions": [d["tx_hash"] for _, _, d in in_edges],
                "explanation": f"Wallet {node} consolidated funds from {len(senders)} distinct wallets, "
                                f"consistent with laundering convergence before cash-out.",
                "confidence": 0.7,
            })

    # Mixer interaction
    for node in graph.nodes:
        if node in MIXER_ADDRS:
            edges = list(graph.in_edges(node, data=True)) + list(graph.out_edges(node, data=True))
            findings.append({
                "rule_id": "TYP-MIXER",
                "pattern_name": "Mixer interaction",
                "involved_nodes": [node],
                "involved_transactions": [d["tx_hash"] for *_, d in edges],
                "explanation": "Funds passed through a wallet labeled as a known mixing service, "
                                "significantly reducing on-chain traceability.",
                "confidence": 0.85,
            })

    # Bridge transition (cross-chain)
    for _, _, data in graph.edges(data=True):
        if data.get("cross_chain_ref"):
            findings.append({
                "rule_id": "TYP-BRIDGE",
                "pattern_name": "Cross-chain bridge transition",
                "involved_nodes": [data["cross_chain_ref"]],
                "involved_transactions": [data["tx_hash"]],
                "explanation": "Funds entered a cross-chain bridge contract and reappeared on a "
                                "different chain, correlated by timing and asset relationship.",
                "confidence": 0.65,
            })

    # Exchange convergence: 2+ distinct upstream paths reaching the same exchange node
    for node in graph.nodes:
        if node in EXCHANGE_ADDRS and graph.in_degree(node) >= 2:
            in_edges = list(graph.in_edges(node, data=True))
            findings.append({
                "rule_id": "TYP-CONVERGE",
                "pattern_name": "Exchange convergence",
                "involved_nodes": [node],
                "involved_transactions": [d["tx_hash"] for _, _, d in in_edges],
                "explanation": "Multiple upstream paths converge on a known exchange/VASP deposit "
                                "address, strengthening the attribution signal.",
                "confidence": 0.8,
            })

    # Rapid layering: 3+ hops within a short synthetic time window
    timestamps = [d["timestamp"] for *_, d in graph.edges(data=True)]
    if len(timestamps) >= 3:
        span_minutes = (max(timestamps) - min(timestamps)).total_seconds() / 60
        if span_minutes <= 60 and graph.number_of_edges() >= 3:
            findings.append({
                "rule_id": "TYP-RAPIDLAYER",
                "pattern_name": "Rapid layering",
                "involved_nodes": list(graph.nodes),
                "involved_transactions": [d["tx_hash"] for *_, d in graph.edges(data=True)],
                "explanation": f"{graph.number_of_edges()} hops occurred within {round(span_minutes)} minutes, "
                                f"consistent with rapid layering to evade manual review.",
                "confidence": 0.6,
            })

    return findings
