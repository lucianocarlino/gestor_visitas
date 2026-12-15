"""agregar calibradores y reportes sunkist

Revision ID: c4e9b2a17f08
Revises: a8c91d4f2b3e
Create Date: 2026-12-15 11:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c4e9b2a17f08"
down_revision: Union[str, Sequence[str], None] = "a8c91d4f2b3e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "visitas",
        sa.Column(
            "tipo_reporte",
            sa.String(length=30),
            nullable=False,
            server_default="sinclair",
        ),
    )
    op.create_index(op.f("ix_visitas_tipo_reporte"), "visitas", ["tipo_reporte"], unique=False)

    op.create_table(
        "calibradores",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("empaque_id", sa.String(length=36), nullable=False),
        sa.Column("marca", sa.String(length=30), nullable=False),
        sa.Column("fecha_instalacion", sa.Date(), nullable=False),
        sa.Column("lineas", sa.Integer(), nullable=False),
        sa.Column("ubicacion", sa.String(length=255), nullable=False),
        sa.Column("tipo_maquina", sa.String(length=100), nullable=True),
        sa.Column("L", sa.Float(), nullable=True),
        sa.Column("D", sa.Float(), nullable=True),
        sa.Column("w_o_p", sa.String(length=1), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["empaque_id"], ["empaques.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_calibradores_empaque_id"), "calibradores", ["empaque_id"], unique=False)
    op.create_index(op.f("ix_calibradores_marca"), "calibradores", ["marca"], unique=False)

    op.create_table(
        "reportes_sunkist",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("visita_id", sa.String(length=36), nullable=False),
        sa.Column("calibrador_id", sa.String(length=36), nullable=True),
        sa.Column("numero", sa.String(length=30), nullable=False),
        sa.Column("psr", sa.String(length=20), nullable=False),
        sa.Column("hora_llamada", sa.DateTime(timezone=True), nullable=False),
        sa.Column("hora_inicio", sa.DateTime(timezone=True), nullable=False),
        sa.Column("hora_fin", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fuera_de_hora", sa.Boolean(), nullable=False),
        sa.Column("tiempo_servicio", sa.Float(), nullable=False),
        sa.Column("tiempo_viaje", sa.Float(), nullable=False),
        sa.Column("ubicacion_maquina", sa.String(length=255), nullable=False),
        sa.Column("tipo_maquina", sa.String(length=100), nullable=False),
        sa.Column("L", sa.Float(), nullable=True),
        sa.Column("D", sa.Float(), nullable=True),
        sa.Column("w_o_p", sa.String(length=1), nullable=True),
        sa.Column("llamo", sa.String(length=150), nullable=False),
        sa.Column("operador", sa.String(length=150), nullable=False),
        sa.Column("motivo_visita", sa.Text(), nullable=False),
        sa.Column("trabajo_realizado", sa.Text(), nullable=False),
        sa.Column("repuestos_provistos", sa.Text(), nullable=False),
        sa.Column("firma_cliente", sa.Text(), nullable=True),
        sa.Column("nombre_cliente", sa.String(length=150), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["calibrador_id"], ["calibradores.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["visita_id"], ["visitas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("numero"),
        sa.UniqueConstraint("visita_id"),
    )
    op.create_index(op.f("ix_reportes_sunkist_calibrador_id"), "reportes_sunkist", ["calibrador_id"], unique=False)
    op.create_index(op.f("ix_reportes_sunkist_numero"), "reportes_sunkist", ["numero"], unique=True)
    op.create_index(op.f("ix_reportes_sunkist_visita_id"), "reportes_sunkist", ["visita_id"], unique=True)

    op.create_table(
        "items_cliente",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("reporte_id", sa.String(length=36), nullable=False),
        sa.Column("eyectores_ok", sa.Boolean(), nullable=False),
        sa.Column("eyectores", sa.Text(), nullable=False),
        sa.Column("solenoides_ok", sa.Boolean(), nullable=False),
        sa.Column("solenoides", sa.Text(), nullable=False),
        sa.Column("orientadores_camaras_ok", sa.Boolean(), nullable=False),
        sa.Column("orientadores_camaras", sa.Text(), nullable=False),
        sa.Column("orientadores_primarios_ok", sa.Boolean(), nullable=False),
        sa.Column("orientadores_primarios", sa.Text(), nullable=False),
        sa.Column("polines_ok", sa.Boolean(), nullable=False),
        sa.Column("polines", sa.Text(), nullable=False),
        sa.Column("cadena_conveyor_ok", sa.Boolean(), nullable=False),
        sa.Column("cadena_conveyor", sa.Text(), nullable=False),
        sa.Column("cadena_conductora_ok", sa.Boolean(), nullable=False),
        sa.Column("cadena_conductora", sa.Text(), nullable=False),
        sa.Column("sensor_cadena_ok", sa.Boolean(), nullable=False),
        sa.Column("sensor_cadena", sa.Text(), nullable=False),
        sa.Column("limpiador_polines_ok", sa.Boolean(), nullable=False),
        sa.Column("limpiador_polines", sa.Text(), nullable=False),
        sa.Column("limpieza_ok", sa.Boolean(), nullable=False),
        sa.Column("limpieza", sa.Text(), nullable=False),
        sa.Column("disponibilidad_repuestos_ok", sa.Boolean(), nullable=False),
        sa.Column("disponibilidad_repuestos", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["reporte_id"], ["reportes_sunkist.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("reporte_id", name="uq_items_cliente_reporte_id"),
    )
    op.create_index(op.f("ix_items_cliente_reporte_id"), "items_cliente", ["reporte_id"], unique=True)

    op.create_table(
        "items_sunkist",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("reporte_id", sa.String(length=36), nullable=False),
        sa.Column("balance_lineas_ok", sa.Boolean(), nullable=False),
        sa.Column("balance_lineas", sa.Text(), nullable=False),
        sa.Column("limpieza_opticas_ok", sa.Boolean(), nullable=False),
        sa.Column("limpieza_opticas", sa.Text(), nullable=False),
        sa.Column("limpieza_computadoras_ok", sa.Boolean(), nullable=False),
        sa.Column("limpieza_computadoras", sa.Text(), nullable=False),
        sa.Column("paneles_led_ok", sa.Boolean(), nullable=False),
        sa.Column("paneles_led", sa.Text(), nullable=False),
        sa.Column("backup_ok", sa.Boolean(), nullable=False),
        sa.Column("backup", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["reporte_id"], ["reportes_sunkist.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("reporte_id", name="uq_items_sunkist_reporte_id"),
    )
    op.create_index(op.f("ix_items_sunkist_reporte_id"), "items_sunkist", ["reporte_id"], unique=True)

    op.create_table(
        "reporte_sunkist_muestreos",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("reporte_id", sa.String(length=36), nullable=False),
        sa.Column("orden", sa.Integer(), nullable=False),
        sa.Column("tipo", sa.String(length=100), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("bien", sa.Integer(), nullable=False),
        sa.Column("mal", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["reporte_id"], ["reportes_sunkist.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("reporte_id", "orden"),
    )
    op.create_index(op.f("ix_reporte_sunkist_muestreos_reporte_id"), "reporte_sunkist_muestreos", ["reporte_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_reporte_sunkist_muestreos_reporte_id"), table_name="reporte_sunkist_muestreos")
    op.drop_table("reporte_sunkist_muestreos")

    op.drop_index(op.f("ix_items_sunkist_reporte_id"), table_name="items_sunkist")
    op.drop_table("items_sunkist")

    op.drop_index(op.f("ix_items_cliente_reporte_id"), table_name="items_cliente")
    op.drop_table("items_cliente")

    op.drop_index(op.f("ix_reportes_sunkist_visita_id"), table_name="reportes_sunkist")
    op.drop_index(op.f("ix_reportes_sunkist_numero"), table_name="reportes_sunkist")
    op.drop_index(op.f("ix_reportes_sunkist_calibrador_id"), table_name="reportes_sunkist")
    op.drop_table("reportes_sunkist")

    op.drop_index(op.f("ix_calibradores_marca"), table_name="calibradores")
    op.drop_index(op.f("ix_calibradores_empaque_id"), table_name="calibradores")
    op.drop_table("calibradores")

    op.drop_index(op.f("ix_visitas_tipo_reporte"), table_name="visitas")
    op.drop_column("visitas", "tipo_reporte")
