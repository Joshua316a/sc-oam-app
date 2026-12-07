"""Add phase_config and completed_phases to extraction_jobs

Revision ID: d5e6f7a8b9c1
Revises: b4d5e6f7a8b9
Create Date: 2026-12-07 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'd5e6f7a8b9c1'
down_revision: Union[str, Sequence[str], None] = 'b4d5e6f7a8b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "extraction_jobs",
        sa.Column("phase_config", sa.String(), nullable=True),
    )
    op.add_column(
        "extraction_jobs",
        sa.Column("completed_phases", sa.String(), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("extraction_jobs", "completed_phases")
    op.drop_column("extraction_jobs", "phase_config")
