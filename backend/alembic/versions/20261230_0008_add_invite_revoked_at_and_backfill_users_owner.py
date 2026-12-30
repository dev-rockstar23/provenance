"""add invite revoked_at and backfill legacy user owners

Revision ID: 20261230_0008
Revises: 20261229_0007
Create Date: 2026-12-30 00:00:00.000000

Two changes:
  1. admin_invites.revoked_at — distinguishes a withdrawn code (REVOKED)
     from a redeemed one (USED). Redemption guards on revoked_at IS NULL.
  2. users.created_by_admin_id backfill — every non-admin user that predates
     the ownership-scoping migration (0006) has a NULL owner, which made it
     invisible to every admin's scoped list and unmanageable (403 "Not your
     user"). Legacy rows are assigned to the earliest admin so exactly one
     admin owns and can manage them. Admin rows keep NULL owners — that is
     what distinguishes a self-registered admin from an admin-created user.
"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op


revision: str = '20261230_0008'
down_revision: Union[str, None] = '20261229_0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_BACKFILL_SQL = """
UPDATE users
SET created_by_admin_id = (
    SELECT id FROM users WHERE role = 'admin' ORDER BY created_at ASC LIMIT 1
)
WHERE created_by_admin_id IS NULL AND role <> 'admin'
"""


def upgrade() -> None:
    with op.batch_alter_table('admin_invites', schema=None) as batch_op:
        batch_op.add_column(sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True))
    op.execute(_BACKFILL_SQL)


def downgrade() -> None:
    op.execute("UPDATE users SET created_by_admin_id = NULL WHERE role <> 'admin'")
    with op.batch_alter_table('admin_invites', schema=None) as batch_op:
        batch_op.drop_column('revoked_at')
