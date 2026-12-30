"""add_examination_table

Revision ID: 20261229_0001
Revises: 20261229_0000
Create Date: 2026-12-29 17:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20261229_0001'
down_revision: Union[str, None] = '20261229_0000'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'examinations',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('evidence_id', sa.UUID(), nullable=False),
        sa.Column('analyst_id', sa.UUID(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='recorded'),
        sa.Column('examined_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('metadata_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(['analyst_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['evidence_id'], ['evidence.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_examinations_analyst_id'), 'examinations', ['analyst_id'], unique=False)
    op.create_index(op.f('ix_examinations_evidence_id'), 'examinations', ['evidence_id'], unique=False)
    op.create_index(op.f('ix_examinations_id'), 'examinations', ['id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_examinations_id'), table_name='examinations')
    op.drop_index(op.f('ix_examinations_evidence_id'), table_name='examinations')
    op.drop_index(op.f('ix_examinations_analyst_id'), table_name='examinations')
    op.drop_table('examinations')
