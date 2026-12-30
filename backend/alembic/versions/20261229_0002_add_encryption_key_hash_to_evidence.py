"""add_encryption_key_hash_to_evidence

Revision ID: 20261229_0002
Revises: 20261229_0001
Create Date: 2026-12-29 17:45:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '20261229_0002'
down_revision: Union[str, None] = '20261229_0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'evidence',
        sa.Column('encryption_key_hash', sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('evidence', 'encryption_key_hash')
