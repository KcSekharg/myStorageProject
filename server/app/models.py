import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class AgentStatus(str, enum.Enum):
    pending = "pending"
    active = "active"
    suspended = "suspended"
    offline = "offline"
    decommissioned = "decommissioned"


class TrustTier(str, enum.Enum):
    standard = "standard"
    verified = "verified"
    premier = "premier"


class AssignmentStatus(str, enum.Enum):
    pending = "pending"
    active = "active"
    wiped = "wiped"


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    token_hash: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    device_fingerprint: Mapped[str | None] = mapped_column(String(128), nullable=True)
    platform: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[AgentStatus] = mapped_column(Enum(AgentStatus), default=AgentStatus.pending)
    trust_tier: Mapped[TrustTier] = mapped_column(Enum(TrustTier), default=TrustTier.standard)
    kyc_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    region: Mapped[str | None] = mapped_column(String(64), nullable=True)
    allocated_gb: Mapped[float] = mapped_column(Float, default=0.0)
    proof_failures: Mapped[int] = mapped_column(Integer, default=0)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    qualified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decommissioned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    token_issued_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    client_cert_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    uptime_ratio_7d: Mapped[float] = mapped_column(Float, default=0.0)
    stripe_connect_account_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payout_account_status: Mapped[str] = mapped_column(String(32), default="not_started")

    heartbeats: Mapped[list["Heartbeat"]] = relationship(back_populates="agent")
    wallet: Mapped["Wallet | None"] = relationship(back_populates="agent", uselist=False)
    assignments: Mapped[list["ChunkAssignment"]] = relationship(back_populates="agent")


class Heartbeat(Base):
    __tablename__ = "heartbeats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    battery_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    battery_charging: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    storage_free_gb: Mapped[float | None] = mapped_column(Float, nullable=True)
    storage_total_gb: Mapped[float | None] = mapped_column(Float, nullable=True)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    download_mbps: Mapped[float | None] = mapped_column(Float, nullable=True)
    upload_mbps: Mapped[float | None] = mapped_column(Float, nullable=True)
    public_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    region: Mapped[str | None] = mapped_column(String(64), nullable=True)
    network_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    on_wifi: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    permissions_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    agent: Mapped["Agent"] = relationship(back_populates="heartbeats")


class Wallet(Base):
    __tablename__ = "wallets"

    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), primary_key=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    pending_cents: Mapped[int] = mapped_column(Integer, default=0)
    vested_cents: Mapped[int] = mapped_column(Integer, default=0)
    forfeited_cents: Mapped[int] = mapped_column(Integer, default=0)
    lifetime_earned_cents: Mapped[int] = mapped_column(Integer, default=0)
    last_vested_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    agent: Mapped["Agent"] = relationship(back_populates="wallet")
    ledger_entries: Mapped[list["LedgerEntry"]] = relationship(back_populates="wallet")


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("wallets.agent_id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    amount_cents: Mapped[int] = mapped_column(Integer)
    entry_type: Mapped[str] = mapped_column(String(32))
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    wallet: Mapped["Wallet"] = relationship(back_populates="ledger_entries")


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(255))
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    api_key_hash: Mapped[str] = mapped_column(String(255), unique=True)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    onboarded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    billing_status: Mapped[str] = mapped_column(String(32), default="none")
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    email_verify_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    fleet_devices: Mapped[list["CustomerFleetDevice"]] = relationship(back_populates="customer")
    invoices: Mapped[list["CustomerInvoice"]] = relationship(back_populates="customer")
    enrollment_tokens: Mapped[list["FleetEnrollmentToken"]] = relationship(back_populates="customer")


class TermsAcceptanceAudit(Base):
    __tablename__ = "terms_acceptance_audit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subject_type: Mapped[str] = mapped_column(String(32), index=True)
    subject_id: Mapped[str] = mapped_column(String(36), index=True)
    document_type: Mapped[str] = mapped_column(String(64))
    document_version: Mapped[str] = mapped_column(String(32))
    accepted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)


class FleetDeviceType(str, enum.Enum):
    iot_gateway = "iot_gateway"
    edge_box = "edge_box"
    raspberry_pi = "raspberry_pi"
    industrial_pc = "industrial_pc"
    mobile = "mobile"
    other = "other"


class FleetEnrollmentToken(Base):
    __tablename__ = "fleet_enrollment_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    label: Mapped[str | None] = mapped_column(String(128), nullable=True)
    device_type: Mapped[str] = mapped_column(String(32), default=FleetDeviceType.iot_gateway.value)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    agent_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("agents.id"), nullable=True)

    customer: Mapped["Customer"] = relationship(back_populates="enrollment_tokens")


class CustomerFleetDevice(Base):
    __tablename__ = "customer_fleet_devices"
    __table_args__ = (UniqueConstraint("customer_id", "agent_id", name="uq_customer_agent_fleet"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), index=True)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    device_label: Mapped[str] = mapped_column(String(128))
    device_type: Mapped[str] = mapped_column(String(32), default=FleetDeviceType.iot_gateway.value)
    external_device_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    enrolled_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    customer: Mapped["Customer"] = relationship(back_populates="fleet_devices")
    agent: Mapped["Agent"] = relationship()


class StorageBucket(Base):
    __tablename__ = "storage_buckets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"))
    name: Mapped[str] = mapped_column(String(63), index=True)
    tier: Mapped[str] = mapped_column(String(32), default="edge_standard")


