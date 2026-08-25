import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services import trace_engine, attribution, typology, risk_engine


def test_direct_attribution_demo1():
    graph, txs = trace_engine.build_trace_graph(None, "ETH", "0xSUSPECT0001")
    candidates = attribution.score_candidates(graph, "0xsuspect0001")
    assert len(candidates) == 1
    assert candidates[0]["entity_name"] == "AlphaExchange Hot Wallet"
    assert candidates[0]["direct_deposit_flag"] is True
    assert candidates[0]["confidence_band"] in ("HIGH", "VERY_HIGH")


def test_layering_demo2_detects_mixer_and_fanout():
    graph, txs = trace_engine.build_trace_graph(None, "ETH", "0xSUSPECT0002")
    findings = typology.detect(graph, "0xsuspect0002")
    rule_ids = {f["rule_id"] for f in findings}
    assert "TYP-MIXER" in rule_ids
    assert "TYP-FANOUT" in rule_ids

    candidates = attribution.score_candidates(graph, "0xsuspect0002")
    assert any(c["entity_name"] == "BetaVASP Custody" for c in candidates)


def test_crosschain_demo3_reaches_tron_vasp():
    graph, txs = trace_engine.build_trace_graph(None, "ETH", "0xSUSPECT0003")
    candidates = attribution.score_candidates(graph, "0xsuspect0003")
    names = {c["entity_name"] for c in candidates}
    assert "GammaVASP Deposit" in names
    assert "CrossBridge Router" in names


def test_uncertainty_demo4_weak_signal():
    graph, txs = trace_engine.build_trace_graph(None, "BTC", "1SUSPECT0004")
    candidates = attribution.score_candidates(graph, "1suspect0004")
    assert len(candidates) >= 1
    # path distance is long (3 hops) so confidence should not be VERY_HIGH
    assert candidates[0]["confidence_band"] != "VERY_HIGH"


def test_risk_score_bounded_0_100():
    graph, txs = trace_engine.build_trace_graph(None, "ETH", "0xSUSPECT0002")
    candidates = attribution.score_candidates(graph, "0xsuspect0002")
    findings = typology.detect(graph, "0xsuspect0002")
    risk = risk_engine.score_wallet(candidates, findings)
    assert 0 <= risk["score"] <= 100
    assert risk["severity"] in ("Low", "Moderate", "High", "Critical")


def test_confidence_band_boundaries():
    assert attribution.confidence_band(0.10) == "VERY_LOW"
    assert attribution.confidence_band(0.35) == "LOW"
    assert attribution.confidence_band(0.55) == "MEDIUM"
    assert attribution.confidence_band(0.75) == "HIGH"
    assert attribution.confidence_band(0.90) == "VERY_HIGH"


def test_unknown_wallet_no_candidates_no_overclaim():
    graph, txs = trace_engine.build_trace_graph(None, "ETH", "0xNOTINFIXTURE9999")
    candidates = attribution.score_candidates(graph, "0xnotinfixture9999")
    assert candidates == []
