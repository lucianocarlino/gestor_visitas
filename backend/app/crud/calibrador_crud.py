from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.calibrador import CalibradorModel
from app.schemas.sunkist import CalibradorCreateRequest, CalibradorUpdateRequest
from app.services.exceptions import ServiceError


class CalibradorRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_all(
        self,
        *,
        empaque_id: str | None = None,
        marca: str | None = None,
    ) -> list[CalibradorModel]:
        query = self.db.query(CalibradorModel)
        if empaque_id is not None:
            query = query.filter(CalibradorModel.empaque_id == empaque_id)
        if marca is not None:
            query = query.filter(CalibradorModel.marca == marca)
        return query.order_by(CalibradorModel.ubicacion.asc()).all()

    def get_by_id(self, calibrador_id: str) -> CalibradorModel | None:
        return (
            self.db.query(CalibradorModel)
            .filter(CalibradorModel.id == calibrador_id)
            .first()
        )

    def create(self, data: CalibradorCreateRequest) -> CalibradorModel:
        try:
            model = CalibradorModel.from_create_request(data)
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
            model.apply_update(data)
            self.db.commit()
            self.db.refresh(model)
            return model
        except Exception as exc:
            self.db.rollback()
            raise ServiceError(f"Error al actualizar calibrador: {exc}") from exc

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
