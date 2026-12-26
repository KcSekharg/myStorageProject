from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


AppEnv = Literal["development", "staging", "production"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: AppEnv = "development"
    database_url: str = "sqlite:///./crowdstorage.db"
    db_pool_size: int = 5
    db_max_overflow: int = 10
    platform_fee_rate: float = 0.25
    partner_reserve_rate: float = 0.15
    secret_key: str = "dev-secret-change-in-production"
    heartbeat_interval_seconds: int = 60
    min_uptime_days_for_vesting: int = 7
    blob_dir: Path = Path("data/blobs")
    blob_backend: Literal["local", "s3", "gcs", "azure"] = "local"
    s3_endpoint_url: str | None = None
    s3_bucket: str | None = None
    s3_access_key: str | None = None
    s3_secret_key: str | None = None
    agent_offline_grace_minutes: int = 30
    heartbeat_retention_days: int = 14
    challenge_issue_probability: float = 0.25
    admin_api_key: str | None = None
    admin_ip_allowlist: str = ""
    rate_limit_per_minute: int = 120
    enable_customer_bootstrap: bool | None = None
    enable_customer_self_registration: bool | None = None
    enable_openapi: bool | None = None
    single_public_tier: bool | None = None
    allow_mobile_hosts: bool | None = None
    agent_token_ttl_days: int = 90
    revenue_linked_payouts: bool | None = None
    max_monthly_payout_cents_per_agent: int = 50000
    proof_failures_warn: int = 2
    proof_failures_suspend: int = 5
    beachhead_region: str = "ap-south"
    design_partner_mode: bool = False
    rebuild_worker_enabled: bool = True
    rebuild_worker_interval_seconds: int = 120
    rebuild_worker_batch_size: int = 50
    proof_failure_penalty_cents: int = 25
    kms_provider: Literal["local", "aws", "gcp", "azure"] = "local"
    aws_region: str = "us-east-1"
    aws_kms_key_id: str | None = None
    gcs_bucket: str | None = None
    gcs_credentials_json: str | None = None
    azure_connection_string: str | None = None
    azure_container: str | None = None
    agent_mtls_required: bool = False
    agent_mtls_header: str = "X-Client-Cert-SHA256"
    admin_oidc_issuer: str | None = None
    admin_oidc_audience: str | None = None
    admin_oidc_jwks_url: str | None = None
    stripe_api_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_publishable_key: str | None = None
    stripe_connect_return_url: str = "http://localhost:8000/app/host"
    stripe_connect_refresh_url: str = "http://localhost:8000/app/host"
    kyc_provider: Literal["stub", "manual"] = "stub"
    email_verification_required: bool = False
    email_from: str = "noreply@crowdstorage.local"
    app_public_url: str = "http://localhost:8000"
    customer_sso_enabled: bool = False
    redis_url: str | None = None
    relay_egress_price_per_gb_usd: float = 0.05
    use_alembic_migrations: bool = False
    gcp_kms_key_name: str | None = None
    azure_keyvault_key_id: str | None = None
    otel_enabled: bool = False
    otel_exporter_endpoint: str = "http://127.0.0.1:4318/v1/traces"
    otel_service_name: str = "crowdstorage-api"
    ssl_certfile: str | None = None
    ssl_keyfile: str | None = None
    ssl_ca_certs: str | None = None
    ssl_cert_reqs: int = 0

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def customer_bootstrap_enabled(self) -> bool:
        if self.enable_customer_bootstrap is not None:
            return self.enable_customer_bootstrap
        return not self.is_production

    @property
    def customer_self_registration_enabled(self) -> bool:
        if self.enable_customer_self_registration is not None:
            return self.enable_customer_self_registration
        return not self.is_production

    @property
    def openapi_enabled(self) -> bool:
        if self.enable_openapi is not None:
            return self.enable_openapi
        return not self.is_production

    @property
    def enforce_single_tier(self) -> bool:
        if self.single_public_tier is not None:
            return self.single_public_tier
        return self.is_production

    @property
    def mobile_hosts_allowed(self) -> bool:
        if self.allow_mobile_hosts is not None:
            return self.allow_mobile_hosts
        return not self.is_production

    @property
    def use_revenue_linked_payouts(self) -> bool:
        if self.revenue_linked_payouts is not None:
            return self.revenue_linked_payouts
        return self.is_production

    @property
    def use_alembic_on_startup(self) -> bool:
        return self.use_alembic_migrations or self.is_production

    @property
    def recommended_blob_backend(self) -> str:
        if self.is_production and self.blob_backend == "local":
            return "s3"
        return self.blob_backend

    def admin_ips(self) -> set[str]:
        if not self.admin_ip_allowlist.strip():
            return set()
        return {ip.strip() for ip in self.admin_ip_allowlist.split(",") if ip.strip()}


settings = Settings()
settings.blob_dir.mkdir(parents=True, exist_ok=True)