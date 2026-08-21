"""add_status_to_failures_and_evaluations

Revision ID: 38d12e0e280c
Revises: 8a6a067266cd
Create Date: 2026-08-21 12:17:27.269369

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '38d12e0e280c'
down_revision: Union[str, Sequence[str], None] = '8a6a067266cd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'evaluations',
        sa.Column('status', sa.String(length=50), nullable=False, server_default='completed'),
    )
    op.add_column(
        'failures',
        sa.Column('status', sa.String(length=50), nullable=False, server_default='completed'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('failures', 'status')
    op.drop_column('evaluations', 'status')
