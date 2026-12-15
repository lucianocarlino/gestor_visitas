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
    CalibradorUpdateRequest,
    MarcaCalibrador,
    ModoCalibradorSunkist,
)

if TYPE_CHECKING:
    from app.models.location import EmpaqueModel


class CalibradorModel(TimestampMixin, Base):
    __tablename__ = "calibradores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_id)
    empaque_id: Mapped[str] = mapped_column(
        ForeignKey("empaques.id", ondelete="CASCADE"), index=True
    )
    marca: Mapped[str] = mapped_column(String(30), index=True)
    fecha_instalacion: Mapped[date | None] = mapped_column(Date, nullable=True)
    lineas: Mapped[int] = mapped_column(Integer)
    ubicacion: Mapped[str] = mapped_column(String(255))
    tipo_maquina: Mapped[str | None] = mapped_column(String(100), nullable=True)
    L: Mapped[float | None] = mapped_column(Float, nullable=True)
    D: Mapped[float | None] = mapped_column(Float, nullable=True)
    w_o_p: Mapped[str | None] = mapped_column(String(1), nullable=True)

    empaque: Mapped[EmpaqueModel] = relationship(back_populates="calibradores")

    @classmethod
    def from_create_request(cls, data: CalibradorCreateRequest) -> CalibradorModel:
        kwargs: dict[str, object] = {
            "empaque_id": data.empaque_id,
            "marca": data.marca.value,
            "fecha_instalacion": (
                date.fromisoformat(data.fecha_instalacion)
                if data.fecha_instalacion
                else None
            ),
            "lineas": int(data.lineas or 1),
            "ubicacion": data.ubicacion,
            "tipo_maquina": data.tipo_maquina,
            "L": data.L,
            "D": data.D,
            "w_o_p": data.w_o_p.value if data.w_o_p is not None else None,
        }
        if data.id is not None:
            kwargs["id"] = data.id
        return cls(**kwargs)

    @classmethod
    def from_input(cls, data: CalibradorInput) -> CalibradorModel:
        kwargs: dict[str, object] = {
            "marca": data.marca.value,
            "fecha_instalacion": (
                date.fromisoformat(data.fecha_instalacion)
                if data.fecha_instalacion
                else None
            ),
            "lineas": int(data.lineas or 1),
            "ubicacion": data.ubicacion,
            "tipo_maquina": data.tipo_maquina,
            "L": data.L,
            "D": data.D,
            "w_o_p": data.w_o_p.value if data.w_o_p is not None else None,
        }
        if data.id is not None:
            kwargs["id"] = data.id
        return cls(**kwargs)

    def apply_input(self, data: CalibradorInput) -> None:
        self.marca = data.marca.value
        self.fecha_instalacion = (
            date.fromisoformat(data.fecha_instalacion)
            if data.fecha_instalacion
            else None
        )
        self.lineas = int(data.lineas or 1)
        self.ubicacion = data.ubicacion
        self.tipo_maquina = data.tipo_maquina
        self.L = data.L
        self.D = data.D
        self.w_o_p = data.w_o_p.value if data.w_o_p is not None else None

    def apply_update(self, data: CalibradorUpdateRequest) -> None:
        if data.marca is not None:
            self.marca = data.marca.value
        if data.empaque_id is not None:
            self.empaque_id = data.empaque_id
        if "fecha_instalacion" in data.model_fields_set:
            self.fecha_instalacion = (
                date.fromisoformat(data.fecha_instalacion)
                if data.fecha_instalacion
                else None
            )
        if data.lineas is not None:
            self.lineas = data.lineas
        if data.ubicacion is not None:
            self.ubicacion = data.ubicacion
        if "tipo_maquina" in data.model_fields_set:
            self.tipo_maquina = data.tipo_maquina
        if "L" in data.model_fields_set:
            self.L = data.L
            if (
                self.marca == MarcaCalibrador.SUNKIST.value
                and data.L is not None
                and data.lineas is None
            ):
                self.lineas = int(round(data.L))
        if "D" in data.model_fields_set:
            self.D = data.D
        if "w_o_p" in data.model_fields_set:
            self.w_o_p = data.w_o_p.value if data.w_o_p is not None else None

    def to_domain(self) -> Calibrador:
        return Calibrador(
            id=self.id,
            empaque_id=self.empaque_id,
            marca=MarcaCalibrador(self.marca),
            fecha_instalacion=(
                self.fecha_instalacion.isoformat() if self.fecha_instalacion else None
            ),
            lineas=self.lineas,
            ubicacion=self.ubicacion,
            tipo_maquina=self.tipo_maquina,
            L=self.L,
            D=self.D,
            w_o_p=ModoCalibradorSunkist(self.w_o_p) if self.w_o_p else None,
        )
