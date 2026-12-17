from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.common import generate_id
from app.schemas.api_contracts import CreateSunkistVisitDTO
from app.schemas.sunkist import (
    ItemsClienteSunkist,
    ItemsSunkist,
    MarcaCalibrador,
    ModoCalibradorSunkist,
    MuestreoFrutaSunkist,
    MuestreoFrutaSunkistInput,
    ReporteSunkist,
)

if TYPE_CHECKING:
    from app.models.calibrador import SistemaCalibradorModel
    from app.models.visit import VisitaModel


@dataclass(frozen=True)
class SunkistSistemaSnapshot:
    ubicacion: str
    tipo_maquina: str
    L: float | None
    D: float | None
    w_o_p: str | None


def summarize_sunkist_sistema(sistema: SistemaCalibradorModel) -> SunkistSistemaSnapshot:
    sunkist_cals = [
        cal for cal in sistema.calibradores if cal.marca == MarcaCalibrador.SUNKIST.value
    ]
    total_l = float(sum(cal.lineas for cal in sunkist_cals)) if sunkist_cals else None
    shared_d = next((cal.D for cal in sunkist_cals if cal.D is not None), None)
    shared_wop = next((cal.w_o_p for cal in sunkist_cals if cal.w_o_p is not None), None)
    tipos = list(
        dict.fromkeys(
            cal.tipo_maquina.strip()
            for cal in sunkist_cals
            if cal.tipo_maquina and cal.tipo_maquina.strip()
        )
    )
    return SunkistSistemaSnapshot(
        ubicacion=sistema.ubicacion,
        tipo_maquina=" / ".join(tipos),
        L=total_l,
        D=shared_d,
        w_o_p=shared_wop,
    )


def parse_report_datetime(raw: str, reference_date: date) -> datetime:
    cleaned = raw.strip()
    if "T" in cleaned or " " in cleaned:
        return datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    return datetime.combine(reference_date, time.fromisoformat(cleaned))


class ItemsClienteModel(Base):
    __tablename__ = "items_cliente"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reporte_id: Mapped[str] = mapped_column(
        ForeignKey("reportes_sunkist.id", ondelete="CASCADE"), unique=True, index=True
    )
    eyectores_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    eyectores: Mapped[str] = mapped_column(Text, default="")
    solenoides_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    solenoides: Mapped[str] = mapped_column(Text, default="")
    orientadores_camaras_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    orientadores_camaras: Mapped[str] = mapped_column(Text, default="")
    orientadores_primarios_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    orientadores_primarios: Mapped[str] = mapped_column(Text, default="")
    polines_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    polines: Mapped[str] = mapped_column(Text, default="")
    cadena_conveyor_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    cadena_conveyor: Mapped[str] = mapped_column(Text, default="")
    cadena_conductora_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    cadena_conductora: Mapped[str] = mapped_column(Text, default="")
    sensor_cadena_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    sensor_cadena: Mapped[str] = mapped_column(Text, default="")
    limpiador_polines_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    limpiador_polines: Mapped[str] = mapped_column(Text, default="")
    limpieza_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    limpieza: Mapped[str] = mapped_column(Text, default="")
    disponibilidad_repuestos_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    disponibilidad_repuestos: Mapped[str] = mapped_column(Text, default="")

    reporte: Mapped[ReporteSunkistModel] = relationship(back_populates="items_cliente")

    @classmethod
    def from_domain(cls, data: ItemsClienteSunkist) -> ItemsClienteModel:
        return cls(**data.model_dump())

    def to_domain(self) -> ItemsClienteSunkist:
        return ItemsClienteSunkist(
            eyectores_ok=self.eyectores_ok,
            eyectores=self.eyectores,
            solenoides_ok=self.solenoides_ok,
            solenoides=self.solenoides,
            orientadores_camaras_ok=self.orientadores_camaras_ok,
            orientadores_camaras=self.orientadores_camaras,
            orientadores_primarios_ok=self.orientadores_primarios_ok,
            orientadores_primarios=self.orientadores_primarios,
            polines_ok=self.polines_ok,
            polines=self.polines,
            cadena_conveyor_ok=self.cadena_conveyor_ok,
            cadena_conveyor=self.cadena_conveyor,
            cadena_conductora_ok=self.cadena_conductora_ok,
            cadena_conductora=self.cadena_conductora,
            sensor_cadena_ok=self.sensor_cadena_ok,
            sensor_cadena=self.sensor_cadena,
            limpiador_polines_ok=self.limpiador_polines_ok,
            limpiador_polines=self.limpiador_polines,
            limpieza_ok=self.limpieza_ok,
            limpieza=self.limpieza,
            disponibilidad_repuestos_ok=self.disponibilidad_repuestos_ok,
            disponibilidad_repuestos=self.disponibilidad_repuestos,
        )


