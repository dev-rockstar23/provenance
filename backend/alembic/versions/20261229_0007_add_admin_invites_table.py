"""add_admin_invites_table

Revision ID: 20261229_0007
Revises: 20261229_0006
Create Date: 2026-12-29 23:31:00.000000
"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op


revision: str = '20261229_0007'
down_revision: Union[str, None] = '20261229_0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'admin_invites',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('code', sa.String(length=8), nullable=False),
        sa.Column('created_by', sa.UUID(), nullable=False),
        sa.Column('used_by', sa.UUID(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('is_used', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.ForeignKeyConstraint(['used_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code'),
    )
    op.create_index(op.f('ix_admin_invites_code'), 'admin_invites', ['code'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_admin_invites_code'), table_name='admin_invites')
    op.drop_table('admin_invites')
