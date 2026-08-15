"""Initial Papercast schema.

Revision ID: 20260815_0001
"""

from alembic import op
from papercast.db import models  # noqa: F401
from papercast.db.base import Base

revision = "20260815_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
