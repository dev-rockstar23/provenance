"""add_session_id_key_attempt_count_to_access_requests

Revision ID: 20261229_0004
Revises: 20261229_0003
Create Date: 2026-12-29 20:00:00.000000

Adds two columns to evidence_access_requests:
- session_id (Text, nullable): stores the 2Factor AUTOGEN session_id so
  verify_otp_autogen can be used instead of a local hash comparison.
- key_attempt_count (Integer, default 0): tracks per-analyst key verification
  attempts for the verify-key rate-limiting logic.

Also alters otp_hash to be nullable (the AUTOGEN path stores 'autogen' as
placeholder, but legacy records may have a real hash; making it nullable is
the safest migration).
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '20261229_0004'
down_revision: Union[str, None] = '20261229_0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add session_id column
    op.add_column(
        'evidence_access_requests',
        sa.Column('session_id', sa.Text(), nullable=True),
    )
    # Add key_attempt_count column
    op.add_column(
        'evidence_access_requests',
        sa.Column('key_attempt_count', sa.Integer(), nullable=False, server_default='0'),
    )
    # Make otp_hash nullable (AUTOGEN path stores placeholder string)
    op.alter_column(
        'evidence_access_requests',
        'otp_hash',
        existing_type=sa.Text(),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        'evidence_access_requests',
        'otp_hash',
        existing_type=sa.Text(),
        nullable=False,
    )
    op.drop_column('evidence_access_requests', 'key_attempt_count')
    op.drop_column('evidence_access_requests', 'session_id')
