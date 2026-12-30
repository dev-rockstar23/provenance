"""add_created_by_admin_id_to_users

Revision ID: 20261229_0006
Revises: 20261229_0005
Create Date: 2026-12-29 23:30:00.000000
"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op


revision: str = '20261229_0006'
down_revision: Union[str, None] = '20261229_0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('created_by_admin_id', sa.UUID(), nullable=True))
        batch_op.create_index(batch_op.f('ix_users_created_by_admin_id'), ['created_by_admin_id'], unique=False)
        batch_op.create_foreign_key(
            'fk_users_created_by_admin_id',
            'users',
            ['created_by_admin_id'],
            ['id'],
            ondelete='SET NULL',
        )


def downgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_constraint('fk_users_created_by_admin_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_users_created_by_admin_id'))
        batch_op.drop_column('created_by_admin_id')
