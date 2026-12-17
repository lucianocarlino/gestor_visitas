"""sistemas calibradores y asistencia remota

Revision ID: e8b4d1f39c21
Revises: d7a3c9e21b44
Create Date: 2026-12-17 12:30:00.000000

"""
from typing import Sequence, Union
import uuid

from alembic import op
import sqlalchemy as sa


revision: str = "e8b4d1f39c21"
down_revision: Union[str, Sequence[str], None] = "d7a3c9e21b44"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _drop_fk_by_column(table_name: str, column_name: str) -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for fk in inspector.get_foreign_keys(table_name):
        if column_name in fk.get("constrained_columns", []) and fk.get("name"):
            op.drop_constraint(fk["name"], table_name, type_="foreignkey")


def _drop_index_if_exists(table_name: str, index_name: str) -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = {idx.get("name") for idx in inspector.get_indexes(table_name)}
    if index_name in existing:
        op.drop_index(index_name, table_name=table_name)


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "visitas",
        sa.Column(
            "asistencia_remota",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.execute(
        """
        UPDATE visitas
        SET asistencia_remota = TRUE
        WHERE EXISTS (
            SELECT 1 FROM reportes_sinclair rs
            WHERE rs.visita_id = visitas.id
              AND LOWER(rs.comentarios) LIKE '%asistencia remota%'
        )
        OR EXISTS (
            SELECT 1 FROM reportes_sunkist rk
            WHERE rk.visita_id = visitas.id
              AND LOWER(rk.trabajo_realizado) LIKE '%asistencia remota%'
        )
        """
    )

    op.create_table(
        "sistemas_calibradores",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("empaque_id", sa.String(length=36), nullable=False),
        sa.Column("ubicacion", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["empaque_id"], ["empaques.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_sistemas_calibradores_empaque_id"),
        "sistemas_calibradores",
        ["empaque_id"],
        unique=False,
    )

    op.add_column(
        "calibradores",
        sa.Column("sistema_calibrador_id", sa.String(length=36), nullable=True),
    )

    conn = op.get_bind()
    rows = conn.execute(
        sa.text('SELECT id, empaque_id, ubicacion, marca, lineas, "L" FROM calibradores')
    ).fetchall()
    sistema_by_pair: dict[tuple[str, str], str] = {}
    for row in rows:
        cal_id, empaque_id, ubicacion, marca, lineas, val_l = row
        if marca == "Sunkist" and val_l is not None and val_l >= 1:
            conn.execute(
                sa.text("UPDATE calibradores SET lineas = :lineas WHERE id = :id"),
                {"lineas": int(round(val_l)), "id": cal_id},
            )
        key = (str(empaque_id), str(ubicacion))
        sistema_id = sistema_by_pair.get(key)
        if sistema_id is None:
            sistema_id = str(uuid.uuid4())
            sistema_by_pair[key] = sistema_id
            conn.execute(
                sa.text(
                    "INSERT INTO sistemas_calibradores (id, empaque_id, ubicacion) "
                    "VALUES (:id, :empaque_id, :ubicacion)"
                ),
                {"id": sistema_id, "empaque_id": empaque_id, "ubicacion": ubicacion},
            )
        conn.execute(
            sa.text(
                "UPDATE calibradores SET sistema_calibrador_id = :sistema_id WHERE id = :id"
            ),
            {"sistema_id": sistema_id, "id": cal_id},
        )

    op.alter_column(
        "calibradores",
        "sistema_calibrador_id",
        existing_type=sa.String(length=36),
        nullable=False,
    )
    op.create_foreign_key(
        "fk_calibradores_sistema_calibrador_id",
        "calibradores",
        "sistemas_calibradores",
        ["sistema_calibrador_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        op.f("ix_calibradores_sistema_calibrador_id"),
        "calibradores",
        ["sistema_calibrador_id"],
        unique=False,
    )

    op.add_column(
        "reportes_sunkist",
        sa.Column("sistema_calibrador_id", sa.String(length=36), nullable=True),
    )
    op.create_foreign_key(
        "fk_reportes_sunkist_sistema_calibrador_id",
        "reportes_sunkist",
        "sistemas_calibradores",
        ["sistema_calibrador_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_reportes_sunkist_sistema_calibrador_id"),
        "reportes_sunkist",
        ["sistema_calibrador_id"],
        unique=False,
    )
    op.execute(
        """
        UPDATE reportes_sunkist rs
        SET sistema_calibrador_id = c.sistema_calibrador_id
        FROM calibradores c
        WHERE rs.calibrador_id = c.id
        """
    )
    _drop_fk_by_column("reportes_sunkist", "calibrador_id")
    _drop_index_if_exists("reportes_sunkist", op.f("ix_reportes_sunkist_calibrador_id"))
    op.drop_column("reportes_sunkist", "calibrador_id")

    _drop_fk_by_column("calibradores", "empaque_id")
    _drop_index_if_exists("calibradores", op.f("ix_calibradores_empaque_id"))
    op.drop_column("calibradores", "empaque_id")
    op.drop_column("calibradores", "ubicacion")
    op.drop_column("calibradores", "L")


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column("calibradores", sa.Column("L", sa.Float(), nullable=True))
    op.add_column(
        "calibradores",
        sa.Column("ubicacion", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "calibradores",
        sa.Column("empaque_id", sa.String(length=36), nullable=True),
    )
    op.execute(
        """
        UPDATE calibradores c
        SET empaque_id = sc.empaque_id,
            ubicacion = sc.ubicacion,
            "L" = CASE WHEN c.marca = 'Sunkist' THEN c.lineas::double precision ELSE NULL END
        FROM sistemas_calibradores sc
        WHERE c.sistema_calibrador_id = sc.id
        """
    )
    op.alter_column("calibradores", "empaque_id", existing_type=sa.String(length=36), nullable=False)
    op.alter_column("calibradores", "ubicacion", existing_type=sa.String(length=255), nullable=False)
    op.create_foreign_key(
        "calibradores_empaque_id_fkey",
        "calibradores",
        "empaques",
        ["empaque_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(op.f("ix_calibradores_empaque_id"), "calibradores", ["empaque_id"], unique=False)

    op.add_column(
        "reportes_sunkist",
        sa.Column("calibrador_id", sa.String(length=36), nullable=True),
    )
    op.create_foreign_key(
        "reportes_sunkist_calibrador_id_fkey",
        "reportes_sunkist",
        "calibradores",
        ["calibrador_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_reportes_sunkist_calibrador_id"),
        "reportes_sunkist",
        ["calibrador_id"],
        unique=False,
    )
    _drop_fk_by_column("reportes_sunkist", "sistema_calibrador_id")
    _drop_index_if_exists("reportes_sunkist", op.f("ix_reportes_sunkist_sistema_calibrador_id"))
    op.drop_column("reportes_sunkist", "sistema_calibrador_id")

    _drop_fk_by_column("calibradores", "sistema_calibrador_id")
    _drop_index_if_exists("calibradores", op.f("ix_calibradores_sistema_calibrador_id"))
    op.drop_column("calibradores", "sistema_calibrador_id")

    op.drop_index(op.f("ix_sistemas_calibradores_empaque_id"), table_name="sistemas_calibradores")
    op.drop_table("sistemas_calibradores")
    op.drop_column("visitas", "asistencia_remota")
