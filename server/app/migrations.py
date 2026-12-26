"""Lightweight SQLite schema patches for local dev (not a full migration framework)."""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def _has_column(engine: Engine, table: str, column: str) -> bool:
    insp = inspect(engine)
    cols = [c["name"] for c in insp.get_columns(table)]
    return column in cols


def run_sqlite_patches(engine: Engine) -> None:
    if not str(engine.url).startswith("sqlite"):
        return
    patches = [
        ("agents", "password_hash", "ALTER TABLE agents ADD COLUMN password_hash VARCHAR(255)"),
        ("agents", "trust_tier", "ALTER TABLE agents ADD COLUMN trust_tier VARCHAR(32) DEFAULT 'standard'"),
        ("agents", "kyc_verified", "ALTER TABLE agents ADD COLUMN kyc_verified BOOLEAN DEFAULT 0"),
        ("agents", "proof_failures", "ALTER TABLE agents ADD COLUMN proof_failures INTEGER DEFAULT 0"),
        ("agents", "decommissioned_at", "ALTER TABLE agents ADD COLUMN decommissioned_at DATETIME"),
        ("heartbeats", "network_type", "ALTER TABLE heartbeats ADD COLUMN network_type VARCHAR(32)"),
        ("heartbeats", "on_wifi", "ALTER TABLE heartbeats ADD COLUMN on_wifi BOOLEAN"),
        ("wallets", "forfeited_cents", "ALTER TABLE wallets ADD COLUMN forfeited_cents INTEGER DEFAULT 0"),
        ("wallets", "last_vested_at", "ALTER TABLE wallets ADD COLUMN last_vested_at DATETIME"),
        ("storage_objects", "content_sha256", "ALTER TABLE storage_objects ADD COLUMN content_sha256 VARCHAR(64)"),
        ("storage_objects", "encoding", "ALTER TABLE storage_objects ADD COLUMN encoding VARCHAR(32) DEFAULT 'full_replica'"),
        ("storage_objects", "shard_count", "ALTER TABLE storage_objects ADD COLUMN shard_count INTEGER DEFAULT 1"),
        ("storage_objects", "wrapped_dek", "ALTER TABLE storage_objects ADD COLUMN wrapped_dek TEXT"),
        ("agents", "token_issued_at", "ALTER TABLE agents ADD COLUMN token_issued_at DATETIME"),
        ("agents", "token_expires_at", "ALTER TABLE agents ADD COLUMN token_expires_at DATETIME"),
        ("agents", "client_cert_sha256", "ALTER TABLE agents ADD COLUMN client_cert_sha256 VARCHAR(64)"),
        ("usage_records", "relay_bytes", "ALTER TABLE usage_records ADD COLUMN relay_bytes INTEGER DEFAULT 0"),
        ("customers", "company_name", "ALTER TABLE customers ADD COLUMN company_name VARCHAR(255)"),
        ("customers", "contact_email", "ALTER TABLE customers ADD COLUMN contact_email VARCHAR(255)"),
        ("customers", "terms_accepted_at", "ALTER TABLE customers ADD COLUMN terms_accepted_at DATETIME"),
        ("customers", "onboarded_at", "ALTER TABLE customers ADD COLUMN onboarded_at DATETIME"),
        ("agents", "uptime_ratio_7d", "ALTER TABLE agents ADD COLUMN uptime_ratio_7d FLOAT DEFAULT 0"),
        ("agents", "stripe_connect_account_id", "ALTER TABLE agents ADD COLUMN stripe_connect_account_id VARCHAR(64)"),
        ("agents", "payout_account_status", "ALTER TABLE agents ADD COLUMN payout_account_status VARCHAR(32) DEFAULT 'not_started'"),
        ("customers", "stripe_customer_id", "ALTER TABLE customers ADD COLUMN stripe_customer_id VARCHAR(64)"),
        ("customers", "billing_status", "ALTER TABLE customers ADD COLUMN billing_status VARCHAR(32) DEFAULT 'none'"),
        ("customers", "email_verified_at", "ALTER TABLE customers ADD COLUMN email_verified_at DATETIME"),
        ("customers", "email_verify_token_hash", "ALTER TABLE customers ADD COLUMN email_verify_token_hash VARCHAR(64)"),
    ]
    insp = inspect(engine)
    tables = insp.get_table_names()
    with engine.begin() as conn:
        for table, column, ddl in patches:
            if table not in tables:
                continue
            if not _has_column(engine, table, column):
                conn.execute(text(ddl))