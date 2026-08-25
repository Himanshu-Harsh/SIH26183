"""
FR-05 Transaction Traversal + FR-06 Graph Construction.
Builds a NetworkX directed multigraph from the root wallet outward using the
adapter layer, persists normalized transactions, and computes path metrics.
Frozen demo defaults (max hops / nodes / timeout) come from config.settings.
"""
import networkx as nx
from datetime import datetime
from sqlalchemy.orm import Session

from .. import models
from ..config import settings
from .adapters.fixture_adapter import get_adapter, find_root_key


def build_trace_graph(db: Session, chain: str, address: str) -> tuple[nx.MultiDiGraph, list[dict]]:
    root_key = find_root_key(chain, address)
    adapter = get_adapter(chain)
    graph = nx.MultiDiGraph()
    all_txs: list[dict] = []

    if root_key:
        all_txs = adapter.get_all_transactions_for_root(root_key)
    else:
        # Unknown address not in seeded demo dataset: still traverse whatever
        # the adapter reports (empty for a truly novel address) rather than fail.
        all_txs = adapter.get_wallet_transactions(address)

    graph.add_node(address.lower(), label=address, node_type="suspect_wallet", risk_score=0.0)

    for tx in all_txs[: settings.max_tx_per_node]:
        if tx.get("hop", 0) > settings.max_hops:
            continue
        src = tx["sender"].lower()
        dst = tx["receiver"].lower()
        graph.add_node(src, label=tx["sender"], node_type="wallet", risk_score=0.0)
        graph.add_node(dst, label=tx["receiver"], node_type="wallet", risk_score=0.0)
        graph.add_edge(
            src, dst,
            key=tx["tx_hash"],
            tx_hash=tx["tx_hash"],
            amount=tx["amount"],
            asset=tx["asset"],
            hop=tx["hop"],
            timestamp=tx["block_timestamp"],
            chain=tx.get("chain", chain),
            cross_chain_ref=tx.get("cross_chain_ref"),
        )
        # Cross-chain correlation (FR-09): link the source-chain bridge contract
        # to the destination-chain wallet it correlates with (via timing/asset),
        # so downstream candidates remain reachable across the chain boundary.
        ref = tx.get("cross_chain_ref")
        if ref:
            graph.add_edge(
                ref.lower(), src,
                key=f"xchain-{tx['tx_hash']}",
                tx_hash=tx["tx_hash"], amount=tx["amount"], asset=tx["asset"],
                hop=tx["hop"] - 1 if tx["hop"] > 0 else 0,
                timestamp=tx["block_timestamp"], chain="cross-chain-correlation",
                cross_chain_ref=None,
            )
        if len(graph.nodes) >= settings.max_graph_nodes:
            break

    return graph, all_txs


def persist_transactions(db: Session, txs: list[dict]) -> dict[str, models.Transaction]:
    saved = {}
    for tx in txs:
        existing = db.query(models.Transaction).filter_by(tx_hash=tx["tx_hash"]).first()
        if existing:
            saved[tx["tx_hash"]] = existing
            continue
        row = models.Transaction(
            chain=tx.get("chain", "ETH"),
            tx_hash=tx["tx_hash"],
            block_number=tx["block_number"],
            block_timestamp=tx["block_timestamp"],
            sender=tx["sender"],
            receiver=tx["receiver"],
            amount=tx["amount"],
            asset=tx["asset"],
            fee=tx.get("fee", 0.0),
            source_adapter=tx.get("source_adapter", "fixture"),
            observed_at=datetime.utcnow(),
        )
        db.add(row)
        db.flush()
        saved[tx["tx_hash"]] = row
    return saved


def graph_metrics(graph: nx.MultiDiGraph, node: str) -> dict:
    in_deg = graph.in_degree(node)
    out_deg = graph.out_degree(node)
    in_amt = sum(d.get("amount", 0) for _, _, d in graph.in_edges(node, data=True))
    out_amt = sum(d.get("amount", 0) for _, _, d in graph.out_edges(node, data=True))
    return {
        "in_degree": in_deg,
        "out_degree": out_deg,
        "weighted_in": round(in_amt, 6),
        "weighted_out": round(out_amt, 6),
    }
