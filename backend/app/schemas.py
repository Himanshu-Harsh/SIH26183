from datetime import datetime
from pydantic import BaseModel, ConfigDict


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: str
    full_name: str
    role: str


class CaseCreate(BaseModel):
    title: str
    description: str = ""
    complaint_reference: str = ""
    priority: str = "MEDIUM"


class CaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    case_number: str
    title: str
    description: str
    status: str
    priority: str
    created_at: datetime


class WalletSubmit(BaseModel):
    chain: str
    address: str
    tx_hash: str | None = None
    incident_timestamp: datetime | None = None
    fraud_category: str | None = None


class WalletOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    chain: str
    address: str
    normalized_address: str
    wallet_type: str
    risk_score: float
    attribution_status: str


class AnalysisStartRequest(BaseModel):
    wallet_id: str
    max_hops: int | None = None


class AnalysisRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    case_id: str
    root_wallet: str
    status: str
    started_at: datetime
    completed_at: datetime | None
    algorithm_version: str
    result_summary: dict


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    evidence_type: str
    source_type: str
    description: str
    observed_value: str
    confidence: float


class CandidateOut(BaseModel):
    entity_id: str
    entity_name: str
    entity_type: str
    rank: int
    confidence: float
    confidence_band: str
    evidence_score: float
    path_distance: int
    direct_deposit_flag: bool
    reasoning: dict
    limitations: str


class RiskOut(BaseModel):
    subject_type: str
    subject_id: str
    score: float
    severity: str
    factors: dict


class TypologyOut(BaseModel):
    rule_id: str
    pattern_name: str
    involved_nodes: list
    involved_transactions: list
    explanation: str
    confidence: float


class GraphNode(BaseModel):
    id: str
    label: str
    type: str
    risk_score: float = 0.0


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    asset: str
    amount: float
    tx_hash: str
    hop: int
    confidence: float = 1.0


class GraphOut(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class AnalysisResultOut(BaseModel):
    run: AnalysisRunOut
    graph: GraphOut
    candidates: list[CandidateOut]
    evidence: list[EvidenceOut]
    risk: list[RiskOut]
    typologies: list[TypologyOut]
