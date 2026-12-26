import logging
import sys

from app.config import settings

logger = logging.getLogger(__name__)


def validate_production_settings() -> None:
    if not settings.is_production:
        return
    errors: list[str] = []
    if settings.database_url.startswith("sqlite"):
        errors.append("DATABASE_URL must be Postgres in production (not SQLite)")
    if settings.blob_backend == "local":
        errors.append("BLOB_BACKEND must be s3, gcs, or azure in production")
    if not settings.admin_api_key:
        errors.append("ADMIN_API_KEY is required in production")
    if settings.kms_provider == "local" and settings.secret_key == "dev-secret-change-in-production":
        errors.append("Use KMS_PROVIDER=aws|gcp|azure or rotate SECRET_KEY in production")
    if errors:
        raise RuntimeError("Invalid production configuration: " + "; ".join(errors))


def run_database_migrations() -> None:
    if not (settings.use_alembic_migrations or settings.is_production):
        return
    try:
        from alembic import command
        from alembic.config import Config

        cfg = Config("alembic.ini")
        cfg.set_main_option("sqlalchemy.url", settings.database_url)
        command.upgrade(cfg, "head")
        logger.info("alembic upgrade head completed")
    except Exception:
        logger.exception("alembic migration failed")
        if settings.is_production:
            raise


def bootstrap_app() -> None:
    validate_production_settings()
    run_database_migrations()