class ItemsSunkistModel(Base):
    __tablename__ = "items_sunkist"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reporte_id: Mapped[str] = mapped_column(
        ForeignKey("reportes_sunkist.id", ondelete="CASCADE"), unique=True, index=True
    )
    balance_lineas_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    balance_lineas: Mapped[str] = mapped_column(Text, default="")
    limpieza_opticas_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    limpieza_opticas: Mapped[str] = mapped_column(Text, default="")
    limpieza_computadoras_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    limpieza_computadoras: Mapped[str] = mapped_column(Text, default="")
    paneles_led_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    paneles_led: Mapped[str] = mapped_column(Text, default="")
    backup_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    backup: Mapped[str] = mapped_column(Text, default="")

    reporte: Mapped[ReporteSunkistModel] = relationship(back_populates="items_sunkist")

    @classmethod
    def from_domain(cls, data: ItemsSunkist) -> ItemsSunkistModel:
        return cls(**data.model_dump())

    def to_domain(self) -> ItemsSunkist:
        return ItemsSunkist(
            balance_lineas_ok=self.balance_lineas_ok,
            balance_lineas=self.balance_lineas,
            limpieza_opticas_ok=self.limpieza_opticas_ok,
            limpieza_opticas=self.limpieza_opticas,
            limpieza_computadoras_ok=self.limpieza_computadoras_ok,
            limpieza_computadoras=self.limpieza_computadoras,
            paneles_led_ok=self.paneles_led_ok,
            paneles_led=self.paneles_led,
            backup_ok=self.backup_ok,
            backup=self.backup,
        )


