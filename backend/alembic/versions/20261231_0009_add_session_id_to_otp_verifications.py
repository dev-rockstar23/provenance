"""add session_id to otp_verifications

Revision ID: 20261231_0009
Revises: 20261230_0008
Create Date: 2026-12-31 00:00:00.000000

Adds otp_verifications.session_id (Text, nullable) so the admin OTP flow can
store the 2Factor.in AUTOGEN session id and verify the OTP server-side via
verify_otp_autogen instead of local hash comparison. Null or "dev_"-prefixed
session ids keep the legacy local HMAC verification path.
"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op


revision: str = '20261231_0009'
down_revision: Union[str, None] = '20261230_0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'otp_verifications',
        sa.Column('session_id', sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('otp_verifications', 'session_id')
