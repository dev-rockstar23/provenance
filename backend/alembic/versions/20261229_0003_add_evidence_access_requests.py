"""add_evidence_access_requests

Revision ID: 20261229_0003
Revises: 20261229_0002
Create Date: 2026-12-29 18:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '20261229_0003'
down_revision: Union[str, None] = '20261229_0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'evidence_access_requests',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('evidence_id', sa.UUID(), nullable=False),
        sa.Column('analyst_id', sa.UUID(), nullable=False),
        sa.Column('otp_hash', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='pending'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('attempt_count', sa.Integer(), nullable=False, server_default='0'),
        sa.ForeignKeyConstraint(['analyst_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['evidence_id'], ['evidence.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_evidence_access_requests_evidence_id'), 'evidence_access_requests', ['evidence_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_evidence_access_requests_evidence_id'), table_name='evidence_access_requests')
    op.drop_table('evidence_access_requests')