class MuestreoFrutaSunkistModel(Base):
    __tablename__ = "reporte_sunkist_muestreos"
    __table_args__ = (UniqueConstraint("reporte_id", "orden"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reporte_id: Mapped[str] = mapped_column(
        ForeignKey("reportes_sunkist.id", ondelete="CASCADE"), index=True
    )
    orden: Mapped[int] = mapped_column(Integer)
    tipo: Mapped[str] = mapped_column(String(100), default="")
    cantidad: Mapped[int] = mapped_column(Integer, default=0)
    bien: Mapped[int] = mapped_column(Integer, default=0)
    mal: Mapped[int] = mapped_column(Integer, default=0)

    reporte: Mapped[ReporteSunkistModel] = relationship(back_populates="muestreos")

    @classmethod
    def from_input(
        cls,
        data: MuestreoFrutaSunkistInput,
        *,
        orden: int,
    ) -> MuestreoFrutaSunkistModel:
        return cls(
            orden=data.orden if data.orden is not None else orden,
            tipo=data.tipo,
            cantidad=data.cantidad,
            bien=data.bien,
            mal=data.mal,
        )

    def to_domain(self) -> MuestreoFrutaSunkist:
        return MuestreoFrutaSunkist(
            orden=self.orden,
            tipo=self.tipo,
            cantidad=self.cantidad,
            bien=self.bien,
            mal=self.mal,
        )


class ReporteSunkistModel(TimestampMixin, Base):
    __tablename__ = "reportes_sunkist"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_id)
    visita_id: Mapped[str] = mapped_column(
        ForeignKey("visitas.id", ondelete="CASCADE"), unique=True, index=True
    )
    sistema_calibrador_id: Mapped[str | None] = mapped_column(
        ForeignKey("sistemas_calibradores.id", ondelete="SET NULL"), nullable=True, index=True
    )
    numero: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    psr: Mapped[str] = mapped_column(String(20), default="TUC")
    hora_llamada: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    hora_inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    hora_fin: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fuera_de_hora: Mapped[bool] = mapped_column(Boolean, default=False)
    tiempo_servicio: Mapped[float] = mapped_column(Float)
    tiempo_viaje: Mapped[float] = mapped_column(Float, default=0.0)
    ubicacion_maquina: Mapped[str] = mapped_column(String(255), default="")
    tipo_maquina: Mapped[str] = mapped_column(String(100), default="")
    L: Mapped[float | None] = mapped_column(Float, nullable=True)
    D: Mapped[float | None] = mapped_column(Float, nullable=True)
    w_o_p: Mapped[str | None] = mapped_column(String(1), nullable=True)
    llamo: Mapped[str] = mapped_column(String(150), default="")
    operador: Mapped[str] = mapped_column(String(150), default="")
    motivo_visita: Mapped[str] = mapped_column(Text, default="")
    trabajo_realizado: Mapped[str] = mapped_column(Text, default="")
    repuestos_provistos: Mapped[str] = mapped_column(Text, default="")
    firma_cliente: Mapped[str | None] = mapped_column(Text, nullable=True)
    nombre_cliente: Mapped[str] = mapped_column(String(150), default="")

    visita: Mapped[VisitaModel] = relationship(back_populates="reporte_sunkist")
    sistema_calibrador: Mapped[SistemaCalibradorModel | None] = relationship()
    items_cliente: Mapped[ItemsClienteModel | None] = relationship(
        back_populates="reporte",
        cascade="all, delete-orphan",
        uselist=False,
        lazy="joined",
    )
    items_sunkist: Mapped[ItemsSunkistModel | None] = relationship(
        back_populates="reporte",
        cascade="all, delete-orphan",
        uselist=False,
        lazy="joined",
    )
    muestreos: Mapped[list[MuestreoFrutaSunkistModel]] = relationship(
        back_populates="reporte",
        cascade="all, delete-orphan",
        order_by="MuestreoFrutaSunkistModel.orden",
        lazy="joined",
    )

    @classmethod
    def from_create_dto(
        cls,
        data: CreateSunkistVisitDTO,
        *,
        numero: str,
        sistema: SistemaCalibradorModel | None,
        reference_date: date,
    ) -> ReporteSunkistModel:
        snap = summarize_sunkist_sistema(sistema) if sistema else None
        ubicacion = data.ubicacion_maquina or (snap.ubicacion if snap else "")
        tipo_maq = data.tipo_maquina or (snap.tipo_maquina if snap else "")
        val_l = data.L if data.L is not None else (snap.L if snap else None)
        val_d = data.D if data.D is not None else (snap.D if snap else None)
        val_wop = (
            data.w_o_p.value
            if data.w_o_p is not None
            else (snap.w_o_p if snap else None)
        )
        reporte = cls(
            sistema_calibrador_id=sistema.id if sistema else data.sistema_calibrador_id,
            numero=numero,
            psr=data.psr,
            hora_llamada=parse_report_datetime(data.hora_llamada, reference_date),
            hora_inicio=parse_report_datetime(data.hora_inicio, reference_date),
            hora_fin=parse_report_datetime(data.hora_fin, reference_date),
            fuera_de_hora=data.fuera_de_hora,
            tiempo_servicio=data.tiempo_servicio,
            tiempo_viaje=data.tiempo_viaje,
            ubicacion_maquina=ubicacion,
            tipo_maquina=tipo_maq,
            L=val_l,
            D=val_d,
            w_o_p=val_wop,
            llamo=data.llamo if data.llamo is not None else data.solicitado_por,
            operador=data.operador,
            motivo_visita=data.motivo_visita if data.motivo_visita is not None else data.motivo,
            trabajo_realizado=data.trabajo_realizado,
            repuestos_provistos=data.repuestos_provistos,
            firma_cliente=data.firma_cliente,
            nombre_cliente=data.nombre_cliente,
        )
        reporte.items_cliente = ItemsClienteModel.from_domain(data.items_cliente)
        reporte.items_sunkist = ItemsSunkistModel.from_domain(data.items_sunkist)
        reporte.muestreos = [
            MuestreoFrutaSunkistModel.from_input(m, orden=idx)
            for idx, m in enumerate(data.muestreos, start=1)
        ]
        return reporte

    def to_domain(self) -> ReporteSunkist:
        return ReporteSunkist(
            id=self.id,
            sistema_calibrador_id=self.sistema_calibrador_id,
            numero=self.numero,
            psr=self.psr,
            hora_llamada=self.hora_llamada.isoformat(),
            hora_inicio=self.hora_inicio.isoformat(),
            hora_fin=self.hora_fin.isoformat(),
            fuera_de_hora=self.fuera_de_hora,
            tiempo_servicio=self.tiempo_servicio,
            tiempo_viaje=self.tiempo_viaje,
            ubicacion_maquina=self.ubicacion_maquina,
            tipo_maquina=self.tipo_maquina,
            L=self.L,
            D=self.D,
            w_o_p=ModoCalibradorSunkist(self.w_o_p) if self.w_o_p else None,
            llamo=self.llamo,
            operador=self.operador,
            motivo_visita=self.motivo_visita,
            trabajo_realizado=self.trabajo_realizado,
            repuestos_provistos=self.repuestos_provistos,
            items_cliente=self.items_cliente.to_domain() if self.items_cliente else ItemsClienteSunkist(),
            items_sunkist=self.items_sunkist.to_domain() if self.items_sunkist else ItemsSunkist(),
            muestreos=[m.to_domain() for m in self.muestreos],
            firma_cliente=self.firma_cliente,
            nombre_cliente=self.nombre_cliente,
            created_at=self.created_at.isoformat() if self.created_at else None,
        )
