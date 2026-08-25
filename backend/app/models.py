import uuid
import enum
from datetime import datetime
from sqlalchemy import String, DateTime, Float, Integer, ForeignKey, JSON, Boolean, Enum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


def uid() -> str:
    return str(uuid.uuid4())


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    INVESTIGATOR = "INVESTIGATOR"
    SUPERVISOR = "SUPERVISOR"


class CaseStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    UNDER_REVIEW = "UNDER_REVIEW"
    CLOSED = "CLOSED"
    ARCHIVED = "ARCHIVED"


class RunStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String)
    full_name: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(Enum(UserRole), default=UserRole.INVESTIGATOR)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Case(Base):
    __tablename__ = "cases"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    case_number: Mapped[str] = mapped_column(String, unique=True)
    title: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text, default="")
    complaint_reference: Mapped[str] = mapped_column(String, default="")
    status: Mapped[str] = mapped_column(Enum(CaseStatus), default=CaseStatus.DRAFT)
    priority: Mapped[str] = mapped_column(String, default="MEDIUM")
    created_by: Mapped[str] = mapped_column(String, ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    classification: Mapped[str] = mapped_column(String, default="RESTRICTED")
    retention_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    wallets: Mapped[list["Wallet"]] = relationship(back_populates="case")
    runs: Mapped[list["AnalysisRun"]] = relationship(back_populates="case")


class Wallet(Base):
    __tablename__ = "wallets"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    case_id: Mapped[str] = mapped_column(String, ForeignKey("cases.id"))
    chain: Mapped[str] = mapped_column(String)
    address: Mapped[str] = mapped_column(String)
    normalized_address: Mapped[str] = mapped_column(String, index=True)
    wallet_type: Mapped[str] = mapped_column(String, default="unknown")
    first_seen: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    balance_snapshot: Mapped[float] = mapped_column(Float, default=0.0)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    attribution_status: Mapped[str] = mapped_column(String, default="UNKNOWN")
    is_root: Mapped[bool] = mapped_column(Boolean, default=True)

    case: Mapped["Case"] = relationship(back_populates="wallets")


class Transaction(Base):
    __tablename__ = "transactions"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    chain: Mapped[str] = mapped_column(String)
    tx_hash: Mapped[str] = mapped_column(String, index=True)
    block_number: Mapped[int] = mapped_column(Integer, default=0)
    block_timestamp: Mapped[datetime] = mapped_column(DateTime)
    sender: Mapped[str] = mapped_column(String, index=True)
    receiver: Mapped[str] = mapped_column(String, index=True)
    amount: Mapped[float] = mapped_column(Float)
    asset: Mapped[str] = mapped_column(String)
    fee: Mapped[float] = mapped_column(Float, default=0.0)
    transaction_status: Mapped[str] = mapped_column(String, default="confirmed")
    raw_reference: Mapped[str] = mapped_column(String, default="")
    source_adapter: Mapped[str] = mapped_column(String, default="fixture")
    observed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Entity(Base):
    __tablename__ = "entities"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String)
    entity_type: Mapped[str] = mapped_column(String)  # exchange, VASP, mixer, bridge, defi, service, unknown_cluster
    normalized_address: Mapped[str] = mapped_column(String, index=True)
    chain: Mapped[str] = mapped_column(String)


class EntityLabel(Base):
    __tablename__ = "entity_labels"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    entity_id: Mapped[str] = mapped_column(String, ForeignKey("entities.id"))
    label_type: Mapped[str] = mapped_column(String)
    label_value: Mapped[str] = mapped_column(String)
    source: Mapped[str] = mapped_column(String)
    source_reference: Mapped[str] = mapped_column(String, default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    valid_from: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_verified_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    case_id: Mapped[str] = mapped_column(String, ForeignKey("cases.id"))
    root_wallet: Mapped[str] = mapped_column(String)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(Enum(RunStatus), default=RunStatus.PENDING)
    algorithm_version: Mapped[str] = mapped_column(String, default="1.0.0")
    data_version: Mapped[str] = mapped_column(String, default="demo-fixture-1")
    parameters_json: Mapped[dict] = mapped_column(JSON, default=dict)
    result_summary: Mapped[dict] = mapped_column(JSON, default=dict)

    case: Mapped["Case"] = relationship(back_populates="runs")
    evidence: Mapped[list["Evidence"]] = relationship(back_populates="run")
    candidates: Mapped[list["AttributionCandidate"]] = relationship(back_populates="run")


class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    analysis_run_id: Mapped[str] = mapped_column(String, ForeignKey("analysis_runs.id"))
    evidence_type: Mapped[str] = mapped_column(String)  # label_match, path, temporal, typology, cluster
    source_type: Mapped[str] = mapped_column(String)  # onchain, label_registry, derived
    source_reference: Mapped[str] = mapped_column(String, default="")
    transaction_id: Mapped[str | None] = mapped_column(String, ForeignKey("transactions.id"), nullable=True)
    description: Mapped[str] = mapped_column(Text)
    observed_value: Mapped[str] = mapped_column(String, default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    run: Mapped["AnalysisRun"] = relationship(back_populates="evidence")


class AttributionCandidate(Base):
    __tablename__ = "attribution_candidates"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    analysis_run_id: Mapped[str] = mapped_column(String, ForeignKey("analysis_runs.id"))
    entity_id: Mapped[str] = mapped_column(String, ForeignKey("entities.id"))
    rank: Mapped[int] = mapped_column(Integer)
    confidence: Mapped[float] = mapped_column(Float)
    confidence_band: Mapped[str] = mapped_column(String)
    evidence_score: Mapped[float] = mapped_column(Float)
    path_distance: Mapped[int] = mapped_column(Integer)
    direct_deposit_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    reasoning_json: Mapped[dict] = mapped_column(JSON, default=dict)
    limitations: Mapped[str] = mapped_column(Text, default="")

    run: Mapped["AnalysisRun"] = relationship(back_populates="candidates")


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    analysis_run_id: Mapped[str] = mapped_column(String, ForeignKey("analysis_runs.id"))
    subject_type: Mapped[str] = mapped_column(String)
    subject_id: Mapped[str] = mapped_column(String)
    score: Mapped[float] = mapped_column(Float)
    severity: Mapped[str] = mapped_column(String)
    factors_json: Mapped[dict] = mapped_column(JSON, default=dict)
    model_version: Mapped[str] = mapped_column(String, default="risk-1.0.0")
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class TypologyFinding(Base):
    __tablename__ = "typology_findings"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    analysis_run_id: Mapped[str] = mapped_column(String, ForeignKey("analysis_runs.id"))
    rule_id: Mapped[str] = mapped_column(String)
    pattern_name: Mapped[str] = mapped_column(String)
    involved_nodes: Mapped[list] = mapped_column(JSON, default=list)
    involved_transactions: Mapped[list] = mapped_column(JSON, default=list)
    explanation: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    actor_id: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(String)
    object_type: Mapped[str] = mapped_column(String)
    object_id: Mapped[str] = mapped_column(String)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    ip_hash: Mapped[str] = mapped_column(String, default="")
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    prev_hash: Mapped[str] = mapped_column(String, default="")
    entry_hash: Mapped[str] = mapped_column(String, default="")
