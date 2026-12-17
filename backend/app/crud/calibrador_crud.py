from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.calibrador import (
    CalibradorModel,
    SistemaCalibradorModel,
    build_calibrador_model,
)
from app.schemas.sunkist import (
    CalibradorCreateRequest,
    CalibradorInput,
    CalibradorUpdateRequest,
    MarcaCalibrador,
    ModoCalibradorSunkist,
    SistemaCalibradorCreateRequest,
    SistemaCalibradorUpdateRequest,
)
from app.services.exceptions import ServiceError


class SistemaCalibradorRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_all(
        self,
        *,
        empaque_id: str | None = None,
        marca: str | None = None,
    ) -> list[SistemaCalibradorModel]:
        query = self.db.query(SistemaCalibradorModel)
        if empaque_id is not None:
            query = query.filter(SistemaCalibradorModel.empaque_id == empaque_id)
        if marca is not None:
            query = query.filter(
                SistemaCalibradorModel.calibradores.any(CalibradorModel.marca == marca)
            )
        return query.order_by(SistemaCalibradorModel.ubicacion.asc()).all()

    def get_by_id(self, sistema_id: str) -> SistemaCalibradorModel | None:
        return (
            self.db.query(SistemaCalibradorModel)
            .filter(SistemaCalibradorModel.id == sistema_id)
            .first()
        )

    def create(self, data: SistemaCalibradorCreateRequest) -> SistemaCalibradorModel:
        try:
            model = SistemaCalibradorModel.from_create_request(data)
            self.db.add(model)
            self.db.commit()
            self.db.refresh(model)
            return model
        except Exception as exc:
            self.db.rollback()
            raise ServiceError(f"Error al crear sistema calibrador: {exc}") from exc

    def update(
        self,
        sistema_id: str,
        data: SistemaCalibradorUpdateRequest,
    ) -> SistemaCalibradorModel | None:
        try:
            model = self.get_by_id(sistema_id)
            if model is None:
                return None
            if data.empaque_id is not None:
                model.empaque_id = data.empaque_id
            if data.ubicacion is not None:
                model.ubicacion = data.ubicacion
            if data.calibradores is not None:
                self._replace_calibradores(model, data)
            self.db.commit()
            self.db.refresh(model)
            return model
        except Exception as exc:
            self.db.rollback()
            raise ServiceError(f"Error al actualizar sistema calibrador: {exc}") from exc

    @staticmethod
    def _replace_calibradores(
        model: SistemaCalibradorModel,
        data: SistemaCalibradorUpdateRequest,
    ) -> None:
        assert data.calibradores is not None
        existing_by_id = {cal.id: cal for cal in model.calibradores}
        updated: list[CalibradorModel] = []
        for item in data.calibradores:
            existing = existing_by_id.get(item.id) if item.id else None
            if existing is not None and existing.marca == item.marca.value:
                existing.apply_input(item)
                updated.append(existing)
            else:
                updated.append(build_calibrador_model(item))
        model.calibradores = updated

    def delete(self, sistema_id: str) -> bool:
        try:
            model = self.get_by_id(sistema_id)
            if model is None:
                return False
            self.db.delete(model)
            self.db.commit()
            return True
        except Exception as exc:
            self.db.rollback()
            raise ServiceError(f"Error al eliminar sistema calibrador: {exc}") from exc


class CalibradorRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_all(
        self,
        *,
        sistema_calibrador_id: str | None = None,
        empaque_id: str | None = None,
        marca: str | None = None,
    ) -> list[CalibradorModel]:
        query = self.db.query(CalibradorModel)
        if sistema_calibrador_id is not None:
            query = query.filter(
                CalibradorModel.sistema_calibrador_id == sistema_calibrador_id
            )
        if empaque_id is not None:
            query = query.join(SistemaCalibradorModel).filter(
                SistemaCalibradorModel.empaque_id == empaque_id
            )
        if marca is not None:
            query = query.filter(CalibradorModel.marca == marca)
        return query.order_by(CalibradorModel.created_at.asc()).all()

    def get_by_id(self, calibrador_id: str) -> CalibradorModel | None:
        return (
            self.db.query(CalibradorModel)
            .filter(CalibradorModel.id == calibrador_id)
            .first()
        )

    def create(self, data: CalibradorCreateRequest) -> CalibradorModel:
        try:
            model = build_calibrador_model(data)
            self.db.add(model)
            self.db.commit()
            self.db.refresh(model)
            return model
        except Exception as exc:
            self.db.rollback()
            raise ServiceError(f"Error al crear calibrador: {exc}") from exc

    def update(
        self,
        calibrador_id: str,
        data: CalibradorUpdateRequest,
    ) -> CalibradorModel | None:
        try:
            model = self.get_by_id(calibrador_id)
            if model is None:
                return None
            if data.marca is not None and data.marca.value != model.marca:
                model = self._replace_polymorphic_instance(model, data)
            else:
                model.apply_update(data)
            self.db.commit()
            self.db.refresh(model)
            return model
        except Exception as exc:
            self.db.rollback()
            raise ServiceError(f"Error al actualizar calibrador: {exc}") from exc

    def _replace_polymorphic_instance(
        self,
        current: CalibradorModel,
        data: CalibradorUpdateRequest,
    ) -> CalibradorModel:
        fields = data.model_fields_set
        target_marca = data.marca or MarcaCalibrador(current.marca)
        target_sistema_id = data.sistema_calibrador_id or current.sistema_calibrador_id
        merged_input = CalibradorInput(
            id=current.id,
            marca=target_marca,
            lineas=data.lineas if data.lineas is not None else current.lineas,
            fecha_instalacion=(
                data.fecha_instalacion
                if "fecha_instalacion" in fields
                else (current.fecha_instalacion.isoformat() if current.fecha_instalacion else None)
            ),
            tipo_maquina=data.tipo_maquina if "tipo_maquina" in fields else current.tipo_maquina,
            D=data.D if "D" in fields else current.D,
            w_o_p=(
                data.w_o_p
                if "w_o_p" in fields
                else (ModoCalibradorSunkist(current.w_o_p) if current.w_o_p else None)
            ),
        )
        self.db.delete(current)
        self.db.flush()
        replacement = build_calibrador_model(
            merged_input, sistema_calibrador_id=target_sistema_id
        )
        self.db.add(replacement)
        return replacement

    def delete(self, calibrador_id: str) -> bool:
        try:
            model = self.get_by_id(calibrador_id)
            if model is None:
                return False
            self.db.delete(model)
            self.db.commit()
            return True
        except Exception as exc:
            self.db.rollback()
            raise ServiceError(f"Error al eliminar calibrador: {exc}") from exc
