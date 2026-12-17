from datetime import datetime

from app.crud.calibrador_crud import SistemaCalibradorRepository
from app.crud.empaque_crud import EmpaqueRepository
from app.crud.visit_crud import VisitsRepository
from app.db.config import PDF_STORAGE_DIR
from app.models.calibrador import SistemaCalibradorModel
from app.schemas.api_contracts import (
    CreateSunkistVisitDTO,
    CreateVisitPayload,
    CreateVisitResponse,
    ExportZipRequest,
    SyncBatchResponse,
)
from app.schemas.domain import CreateVisitDTO, Visita
from app.schemas.sunkist import (
    MarcaCalibrador,
    SunkistChecklistTemplateResponse,
    TipoReporte,
    build_sunkist_checklist_template,
)
from app.services.base import DatabaseBackedService
from app.services.exceptions import (
    ConflictError,
    DomainValidationError,
    EntityNotFoundError,
    ServiceError,
)
from app.services.pdf_generator import create_visits_zip, save_visit_pdf
from app.services.sunkist_pdf_generator import save_sunkist_visit_pdf


class VisitService(DatabaseBackedService):

    def __init__(
        self,
        visitas_repository: VisitsRepository,
        empaque_repository: EmpaqueRepository | None = None,
        sistema_repository: SistemaCalibradorRepository | None = None,
    ):
        self.visitas_repository = visitas_repository
        self.empaque_repository = empaque_repository
        self.sistema_repository = sistema_repository

    def create(self, data: CreateVisitPayload) -> CreateVisitResponse:
        if isinstance(data, CreateSunkistVisitDTO):
            return self._create_sunkist_visit(data)
        return self._create_sinclair_visit(data)

    def _create_sinclair_visit(self, data: CreateVisitDTO) -> CreateVisitResponse:
        try:
            existing_model = self.visitas_repository.get_visit_by_id(data.id) if data.id else None
            if existing_model and existing_model.reporte:
                return CreateVisitResponse(
                    visita=existing_model.to_domain(),
                    reporte=existing_model.reporte.to_domain(),
                )

            visit_model = existing_model or self.visitas_repository.create_visit(data)
            if not visit_model:
                return CreateVisitResponse.empty()

            report_number = data.numero or f"REP{datetime.now().strftime('%y%m%d%H%M%S')}"
            report_model = self.visitas_repository.create_report(
                data,
                visit_model.id,
                report_number,
                reference_date=visit_model.fecha.date(),
            )
            if not report_model:
                return CreateVisitResponse.empty()

            visit_model.reporte = report_model
            new_visit = visit_model.to_domain()
            new_report = report_model.to_domain()

            try:
                save_visit_pdf(
                    visit=new_visit,
                    report_number=new_report.numero,
                    output_dir=PDF_STORAGE_DIR,
                )
            except Exception as pdf_err:
                print(f"Error guardando PDF: {pdf_err}")

            return CreateVisitResponse(visita=new_visit, reporte=new_report)
        except ServiceError:
            raise
        except Exception as e:
            print(f"Error creating visit: {e}")
            return CreateVisitResponse.empty()

    def _create_sunkist_visit(self, data: CreateSunkistVisitDTO) -> CreateVisitResponse:
        existing = self.visitas_repository.get_visit_by_id(data.id) if data.id else None
        if existing is not None:
            if existing.reporte_sunkist is not None:
                return CreateVisitResponse(
                    visita=existing.to_domain(),
                    reporte_sunkist=existing.reporte_sunkist.to_domain(),
                )
            raise ConflictError(f"La visita '{data.id}' ya existe con otro tipo de reporte")

        self._ensure_empaque_exists(data.empaque_id)
        sistema = self._resolve_sunkist_sistema(data.sistema_calibrador_id, data.empaque_id)
        report_number = data.numero or f"REP{datetime.now().strftime('%y%m%d%H%M%S')}"
        if self.visitas_repository.exists_sunkist_numero(report_number):
            raise ConflictError(f"Ya existe un reporte Sunkist con numero '{report_number}'")

        visit_model = self.visitas_repository.create_sunkist_visit_with_report(
            data,
            numero=report_number,
            sistema=sistema,
        )
        new_visit = visit_model.to_domain()

        try:
            save_sunkist_visit_pdf(
                visit=new_visit,
                report_number=report_number,
                output_dir=PDF_STORAGE_DIR,
            )
        except Exception as pdf_err:
            print(f"Error guardando PDF Sunkist: {pdf_err}")

        return CreateVisitResponse(
            visita=new_visit,
            reporte=None,
            reporte_sunkist=new_visit.reporte_sunkist,
        )

    def _ensure_empaque_exists(self, empaque_id: str) -> None:
        if self.empaque_repository is None:
            return
        if self.empaque_repository.get_model_by_id(empaque_id) is None:
            raise EntityNotFoundError(f"Empaque '{empaque_id}' no encontrado")

    def _resolve_sunkist_sistema(
        self,
        sistema_calibrador_id: str | None,
        empaque_id: str,
    ) -> SistemaCalibradorModel | None:
        if sistema_calibrador_id is None or self.sistema_repository is None:
            return None
        sistema = self.sistema_repository.get_by_id(sistema_calibrador_id)
        if sistema is None:
            raise EntityNotFoundError(
                f"Sistema calibrador '{sistema_calibrador_id}' no encontrado"
            )
        if sistema.empaque_id != empaque_id:
            raise DomainValidationError(
                f"El sistema calibrador '{sistema_calibrador_id}' no pertenece al empaque '{empaque_id}'"
            )
        if not any(cal.marca == MarcaCalibrador.SUNKIST.value for cal in sistema.calibradores):
            raise DomainValidationError(
                f"El sistema calibrador '{sistema_calibrador_id}' no contiene calibradores marca Sunkist"
            )
        return sistema

    def sync_batch(self, visits: list[CreateVisitPayload]) -> SyncBatchResponse:
        response: list[Visita] = []
        errors: list[str] = []
        for visit in visits:
            try:
                res = self.create(visit)
                if res.visita:
                    response.append(res.visita)
                else:
                    errors.append(f"Error sincronizando visita: {visit.id or 'sin-id'}")
            except ServiceError as exc:
                errors.append(f"Error sincronizando visita {visit.id or 'sin-id'}: {exc}")
        return SyncBatchResponse(synced=response, errors=errors)

    def list_all(self, tipo_reporte: TipoReporte | None = None) -> list[Visita]:
        try:
            filter_val = tipo_reporte.value if tipo_reporte is not None else None
            visits = self.visitas_repository.get_all_visits(tipo_reporte=filter_val)
            return [v.to_domain() for v in visits if v and (v.reporte or v.reporte_sunkist)]
        except Exception as e:
            print(f"Error listing visits: {e}")
            return []

    def filter_by_date_range(
        self,
        start: str,
        end: str,
        tipo_reporte: TipoReporte | None = None,
    ) -> list[Visita]:
        try:
            filter_val = tipo_reporte.value if tipo_reporte is not None else None
            visits = self.visitas_repository.filter_by_date_range(
                start, end, tipo_reporte=filter_val
            )
            return [v.to_domain() for v in visits if v and (v.reporte or v.reporte_sunkist)]
        except Exception as e:
            print(f"Error filtering visits by date range: {e}")
            return []

    def export_zip(self, filters: ExportZipRequest) -> bytes:
        try:
            if filters.startDate and filters.endDate:
                visits = self.filter_by_date_range(
                    filters.startDate, filters.endDate, tipo_reporte=TipoReporte.SINCLAIR
                )
            else:
                visits = self.list_all(tipo_reporte=TipoReporte.SINCLAIR)
            sinclair_visits = [v for v in visits if v.reporte is not None]
            return create_visits_zip(sinclair_visits, output_dir=PDF_STORAGE_DIR)
        except Exception as e:
            print(f"Error exporting ZIP: {e}")
            raise e

    def get_by_id(self, visit_id: str) -> Visita | None:
        try:
            model = self.visitas_repository.get_visit_by_id(visit_id)
            return model.to_domain() if model else None
        except Exception as e:
            print(f"Error fetching visit by ID: {e}")
            return None

    def get_sunkist_checklist_template(self) -> SunkistChecklistTemplateResponse:
        return build_sunkist_checklist_template()