class StorageObject(Base):
    __tablename__ = "storage_objects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    bucket_id: Mapped[str] = mapped_column(String(36), ForeignKey("storage_buckets.id"), index=True)
    object_key: Mapped[str] = mapped_column(String(1024))
    size_bytes: Mapped[int] = mapped_column(Integer)
    content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    encoding: Mapped[str] = mapped_column(String(32), default="full_replica")
    shard_count: Mapped[int] = mapped_column(Integer, default=1)
    replica_count: Mapped[int] = mapped_column(Integer, default=3)
    wrapped_dek: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    chunks: Mapped[list["ObjectChunk"]] = relationship(back_populates="object")


class ObjectChunk(Base):
    __tablename__ = "object_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    object_id: Mapped[str] = mapped_column(String(36), ForeignKey("storage_objects.id"), index=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    size_bytes: Mapped[int] = mapped_column(Integer)
    checksum_sha256: Mapped[str] = mapped_column(String(64))
    blob_key: Mapped[str] = mapped_column(String(128), unique=True)

    object: Mapped["StorageObject"] = relationship(back_populates="chunks")
    assignments: Mapped[list["ChunkAssignment"]] = relationship(back_populates="chunk")


class ChunkAssignment(Base):
    __tablename__ = "chunk_assignments"
    __table_args__ = (UniqueConstraint("chunk_id", "agent_id", name="uq_chunk_agent"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    chunk_id: Mapped[str] = mapped_column(String(36), ForeignKey("object_chunks.id"), index=True)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    status: Mapped[AssignmentStatus] = mapped_column(Enum(AssignmentStatus), default=AssignmentStatus.pending)
    assigned_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    activated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    chunk: Mapped["ObjectChunk"] = relationship(back_populates="assignments")
    agent: Mapped["Agent"] = relationship(back_populates="assignments")
    challenges: Mapped[list["StorageChallenge"]] = relationship(back_populates="assignment")


class StorageChallenge(Base):
    __tablename__ = "storage_challenges"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assignment_id: Mapped[str] = mapped_column(String(36), ForeignKey("chunk_assignments.id"), index=True)
    nonce: Mapped[str] = mapped_column(String(64))
    byte_offset: Mapped[int] = mapped_column(Integer)
    byte_length: Mapped[int] = mapped_column(Integer)
    issued_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    response_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    success: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    assignment: Mapped["ChunkAssignment"] = relationship(back_populates="challenges")


class UsageRecord(Base):
    __tablename__ = "usage_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), index=True)
    bucket_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("storage_buckets.id"), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    logical_bytes_stored: Mapped[int] = mapped_column(Integer, default=0)
    egress_bytes: Mapped[int] = mapped_column(Integer, default=0)
    relay_bytes: Mapped[int] = mapped_column(Integer, default=0)
    api_puts: Mapped[int] = mapped_column(Integer, default=0)
    api_gets: Mapped[int] = mapped_column(Integer, default=0)


class RebuildTaskStatus(str, enum.Enum):
    pending = "pending"
    completed = "completed"
    failed = "failed"


class RebuildTask(Base):
    __tablename__ = "rebuild_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    chunk_id: Mapped[str] = mapped_column(String(36), ForeignKey("object_chunks.id"), index=True)
    reason: Mapped[str] = mapped_column(String(255))
    status: Mapped[RebuildTaskStatus] = mapped_column(Enum(RebuildTaskStatus), default=RebuildTaskStatus.pending)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class ContentBlocklist(Base):
    __tablename__ = "content_blocklist"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    content_sha256: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ProofAuditLog(Base):
    __tablename__ = "proof_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    challenge_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    success: Mapped[bool] = mapped_column(Boolean)
    penalty_cents: Mapped[int] = mapped_column(Integer, default=0)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class SecurityIncident(Base):
    __tablename__ = "security_incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("agents.id"), nullable=True)
    incident_type: Mapped[str] = mapped_column(String(64))
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PayoutEpoch(Base):
    __tablename__ = "payout_epochs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    period_key: Mapped[str] = mapped_column(String(16), unique=True)
    gross_revenue_cents: Mapped[int] = mapped_column(Integer, default=0)
    provider_pool_cents: Mapped[int] = mapped_column(Integer, default=0)
    distributed_cents: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class StripeWebhookEvent(Base):
    __tablename__ = "stripe_webhook_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stripe_event_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    event_type: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="received")
    error_message: Mapped[str | None] = mapped_column(String(512), nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class CustomerInvoice(Base):
    __tablename__ = "customer_invoices"
    __table_args__ = (UniqueConstraint("customer_id", "period_key", name="uq_customer_invoice_period"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), index=True)
    period_key: Mapped[str] = mapped_column(String(16))
    amount_cents: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    status: Mapped[str] = mapped_column(String(32), default="draft")
    stripe_invoice_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    customer: Mapped["Customer"] = relationship(back_populates="invoices")


class CustomerApiKeyAudit(Base):
    __tablename__ = "customer_api_key_audit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), index=True)
    action: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)


class BillingDispute(Base):
    __tablename__ = "billing_disputes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stripe_dispute_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    customer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("customers.id"), nullable=True)
    amount_cents: Mapped[int] = mapped_column(Integer, default=0)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    status: Mapped[str] = mapped_column(String(32), default="needs_response")
    reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class KycVerification(Base):
    __tablename__ = "kyc_verifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    provider: Mapped[str] = mapped_column(String(32))
    external_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    detail: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)