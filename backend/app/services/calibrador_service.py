from __future__ import annotations

from dataclasses import dataclass

from app.crud.calibrador_crud import CalibradorRepository, SistemaCalibradorRepository
from app.crud.empaque_crud import EmpaqueRepository
from app.models.calibrador import CalibradorModel, SistemaCalibradorModel
from app.schemas.api_contracts import EmpaqueReportOptionsResponse
from app.schemas.sunkist import (
    Calibrador,
    CalibradorCreateRequest,
    CalibradorUpdateRequest,
    MarcaCalibrador,
    ModoCalibradorSunkist,
    SistemaCalibrador,
    SistemaCalibradorCreateRequest,
    SistemaCalibradorUpdateRequest,
    TipoReporte,
    validate_sistema_sunkist_consistency,
    validate_sunkist_specific_fields,
)
from app.services.base import DatabaseBackedService
from app.services.exceptions import DomainValidationError, EntityNotFoundError


@dataclass(frozen=True)
class _MergedCalibradorSnapshot:
    marca: MarcaCalibrador
    tipo_maquina: str | None
    D: float | None
    w_o_p: ModoCalibradorSunkist | None


class CalibradorService(DatabaseBackedService):
    def __init__(
        self,
        repository: CalibradorRepository,
        sistema_repository: SistemaCalibradorRepository,
        empaque_repository: EmpaqueRepository,
    ) -> None:
        self.repository = repository
        self.sistema_repository = sistema_repository
        self.empaque_repository = empaque_repository

    # --- Sistemas Calibradores ---
    def list_sistemas(
        self,
        *,
        empaque_id: str | None = None,
        marca: MarcaCalibrador | None = None,
    ) -> list[SistemaCalibrador]:
        marca_val = marca.value if marca is not None else None
        models = self.sistema_repository.list_all(empaque_id=empaque_id, marca=marca_val)
        return [model.to_domain() for model in models]

    def get_sistema_by_id(self, sistema_id: str) -> SistemaCalibrador:
        model = self.sistema_repository.get_by_id(sistema_id)
        if model is None:
            raise EntityNotFoundError(f"Sistema calibrador '{sistema_id}' no encontrado")
        return model.to_domain()

    def create_sistema(self, data: SistemaCalibradorCreateRequest) -> SistemaCalibrador:
        if self.empaque_repository.get_model_by_id(data.empaque_id) is None:
            raise EntityNotFoundError(f"Empaque '{data.empaque_id}' no encontrado")
        created = self.sistema_repository.create(data)
        return created.to_domain()

    def update_sistema(
        self,
        sistema_id: str,
        data: SistemaCalibradorUpdateRequest,
    ) -> SistemaCalibrador:
        if self.sistema_repository.get_by_id(sistema_id) is None:
            raise EntityNotFoundError(f"Sistema calibrador '{sistema_id}' no encontrado")
        if data.empaque_id is not None and self.empaque_repository.get_model_by_id(data.empaque_id) is None:
            raise EntityNotFoundError(f"Empaque '{data.empaque_id}' no encontrado")
        updated = self.sistema_repository.update(sistema_id, data)
        if updated is None:
            raise EntityNotFoundError(f"Sistema calibrador '{sistema_id}' no encontrado")
        return updated.to_domain()

    def delete_sistema(self, sistema_id: str) -> bool:
        if not self.sistema_repository.delete(sistema_id):
            raise EntityNotFoundError(f"Sistema calibrador '{sistema_id}' no encontrado")
        return True

    # --- Calibradores individuales ---
    def list_all(
        self,
        *,
        sistema_calibrador_id: str | None = None,
        empaque_id: str | None = None,
        marca: MarcaCalibrador | None = None,
    ) -> list[Calibrador]:
        marca_val = marca.value if marca is not None else None
        models = self.repository.list_all(
            sistema_calibrador_id=sistema_calibrador_id,
            empaque_id=empaque_id,
            marca=marca_val,
        )
        return [model.to_domain() for model in models]

    def get_by_id(self, calibrador_id: str) -> Calibrador:
        model = self.repository.get_by_id(calibrador_id)
        if model is None:
            raise EntityNotFoundError(f"Calibrador '{calibrador_id}' no encontrado")
        return model.to_domain()

    def create(self, data: CalibradorCreateRequest) -> Calibrador:
        sistema = self.sistema_repository.get_by_id(data.sistema_calibrador_id)
        if sistema is None:
            raise EntityNotFoundError(
                f"Sistema calibrador '{data.sistema_calibrador_id}' no encontrado"
            )
        self._validate_consistency_with_siblings([*sistema.calibradores, data])
        created = self.repository.create(data)
        return created.to_domain()

    def update(self, calibrador_id: str, data: CalibradorUpdateRequest) -> Calibrador:
        current = self.repository.get_by_id(calibrador_id)
        if current is None:
            raise EntityNotFoundError(f"Calibrador '{calibrador_id}' no encontrado")

        target_sistema_id = data.sistema_calibrador_id or current.sistema_calibrador_id
        target_sistema = self.sistema_repository.get_by_id(target_sistema_id)
        if target_sistema is None:
            raise EntityNotFoundError(f"Sistema calibrador '{target_sistema_id}' no encontrado")

        merged = self._build_merged_snapshot(current, data)
        siblings = [c for c in target_sistema.calibradores if c.id != calibrador_id]
        self._validate_consistency_with_siblings([*siblings, merged])
        updated = self.repository.update(calibrador_id, data)
        if updated is None:
            raise EntityNotFoundError(f"Calibrador '{calibrador_id}' no encontrado")
        return updated.to_domain()

    def delete(self, calibrador_id: str) -> bool:
        if not self.repository.delete(calibrador_id):
            raise EntityNotFoundError(f"Calibrador '{calibrador_id}' no encontrado")
        return True

    def get_empaque_report_options(self, empaque_id: str) -> EmpaqueReportOptionsResponse:
        empaque = self.empaque_repository.get_model_by_id(empaque_id)
        if empaque is None:
            raise EntityNotFoundError(f"Empaque '{empaque_id}' no encontrado")

        bancos = [banco.to_domain() for banco in empaque.bancos]
        tiene_sinclair = len(bancos) > 0
        sistemas, sistemas_por_marca, marcas_disponibles = self._group_sistemas(
            empaque.sistemas_calibradores
        )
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
            sistemas_calibradores=sistemas,
            sistemas_por_marca=sistemas_por_marca,
        )

    @staticmethod
    def _group_sistemas(
        sistemas_models: list[SistemaCalibradorModel],
    ) -> tuple[list[SistemaCalibrador], dict[str, list[SistemaCalibrador]], list[MarcaCalibrador]]:
        sistemas: list[SistemaCalibrador] = []
        grouped: dict[str, list[SistemaCalibrador]] = {}
        marcas: list[MarcaCalibrador] = []
        for model in sistemas_models:
            sis = model.to_domain()
            sistemas.append(sis)
            seen_brands_in_sis: set[MarcaCalibrador] = set()
            for cal in sis.calibradores:
                if cal.marca in seen_brands_in_sis:
                    continue
                seen_brands_in_sis.add(cal.marca)
                key = cal.marca.value
                if key not in grouped:
                    grouped[key] = []
                    marcas.append(cal.marca)
                grouped[key].append(sis)
        return sistemas, grouped, marcas

    @staticmethod
    def _build_merged_snapshot(
        current: CalibradorModel,
        data: CalibradorUpdateRequest,
    ) -> _MergedCalibradorSnapshot:
        effective_marca = data.marca or MarcaCalibrador(current.marca)
        fields_set = data.model_fields_set
        tipo_maq = data.tipo_maquina if "tipo_maquina" in fields_set else current.tipo_maquina
        val_d = data.D if "D" in fields_set else current.D
        raw_wop = (
            data.w_o_p
            if "w_o_p" in fields_set
            else (ModoCalibradorSunkist(current.w_o_p) if current.w_o_p else None)
        )
        try:
            validate_sunkist_specific_fields(effective_marca, tipo_maq, val_d, raw_wop)
        except ValueError as exc:
            raise DomainValidationError(str(exc)) from exc
        return _MergedCalibradorSnapshot(
            marca=effective_marca, tipo_maquina=tipo_maq, D=val_d, w_o_p=raw_wop
        )

    @staticmethod
    def _validate_consistency_with_siblings(calibradores: list[object]) -> None:
        try:
            validate_sistema_sunkist_consistency(calibradores)
        except ValueError as exc:
            raise DomainValidationError(str(exc)) from exc
