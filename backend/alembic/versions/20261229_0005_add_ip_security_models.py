"""add_ip_security_models

Revision ID: 20261229_0005
Revises: 20261229_0004
Create Date: 2026-12-29 23:30:00.000000

Creates the Phase 4 malicious-IP tables:
- blocked_ips       — active/past IP blocks (manual and automatic)
- ip_security_events— per-IP authentication decision trail for the admin panel

Autogenerate detected exactly these two create_table ops (plus their indexes);
nothing else differs between metadata and the Supabase schema.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '20261229_0005'
down_revision: Union[str, None] = '20261229_0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'blocked_ips',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ip_address', sa.String(length=45), nullable=False),
        sa.Column('block_reason', sa.Text(), nullable=False),
        sa.Column('blocked_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_permanent', sa.Boolean(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_blocked_ips_ip_address'), 'blocked_ips', ['ip_address'], unique=False)
    op.create_index(op.f('ix_blocked_ips_is_active'), 'blocked_ips', ['is_active'], unique=False)

    op.create_table(
        'ip_security_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ip_address', sa.String(length=45), nullable=False),
        sa.Column('panel', sa.String(length=20), nullable=False),
        sa.Column('event_type', sa.String(length=50), nullable=False),
        sa.Column('decision', sa.String(length=20), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('metadata_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_ip_security_events_ip_address'), 'ip_security_events', ['ip_address'], unique=False)
    op.create_index(op.f('ix_ip_security_events_timestamp'), 'ip_security_events', ['timestamp'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_ip_security_events_timestamp'), table_name='ip_security_events')
    op.drop_index(op.f('ix_ip_security_events_ip_address'), table_name='ip_security_events')
    op.drop_table('ip_security_events')
    op.drop_index(op.f('ix_blocked_ips_is_active'), table_name='blocked_ips')
    op.drop_index(op.f('ix_blocked_ips_ip_address'), table_name='blocked_ips')
    op.drop_table('blocked_ips')
