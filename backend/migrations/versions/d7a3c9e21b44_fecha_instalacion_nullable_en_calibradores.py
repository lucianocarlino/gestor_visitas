"""fecha_instalacion nullable en calibradores

Revision ID: d7a3c9e21b44
Revises: c4e9b2a17f08
Create Date: 2026-12-15 12:18:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d7a3c9e21b44"
down_revision: Union[str, Sequence[str], None] = "c4e9b2a17f08"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        "calibradores",
        "fecha_instalacion",
        existing_type=sa.Date(),
        nullable=True,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        "calibradores",
        "fecha_instalacion",
        existing_type=sa.Date(),
        nullable=False,
    )
