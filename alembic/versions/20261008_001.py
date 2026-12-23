"""Reconcile existing database migration history.

Revision ID: 20261008_001
Revises: 6c008c4a6a00

This is a no-op bridge because the database already
records this revision as applied.
"""

from typing import Sequence, Union

from alembic import op

revision: str = "20261008_001"
down_revision: Union[str, Sequence[str], None] = "6c008c4a6a00"

branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass