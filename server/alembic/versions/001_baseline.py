"""Baseline schema from SQLAlchemy models.

Revision ID: 001_baseline
Revises:
Create Date: 2026-12-26

"""

from typing import Sequence, Union

from alembic import op
from app.database import Base
import app.models  # noqa: F401

revision: str = "001_baseline"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)