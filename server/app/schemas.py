from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class AgentRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    device_fingerprint: str | None = None
    platform: str | None = None
    terms_accepted: bool = False


class AgentRegisterResponse(BaseModel):
    agent_id: str
    agent_token: str
    message: str = "Store agent_token securely; it is shown only once."


class StorageAllocationUpdate(BaseModel):
    allocated_gb: float = Field(gt=0, le=10_000)


class ProofResponseItem(BaseModel):
    challenge_id: str
    response_digest: str = Field(min_length=64, max_length=64)


class TelemetryPayload(BaseModel):
    battery_percent: float | None = None
    battery_charging: bool | None = None
    storage_free_gb: float | None = None
    storage_total_gb: float | None = None
    latency_ms: float | None = None
    download_mbps: float | None = None
    upload_mbps: float | None = None
    public_ip: str | None = None
    region: str | None = None
    network_type: str | None = None
    on_wifi: bool | None = None
    permissions: dict[str, bool] = Field(default_factory=dict)
    proof_responses: list[ProofResponseItem] = Field(default_factory=list)


class HeartbeatResponse(BaseModel):
    ok: bool
    agent_status: str
    trust_tier: str
    uptime_qualified: bool
    score_snapshot: float
    accrual_cents_this_tick: int
    assignments: list[dict] = Field(default_factory=list)
    challenges: list[dict] = Field(default_factory=list)
    proofs_verified: int = 0
    proofs_failed: int = 0
    warnings: list[str] = Field(default_factory=list)


class WalletResponse(BaseModel):
    agent_id: str
    currency: str
    pending_cents: int
    vested_cents: int
    forfeited_cents: int
    lifetime_earned_cents: int
    withdrawal_available: bool
    next_withdrawal_window: str = "End of calendar month"


class CustomerOnboardRequest(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)
    contact_email: EmailStr
    terms_accepted: bool = False
    initial_bucket: str | None = Field(default=None, min_length=3, max_length=63, pattern=r"^[a-z0-9][a-z0-9-]*[a-z0-9]$")


class EmailVerifyRequest(BaseModel):
    token: str = Field(min_length=16)


class KycStubCompleteRequest(BaseModel):
    verification_id: str
    approve: bool = True


class FleetEnrollTokenCreate(BaseModel):
    label: str | None = Field(default=None, max_length=128)
    device_type: str = "iot_gateway"
    ttl_hours: int = Field(default=72, ge=1, le=168)


class FleetEnrollTokenResponse(BaseModel):
    enrollment_token: str
    label: str | None
    device_type: str
    expires_in_hours: int
    message: str


class AgentFleetEnrollRequest(BaseModel):
    enrollment_token: str = Field(min_length=16)
    device_label: str | None = Field(default=None, max_length=128)
    external_device_id: str | None = Field(default=None, max_length=128)


class BucketCreate(BaseModel):
    name: str = Field(min_length=3, max_length=63, pattern=r"^[a-z0-9][a-z0-9-]*[a-z0-9]$")
    tier: str = "edge_standard"


class ObjectPutResponse(BaseModel):
    object_id: str
    bucket: str
    key: str
    size_bytes: int
    replica_count: int
    shard_count: int
    encoding: str
    placements_created: int
    placement_hint: str = "Replicas scheduled across qualified agents in distinct regions"


class AgentSummary(BaseModel):
    id: str
    email: str
    status: str
    trust_tier: str
    region: str | None
    allocated_gb: float
    last_heartbeat_at: datetime | None
    qualified_at: datetime | None
    proof_failures: int = 0
    token_expires_at: datetime | None = None

    model_config = {"from_attributes": True}