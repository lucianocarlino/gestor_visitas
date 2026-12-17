from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.common import generate_id
from app.schemas.sunkist import (
    Calibrador,
    CalibradorCreateRequest,
    CalibradorInput,
    CalibradorReemoon,
    CalibradorSunkist,
    CalibradorTomra,
    CalibradorUpdateRequest,
    MarcaCalibrador,
    ModoCalibradorSunkist,
    SistemaCalibrador,
    SistemaCalibradorCreateRequest,
    SistemaCalibradorInput,
)

if TYPE_CHECKING:
    from app.models.location import EmpaqueModel


def _parse_optional_date(raw: str | None) -> date | None:
    if not raw or not raw.strip():
        return None
    return date.fromisoformat(raw.strip())


class SistemaCalibradorModel(TimestampMixin, Base):
    __tablename__ = "sistemas_calibradores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_id)
    empaque_id: Mapped[str] = mapped_column(
        ForeignKey("empaques.id", ondelete="CASCADE"), index=True
    )
    ubicacion: Mapped[str] = mapped_column(String(255))

    empaque: Mapped[EmpaqueModel] = relationship(back_populates="sistemas_calibradores")
    calibradores: Mapped[list[CalibradorModel]] = relationship(
        back_populates="sistema_calibrador",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def lineas(self) -> int:
        return sum(cal.lineas for cal in self.calibradores)

    @classmethod
    def from_create_request(
        cls, data: SistemaCalibradorCreateRequest
    ) -> SistemaCalibradorModel:
        kwargs: dict[str, object] = {
            "empaque_id": data.empaque_id,
            "ubicacion": data.ubicacion,
        }
        if data.id is not None:
            kwargs["id"] = data.id
        model = cls(**kwargs)
        model.calibradores = [build_calibrador_model(item) for item in data.calibradores]
        return model

    @classmethod
    def from_input(cls, data: SistemaCalibradorInput) -> SistemaCalibradorModel:
        kwargs: dict[str, object] = {"ubicacion": data.ubicacion}
        if data.id is not None:
            kwargs["id"] = data.id
        model = cls(**kwargs)
        model.calibradores = [build_calibrador_model(item) for item in data.calibradores]
        return model

    def apply_input(self, data: SistemaCalibradorInput) -> None:
        self.ubicacion = data.ubicacion
        existing_by_id = {cal.id: cal for cal in self.calibradores}
        updated: list[CalibradorModel] = []
        for item in data.calibradores:
            existing = existing_by_id.get(item.id) if item.id else None
            if existing is not None and existing.marca == item.marca.value:
                existing.apply_input(item)
                updated.append(existing)
            else:
                updated.append(build_calibrador_model(item))
        self.calibradores = updated

    def to_domain(self) -> SistemaCalibrador:
        return SistemaCalibrador(
            id=self.id,
            empaque_id=self.empaque_id,
            ubicacion=self.ubicacion,
            lineas=self.lineas,
            calibradores=[cal.to_domain() for cal in self.calibradores],
        )


class CalibradorModel(TimestampMixin, Base):
    __tablename__ = "calibradores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_id)
    sistema_calibrador_id: Mapped[str] = mapped_column(
        ForeignKey("sistemas_calibradores.id", ondelete="CASCADE"), index=True
    )
    marca: Mapped[str] = mapped_column(String(30), index=True)
    fecha_instalacion: Mapped[date | None] = mapped_column(Date, nullable=True)
    lineas: Mapped[int] = mapped_column(Integer)
    tipo_maquina: Mapped[str | None] = mapped_column(String(100), nullable=True)
    D: Mapped[float | None] = mapped_column(Float, nullable=True)
    w_o_p: Mapped[str | None] = mapped_column(String(1), nullable=True)

    sistema_calibrador: Mapped[SistemaCalibradorModel] = relationship(
        back_populates="calibradores"
    )

    __mapper_args__ = {
        "polymorphic_on": "marca",
        "polymorphic_identity": "base",
    }

    def apply_input(self, data: CalibradorInput) -> None:
        self.fecha_instalacion = _parse_optional_date(data.fecha_instalacion)
        self.lineas = int(data.lineas)
        self.tipo_maquina = data.tipo_maquina if data.marca == MarcaCalibrador.SUNKIST else None
        self.D = data.D if data.marca == MarcaCalibrador.SUNKIST else None
        self.w_o_p = (
            data.w_o_p.value
            if data.marca == MarcaCalibrador.SUNKIST and data.w_o_p is not None
            else None
        )

    def apply_update(self, data: CalibradorUpdateRequest) -> None:
        if data.sistema_calibrador_id is not None:
            self.sistema_calibrador_id = data.sistema_calibrador_id
        if "fecha_instalacion" in data.model_fields_set:
            self.fecha_instalacion = _parse_optional_date(data.fecha_instalacion)
        if data.lineas is not None:
            self.lineas = data.lineas
        if "tipo_maquina" in data.model_fields_set:
            self.tipo_maquina = data.tipo_maquina
        if "D" in data.model_fields_set:
            self.D = data.D
        if "w_o_p" in data.model_fields_set:
            self.w_o_p = data.w_o_p.value if data.w_o_p is not None else None

    def to_domain(self) -> Calibrador:
        raise NotImplementedError("Subclasses must implement to_domain()")


class CalibradorSunkistModel(CalibradorModel):
    __mapper_args__ = {"polymorphic_identity": MarcaCalibrador.SUNKIST.value}

    def to_domain(self) -> CalibradorSunkist:
        return CalibradorSunkist(
            id=self.id,
            sistema_calibrador_id=self.sistema_calibrador_id,
            marca=MarcaCalibrador.SUNKIST,
            fecha_instalacion=(
                self.fecha_instalacion.isoformat() if self.fecha_instalacion else None
            ),
            lineas=self.lineas,
            tipo_maquina=self.tipo_maquina,
            D=self.D,
            w_o_p=ModoCalibradorSunkist(self.w_o_p) if self.w_o_p else None,
        )


class CalibradorTomraModel(CalibradorModel):
    __mapper_args__ = {"polymorphic_identity": MarcaCalibrador.TOMRA.value}

    def to_domain(self) -> CalibradorTomra:
        return CalibradorTomra(
            id=self.id,
            sistema_calibrador_id=self.sistema_calibrador_id,
            marca=MarcaCalibrador.TOMRA,
            fecha_instalacion=(
                self.fecha_instalacion.isoformat() if self.fecha_instalacion else None
            ),
            lineas=self.lineas,
        )


class CalibradorReemoonModel(CalibradorModel):
    __mapper_args__ = {"polymorphic_identity": MarcaCalibrador.REEMOON.value}

    def to_domain(self) -> CalibradorReemoon:
        return CalibradorReemoon(
            id=self.id,
            sistema_calibrador_id=self.sistema_calibrador_id,
            marca=MarcaCalibrador.REEMOON,
            fecha_instalacion=(
                self.fecha_instalacion.isoformat() if self.fecha_instalacion else None
            ),
            lineas=self.lineas,
        )


_CALIBRADOR_MODEL_BY_MARCA: dict[MarcaCalibrador, type[CalibradorModel]] = {
    MarcaCalibrador.SUNKIST: CalibradorSunkistModel,
    MarcaCalibrador.TOMRA: CalibradorTomraModel,
    MarcaCalibrador.REEMOON: CalibradorReemoonModel,
}


def build_calibrador_model(
    data: CalibradorInput | CalibradorCreateRequest,
    *,
    sistema_calibrador_id: str | None = None,
) -> CalibradorModel:
    model_cls = _CALIBRADOR_MODEL_BY_MARCA[data.marca]
    is_sunkist = data.marca == MarcaCalibrador.SUNKIST
    kwargs: dict[str, object] = {
        "fecha_instalacion": _parse_optional_date(data.fecha_instalacion),
        "lineas": int(data.lineas),
        "tipo_maquina": data.tipo_maquina if is_sunkist else None,
        "D": data.D if is_sunkist else None,
        "w_o_p": data.w_o_p.value if is_sunkist and data.w_o_p is not None else None,
    }
    resolved_sistema_id = sistema_calibrador_id or getattr(data, "sistema_calibrador_id", None)
    if resolved_sistema_id is not None:
        kwargs["sistema_calibrador_id"] = resolved_sistema_id
    if data.id is not None:
        kwargs["id"] = data.id
    return model_cls(**kwargs)
