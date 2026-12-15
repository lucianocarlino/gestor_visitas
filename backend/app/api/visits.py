from fastapi import APIRouter, HTTPException, Query, Response

from app.dependencies.dependencies import VisitServiceDependency
from app.schemas.api_contracts import (
    CreateSunkistVisitDTO,
    CreateVisitPayload,
    CreateVisitResponse,
    EnumsResponse,
    ExportZipRequest,
    SyncBatchRequest,
    SyncBatchResponse,
)
from app.schemas.domain import Visita
from app.schemas.sunkist import SunkistChecklistTemplateResponse, TipoReporte
from app.services.exceptions import ConflictError, DomainValidationError, EntityNotFoundError

visits_router = APIRouter(prefix="/visits", tags=["visits"])


def _not_implemented() -> None:
    raise HTTPException(status_code=501, detail="Endpoint not implemented")


def _create_visit_with_http_errors(
    dto: CreateVisitPayload,
    service: VisitServiceDependency,
) -> CreateVisitResponse:
    try:
        return service.create(dto)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except DomainValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@visits_router.get("/enums", response_model=EnumsResponse)
async def get_enums() -> EnumsResponse:
    _not_implemented()


@visits_router.get("/sunkist/template", response_model=SunkistChecklistTemplateResponse)
async def get_sunkist_template(
    service: VisitServiceDependency,
) -> SunkistChecklistTemplateResponse:
    return service.get_sunkist_checklist_template()


@visits_router.post("", response_model=CreateVisitResponse)
async def create_visit(
    dto: CreateVisitPayload,
    service: VisitServiceDependency,
) -> CreateVisitResponse:
    return _create_visit_with_http_errors(dto, service)


@visits_router.post("/sunkist", response_model=CreateVisitResponse)
async def create_sunkist_visit(
    dto: CreateSunkistVisitDTO,
    service: VisitServiceDependency,
) -> CreateVisitResponse:
    return _create_visit_with_http_errors(dto, service)


@visits_router.post("/sync-batch", response_model=SyncBatchResponse)
async def sync_batch(payload: SyncBatchRequest, service: VisitServiceDependency) -> SyncBatchResponse:
    return service.sync_batch(payload.visits)


@visits_router.get("", response_model=list[Visita])
async def get_all_visits(
    service: VisitServiceDependency,
    tipo_reporte: TipoReporte | None = Query(default=None),
) -> list[Visita]:
    return service.list_all(tipo_reporte=tipo_reporte)


@visits_router.get("/filter/date-range", response_model=list[Visita])
async def filter_by_date_range(
    service: VisitServiceDependency,
    start: str = Query(..., description="Fecha de inicio"),
    end: str = Query(..., description="Fecha de fin"),
    tipo_reporte: TipoReporte | None = Query(default=None),
) -> list[Visita]:
    return service.filter_by_date_range(start, end, tipo_reporte=tipo_reporte)


@visits_router.post("/export-zip", response_class=Response)
async def export_zip(payload: ExportZipRequest, service: VisitServiceDependency) -> Response:
    return service.export_zip(payload)


@visits_router.get("/{id}", response_model=Visita)
async def get_visit_by_id(id: str, service: VisitServiceDependency) -> Visita:
    visit = service.get_by_id(id)
    if visit is None:
        raise HTTPException(status_code=404, detail=f"Visita '{id}' no encontrada")
    return visit
