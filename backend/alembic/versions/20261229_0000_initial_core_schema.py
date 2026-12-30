"""Create the core tables required by the incremental migrations.

Revision ID: 20261229_0000
Revises:
"""
from typing import Sequence, Union

from alembic import op


revision: str = "20261229_0000"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    from app import models  # noqa: F401
    from app.db import Base

    Base.metadata.create_all(bind=op.get_bind(), checkfirst=False)


def downgrade() -> None:
    from app import models  # noqa: F401
    from app.db import Base

    Base.metadata.drop_all(bind=op.get_bind())
