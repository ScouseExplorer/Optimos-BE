"""rename enterprise subscriptions to agency

Revision ID: 20261123_0007
Revises: 20261104_0006
"""

from typing import Sequence, Union

from alembic import op


revision: str = "20261123_0007"
down_revision: Union[str, Sequence[str], None] = "20261104_0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("UPDATE subscriptions SET tier = 'agency' WHERE tier = 'enterprise'")


def downgrade() -> None:
    op.execute("UPDATE subscriptions SET tier = 'enterprise' WHERE tier = 'agency'")