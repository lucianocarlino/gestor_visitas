"""actualizar patentes vehiculos

Revision ID: f2c8e1a94b10
Revises: e8b4d1f39c21
Create Date: 2026-12-17 13:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "f2c8e1a94b10"
down_revision: Union[str, Sequence[str], None] = "e8b4d1f39c21"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "UPDATE visitas SET vehiculo = 'Amarok - AE 950 BZ' WHERE vehiculo = 'Amarok'"
    )
    op.execute(
        "UPDATE visitas SET vehiculo = 'Chino - AE 593 EC' WHERE vehiculo = 'Chino'"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "UPDATE visitas SET vehiculo = 'Amarok' WHERE vehiculo = 'Amarok - AE 950 BZ'"
    )
    op.execute(
        "UPDATE visitas SET vehiculo = 'Chino' WHERE vehiculo = 'Chino - AE 593 EC'"
    )
