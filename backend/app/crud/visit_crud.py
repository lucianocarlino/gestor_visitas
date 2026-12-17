from datetime import date, datetime, time

from sqlalchemy.orm import Session

from app.models.calibrador import SistemaCalibradorModel
from app.models.sunkist_report import ReporteSunkistModel
from app.models.visit import ReporteSinclairModel, VisitaModel, VisitaTecnicoModel
from app.schemas.api_contracts import CreateSunkistVisitDTO
from app.schemas.domain import CreateVisitDTO
from app.services.exceptions import ServiceError


def _parse_range_bound(raw: str, *, end_of_day: bool) -> datetime:
    cleaned = raw.strip()
    if "T" in cleaned or " " in cleaned:
        return datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    parsed_date = date.fromisoformat(cleaned)
    return datetime.combine(parsed_date, time.max if end_of_day else time.min)


class VisitsRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all_visits(self, *, tipo_reporte: str | None = None) -> list[VisitaModel]:
        try:
            query = self.db.query(VisitaModel)
            if tipo_reporte is not None:
                query = query.filter(VisitaModel.tipo_reporte == tipo_reporte)
            return query.all()
        except Exception as e:
            print(f"Error fetching visits: {e}")
            return []

    def get_visit_by_id(self, visit_id: str) -> VisitaModel | None:
        try:
            return self.db.query(VisitaModel).filter(VisitaModel.id == visit_id).first()
        except Exception as e:
            print(f"Error fetching visit by ID: {e}")
            return None

    def exists_sunkist_numero(self, numero: str) -> bool:
        return (
            self.db.query(ReporteSunkistModel.id)
            .filter(ReporteSunkistModel.numero == numero)
            .first()
            is not None
        )

    def create_visit(self, visita: CreateVisitDTO) -> VisitaModel | None:
        try:
            new_visita = VisitaModel.from_create_dto(visita)
            if visita.tecnico_ids:
                new_visita.tecnicos = [VisitaTecnicoModel(tecnico_id=t_id) for t_id in visita.tecnico_ids]
            self.db.add(new_visita)
            self.db.commit()
            self.db.refresh(new_visita)
            return new_visita
        except Exception as e:
            print(f"Error creating visit: {e}")
            self.db.rollback()
            return None

    def create_report(
        self,
        visita: CreateVisitDTO,
        visit_id: str,
        numero: str,
        *,
        reference_date: date | None = None,
    ) -> ReporteSinclairModel | None:
        try:
            new_report = ReporteSinclairModel.from_create_dto(
                visita, numero=numero, reference_date=reference_date
            )
            new_report.visita_id = visit_id
            self.db.add(new_report)
            self.db.commit()
            self.db.refresh(new_report)
            return new_report
        except Exception as e:
            print(f"Error creating report: {e}")
            self.db.rollback()
            return None

    def create_sunkist_visit_with_report(
        self,
        data: CreateSunkistVisitDTO,
        *,
        numero: str,
        sistema: SistemaCalibradorModel | None,
    ) -> VisitaModel:
        try:
            visit = VisitaModel.from_create_dto(data)
            if data.tecnico_ids:
                visit.tecnicos = [
                    VisitaTecnicoModel(tecnico_id=t_id) for t_id in data.tecnico_ids
                ]
            visit.reporte_sunkist = ReporteSunkistModel.from_create_dto(
                data,
                numero=numero,
                sistema=sistema,
                reference_date=visit.fecha.date(),
            )
            self.db.add(visit)
            self.db.commit()
            self.db.refresh(visit)
            return visit
        except Exception as exc:
            self.db.rollback()
            raise ServiceError(f"Error al crear visita Sunkist: {exc}") from exc

    def filter_by_date_range(
        self,
        start: str,
        end: str,
        *,
        tipo_reporte: str | None = None,
    ) -> list[VisitaModel]:
        try:
            start_dt = _parse_range_bound(start, end_of_day=False)
            end_dt = _parse_range_bound(end, end_of_day=True)
            query = self.db.query(VisitaModel).filter(
                VisitaModel.fecha >= start_dt, VisitaModel.fecha <= end_dt
            )
            if tipo_reporte is not None:
                query = query.filter(VisitaModel.tipo_reporte == tipo_reporte)
            return query.all()
        except Exception as e:
            print(f"Error filtering visits by date range: {e}")
            return []
