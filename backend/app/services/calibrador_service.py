from __future__ import annotations

from app.crud.calibrador_crud import CalibradorRepository
from app.crud.empaque_crud import EmpaqueRepository
from app.schemas.api_contracts import EmpaqueReportOptionsResponse
from app.schemas.sunkist import (
    Calibrador,
    CalibradorCreateRequest,
    CalibradorUpdateRequest,
    MarcaCalibrador,
    ModoCalibradorSunkist,
    TipoReporte,
    validate_sunkist_specific_fields,
)
from app.services.base import DatabaseBackedService
from app.services.exceptions import DomainValidationError, EntityNotFoundError


class CalibradorService(DatabaseBackedService):
    def __init__(
        self,
        repository: CalibradorRepository,
        empaque_repository: EmpaqueRepository,
    ) -> None:
        self.repository = repository
        self.empaque_repository = empaque_repository

    def list_all(
        self,
        *,
        empaque_id: str | None = None,
        marca: MarcaCalibrador | None = None,
    ) -> list[Calibrador]:
        marca_val = marca.value if marca is not None else None
        models = self.repository.list_all(empaque_id=empaque_id, marca=marca_val)
        return [model.to_domain() for model in models]

    def get_by_id(self, calibrador_id: str) -> Calibrador:
        model = self.repository.get_by_id(calibrador_id)
        if model is None:
            raise EntityNotFoundError(f"Calibrador '{calibrador_id}' no encontrado")
        return model.to_domain()

    def create(self, data: CalibradorCreateRequest) -> Calibrador:
        empaque = self.empaque_repository.get_model_by_id(data.empaque_id)
        if empaque is None:
            raise EntityNotFoundError(f"Empaque '{data.empaque_id}' no encontrado")
        created = self.repository.create(data)
        return created.to_domain()

    def update(self, calibrador_id: str, data: CalibradorUpdateRequest) -> Calibrador:
        current = self.repository.get_by_id(calibrador_id)
        if current is None:
            raise EntityNotFoundError(f"Calibrador '{calibrador_id}' no encontrado")

        if data.empaque_id is not None:
            empaque = self.empaque_repository.get_model_by_id(data.empaque_id)
            if empaque is None:
                raise EntityNotFoundError(f"Empaque '{data.empaque_id}' no encontrado")

        self._validate_merged_sunkist_fields(current, data)
        updated = self.repository.update(calibrador_id, data)
        if updated is None:
            raise EntityNotFoundError(f"Calibrador '{calibrador_id}' no encontrado")
        return updated.to_domain()

    def delete(self, calibrador_id: str) -> bool:
        deleted = self.repository.delete(calibrador_id)
        if not deleted:
            raise EntityNotFoundError(f"Calibrador '{calibrador_id}' no encontrado")
        return True

    def get_empaque_report_options(
        self,
        empaque_id: str,
    ) -> EmpaqueReportOptionsResponse:
        empaque = self.empaque_repository.get_model_by_id(empaque_id)
        if empaque is None:
            raise EntityNotFoundError(f"Empaque '{empaque_id}' no encontrado")

        bancos = [banco.to_domain() for banco in empaque.bancos]
        tiene_sinclair = len(bancos) > 0
        calibradores_por_marca, marcas_disponibles = self._group_calibradores(empaque.calibradores)
        tipos_disponibles: list[TipoReporte] = []
        if tiene_sinclair:
            tipos_disponibles.append(TipoReporte.SINCLAIR)
        if MarcaCalibrador.SUNKIST in marcas_disponibles:
            tipos_disponibles.append(TipoReporte.SUNKIST)

        return EmpaqueReportOptionsResponse(
            empaque_id=empaque.id,
            empaque_nombre=empaque.nombre,
            tiene_sinclair=tiene_sinclair,
            tipos_reporte_disponibles=tipos_disponibles,
            marcas_calibradores_disponibles=marcas_disponibles,
            bancos=bancos,
            calibradores_por_marca=calibradores_por_marca,
        )

    @staticmethod
    def _group_calibradores(
        calibradores_models: list[object],
    ) -> tuple[dict[str, list[Calibrador]], list[MarcaCalibrador]]:
        grouped: dict[str, list[Calibrador]] = {}
        marcas: list[MarcaCalibrador] = []
        for model in calibradores_models:
            cal = model.to_domain()
            key = cal.marca.value
            if key not in grouped:
                grouped[key] = []
                marcas.append(cal.marca)
            grouped[key].append(cal)
        return grouped, marcas

    @staticmethod
    def _validate_merged_sunkist_fields(
        current: object,
        data: CalibradorUpdateRequest,
    ) -> None:
        effective_marca = data.marca or MarcaCalibrador(current.marca)
        fields_set = data.model_fields_set
        tipo_maq = data.tipo_maquina if "tipo_maquina" in fields_set else current.tipo_maquina
        val_l = data.L if "L" in fields_set else current.L
        val_d = data.D if "D" in fields_set else current.D
        raw_wop = (
            data.w_o_p
            if "w_o_p" in fields_set
            else (ModoCalibradorSunkist(current.w_o_p) if current.w_o_p else None)
        )
        try:
            validate_sunkist_specific_fields(effective_marca, tipo_maq, val_l, val_d, raw_wop)
        except ValueError as exc:
            raise DomainValidationError(str(exc)) from exc
